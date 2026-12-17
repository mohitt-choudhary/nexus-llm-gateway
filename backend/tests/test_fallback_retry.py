from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.config import Settings
from app.services import execution_service, routing_service


@pytest.fixture(autouse=True)
def reset_state():
    routing_service._in_memory_config = routing_service._DEFAULT_CONFIG.model_copy(
        deep=True
    )
    routing_service._in_memory_decisions.clear()
    execution_service._in_memory_logs.clear()
    yield
    routing_service._in_memory_config = routing_service._DEFAULT_CONFIG.model_copy(
        deep=True
    )
    routing_service._in_memory_decisions.clear()
    execution_service._in_memory_logs.clear()


def _fast_settings() -> Settings:
    return Settings(
        gemini_api_key="g-key",
        openai_api_key="o-key",
        groq_api_key="q-key",
        max_retry_attempts=1,
        retry_base_delay_seconds=0.0,
        retry_max_delay_seconds=0.0,
        total_request_deadline_seconds=10.0,
    )


async def test_retry_succeeds_on_transient_timeout(client):
    settings = _fast_settings()
    fake_gemini = SimpleNamespace(
        text="Recovered after timeout",
        usage_metadata=SimpleNamespace(
            prompt_token_count=2, candidates_token_count=2, total_token_count=4
        ),
        candidates=[SimpleNamespace(finish_reason="STOP")],
    )
    mock_client = MagicMock()
    mock_client.aio.models.generate_content = AsyncMock(
        side_effect=[TimeoutError("timeout"), fake_gemini]
    )

    with (
        patch("app.providers.registry.get_settings", return_value=settings),
        patch("app.services.execution_service.get_settings", return_value=settings),
        patch("app.providers.gemini.genai.Client", return_value=mock_client),
    ):
        res = await client.post(
            "/api/v1/chat/completions",
            json={"provider": "gemini", "messages": [{"role": "user", "content": "Hi"}]},
        )

    assert res.status_code == 200
    body = res.json()
    assert body["attempt_count"] == 2
    assert body["fallback_occurred"] is False
    assert body["attempts"][0]["failure_category"] == "timeout"
    assert body["attempts"][1]["status"] == "success"


async def test_permanent_auth_error_not_retried(client):
    settings = _fast_settings()
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(
        side_effect=RuntimeError("401 Unauthorized: invalid api key")
    )

    with (
        patch("app.providers.registry.get_settings", return_value=settings),
        patch("app.services.execution_service.get_settings", return_value=settings),
        patch("app.providers.openai_provider.openai.AsyncOpenAI", return_value=mock_client),
    ):
        res = await client.post(
            "/api/v1/chat/completions",
            json={"provider": "openai", "messages": [{"role": "user", "content": "Hi"}]},
        )

    assert res.status_code == 401
    assert mock_client.chat.completions.create.await_count == 1


async def test_fallback_after_retry_exhaustion_and_no_duplicate_provider(client):
    settings = _fast_settings()

    # Gemini fails twice (initial + 1 retry) with 429 rate limit
    mock_gemini = MagicMock()
    mock_gemini.aio.models.generate_content = AsyncMock(
        side_effect=RuntimeError("429 Too Many Requests: rate limit")
    )

    # OpenAI (next by priority: 20) succeeds
    fake_openai = SimpleNamespace(
        model="gpt-4o-mini",
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content="Fallback OpenAI"),
                finish_reason="stop",
            )
        ],
        usage=SimpleNamespace(prompt_tokens=3, completion_tokens=3, total_tokens=6),
    )
    mock_openai = MagicMock()
    mock_openai.chat.completions.create = AsyncMock(return_value=fake_openai)

    with (
        patch("app.providers.registry.get_settings", return_value=settings),
        patch("app.services.execution_service.get_settings", return_value=settings),
        patch("app.providers.gemini.genai.Client", return_value=mock_gemini),
        patch("app.providers.openai_provider.openai.AsyncOpenAI", return_value=mock_openai),
    ):
        res = await client.post(
            "/api/v1/chat/completions",
            json={"messages": [{"role": "user", "content": "Hi"}]},
        )

    assert res.status_code == 200
    body = res.json()
    assert body["selected_provider"] == "gemini"
    assert body["provider"] == "openai"
    assert body["fallback_occurred"] is True
    assert body["attempt_count"] == 3  # 2 gemini + 1 openai

    logs_res = await client.get("/api/v1/logs")
    assert logs_res.status_code == 200
    logs = logs_res.json()
    assert len(logs) == 1
    assert logs[0]["attempted_providers"] == ["gemini", "openai"]
    assert logs[0]["final_status"] == "success"


async def test_all_providers_fail_returns_error_and_logs_failure(client):
    settings = _fast_settings()

    mock_gemini = MagicMock()
    mock_gemini.aio.models.generate_content = AsyncMock(
        side_effect=RuntimeError("500 Internal Server Error")
    )
    mock_openai = MagicMock()
    mock_openai.chat.completions.create = AsyncMock(
        side_effect=RuntimeError("503 Service Unavailable")
    )
    mock_groq = MagicMock()
    mock_groq.chat.completions.create = AsyncMock(
        side_effect=TimeoutError("timed out")
    )

    with (
        patch("app.providers.registry.get_settings", return_value=settings),
        patch("app.services.execution_service.get_settings", return_value=settings),
        patch("app.providers.gemini.genai.Client", return_value=mock_gemini),
        patch("app.providers.openai_provider.openai.AsyncOpenAI", return_value=mock_openai),
        patch("app.providers.groq_provider.groq.AsyncGroq", return_value=mock_groq),
    ):
        res = await client.post(
            "/api/v1/chat/completions",
            json={"messages": [{"role": "user", "content": "Hi"}]},
        )

    assert res.status_code == 504
    logs = (await client.get("/api/v1/logs")).json()
    assert logs[0]["final_status"] == "failed"
    assert logs[0]["attempted_providers"] == ["gemini", "openai", "groq"]
    assert logs[0]["attempt_count"] == 6
