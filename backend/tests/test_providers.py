from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from app.core.config import Settings


def _mock_settings(**overrides) -> Settings:
    defaults = {
        "gemini_api_key": "test-gemini-key",
        "openai_api_key": "test-openai-key",
        "groq_api_key": "test-groq-key",
        "provider_timeout_seconds": 5.0,
    }
    defaults.update(overrides)
    return Settings(**defaults)


async def test_list_providers_status(client):
    settings = _mock_settings(openai_api_key=None)
    with patch("app.providers.registry.get_settings", return_value=settings):
        res = await client.get("/api/v1/providers")

    assert res.status_code == 200
    data = {item["name"]: item for item in res.json()}
    assert data["gemini"]["configured"] is True
    assert data["openai"]["configured"] is False
    assert data["groq"]["configured"] is True


async def test_chat_completion_missing_api_key(client):
    settings = _mock_settings(gemini_api_key=None)
    with patch("app.providers.registry.get_settings", return_value=settings):
        res = await client.post(
            "/api/v1/chat/completions",
            json={
                "provider": "gemini",
                "messages": [{"role": "user", "content": "Hello"}],
            },
        )
    assert res.status_code == 503
    assert "not configured" in res.json()["error"]
    assert "request_id" in res.json()


async def test_chat_completion_invalid_request(client):
    res = await client.post(
        "/api/v1/chat/completions",
        json={"provider": "unknown", "messages": []},
    )
    assert res.status_code == 422


async def test_chat_completion_gemini_success(client):
    settings = _mock_settings()
    fake_response = SimpleNamespace(
        text="Hello from Gemini!",
        usage_metadata=SimpleNamespace(
            prompt_token_count=10,
            candidates_token_count=5,
            total_token_count=15,
        ),
        candidates=[SimpleNamespace(finish_reason="STOP")],
    )
    mock_client = MagicMock()
    mock_client.aio.models.generate_content = AsyncMock(return_value=fake_response)

    with (
        patch("app.providers.registry.get_settings", return_value=settings),
        patch("app.providers.gemini.genai.Client", return_value=mock_client),
    ):
        res = await client.post(
            "/api/v1/chat/completions",
            json={
                "provider": "gemini",
                "messages": [
                    {"role": "system", "content": "Be concise."},
                    {"role": "user", "content": "Hi"},
                ],
                "temperature": 0.5,
                "max_tokens": 100,
            },
        )

    assert res.status_code == 200
    body = res.json()
    assert body["provider"] == "gemini"
    assert body["model"] == settings.gemini_default_model
    assert body["content"] == "Hello from Gemini!"
    assert body["usage"] == {
        "prompt_tokens": 10,
        "completion_tokens": 5,
        "total_tokens": 15,
    }
    assert body["request_id"]


async def test_chat_completion_openai_success(client):
    settings = _mock_settings()
    fake_response = SimpleNamespace(
        model="gpt-4o-mini",
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content="Hello from OpenAI!"),
                finish_reason="stop",
            )
        ],
        usage=SimpleNamespace(prompt_tokens=8, completion_tokens=4, total_tokens=12),
    )
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(return_value=fake_response)

    with (
        patch("app.providers.registry.get_settings", return_value=settings),
        patch("app.providers.openai_provider.openai.AsyncOpenAI", return_value=mock_client),
    ):
        res = await client.post(
            "/api/v1/chat/completions",
            json={
                "provider": "openai",
                "model": "gpt-4o-mini",
                "messages": [{"role": "user", "content": "Hi"}],
            },
        )

    assert res.status_code == 200
    body = res.json()
    assert body["provider"] == "openai"
    assert body["model"] == "gpt-4o-mini"
    assert body["content"] == "Hello from OpenAI!"
    assert body["finish_reason"] == "stop"
    assert body["usage"]["total_tokens"] == 12


async def test_chat_completion_groq_success(client):
    settings = _mock_settings()
    fake_response = SimpleNamespace(
        model="llama-3.3-70b-versatile",
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content="Hello from Groq!"),
                finish_reason="stop",
            )
        ],
        usage=SimpleNamespace(prompt_tokens=6, completion_tokens=3, total_tokens=9),
    )
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(return_value=fake_response)

    with (
        patch("app.providers.registry.get_settings", return_value=settings),
        patch("app.providers.groq_provider.groq.AsyncGroq", return_value=mock_client),
    ):
        res = await client.post(
            "/api/v1/chat/completions",
            json={
                "provider": "groq",
                "messages": [{"role": "user", "content": "Hi"}],
            },
        )

    assert res.status_code == 200
    body = res.json()
    assert body["provider"] == "groq"
    assert body["content"] == "Hello from Groq!"
    assert body["usage"]["total_tokens"] == 9


async def test_chat_completion_timeout_error(client):
    settings = _mock_settings()
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(side_effect=TimeoutError("timed out"))

    with (
        patch("app.providers.registry.get_settings", return_value=settings),
        patch("app.providers.openai_provider.openai.AsyncOpenAI", return_value=mock_client),
    ):
        res = await client.post(
            "/api/v1/chat/completions",
            json={
                "provider": "openai",
                "messages": [{"role": "user", "content": "Hi"}],
            },
        )

    assert res.status_code == 504
    assert "timed out" in res.json()["error"]


async def test_chat_completion_provider_api_error(client):
    settings = _mock_settings()
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(side_effect=RuntimeError("upstream 500"))

    with (
        patch("app.providers.registry.get_settings", return_value=settings),
        patch("app.providers.groq_provider.groq.AsyncGroq", return_value=mock_client),
    ):
        res = await client.post(
            "/api/v1/chat/completions",
            json={
                "provider": "groq",
                "messages": [{"role": "user", "content": "Hi"}],
            },
        )

    assert res.status_code == 502
    assert "groq" in res.json()["error"].lower()
