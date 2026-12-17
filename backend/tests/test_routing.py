from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.config import Settings
from app.services import routing_service


@pytest.fixture(autouse=True)
def reset_routing_state():
    routing_service._in_memory_config = routing_service._DEFAULT_CONFIG.model_copy(
        deep=True
    )
    routing_service._in_memory_decisions.clear()
    yield
    routing_service._in_memory_config = routing_service._DEFAULT_CONFIG.model_copy(
        deep=True
    )
    routing_service._in_memory_decisions.clear()


def _all_configured_settings() -> Settings:
    return Settings(
        gemini_api_key="g-key",
        openai_api_key="o-key",
        groq_api_key="q-key",
    )


async def test_get_and_update_routing_config(client):
    res = await client.get("/api/v1/routing/config")
    assert res.status_code == 200
    cfg = res.json()
    assert cfg["strategy"] == "priority"

    cfg["strategy"] = "lowest_cost"
    put_res = await client.put("/api/v1/routing/config", json=cfg)
    assert put_res.status_code == 200
    assert put_res.json()["strategy"] == "lowest_cost"


async def test_invalid_routing_config_rejected(client):
    res = await client.get("/api/v1/routing/config")
    cfg = res.json()
    del cfg["providers"]["gemini"]
    put_res = await client.put("/api/v1/routing/config", json=cfg)
    assert put_res.status_code == 400


async def test_priority_routing_selects_highest_priority(client):
    settings = _all_configured_settings()
    fake_gemini = SimpleNamespace(
        text="Routed to Gemini",
        usage_metadata=SimpleNamespace(
            prompt_token_count=2, candidates_token_count=2, total_token_count=4
        ),
        candidates=[SimpleNamespace(finish_reason="STOP")],
    )
    mock_client = MagicMock()
    mock_client.aio.models.generate_content = AsyncMock(return_value=fake_gemini)

    with (
        patch("app.providers.registry.get_settings", return_value=settings),
        patch("app.providers.gemini.genai.Client", return_value=mock_client),
    ):
        res = await client.post(
            "/api/v1/chat/completions",
            json={"messages": [{"role": "user", "content": "Hello"}]},
        )

    assert res.status_code == 200
    body = res.json()
    assert body["provider"] == "gemini"
    assert body["routing_strategy"] == "priority"

    decision_res = await client.get(f"/api/v1/routing/decision/{body['request_id']}")
    assert decision_res.status_code == 200
    assert decision_res.json()["selected_provider"] == "gemini"


async def test_lowest_cost_and_lowest_latency_routing(client):
    settings = _all_configured_settings()
    cfg_res = await client.get("/api/v1/routing/config")
    cfg = cfg_res.json()

    for strategy in ("lowest_cost", "lowest_latency"):
        cfg["strategy"] = strategy
        await client.put("/api/v1/routing/config", json=cfg)

        fake_groq = SimpleNamespace(
            model="llama-3.3-70b-versatile",
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="From Groq"),
                    finish_reason="stop",
                )
            ],
            usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1, total_tokens=2),
        )
        mock_groq = MagicMock()
        mock_groq.chat.completions.create = AsyncMock(return_value=fake_groq)

        with (
            patch("app.providers.registry.get_settings", return_value=settings),
            patch("app.providers.groq_provider.groq.AsyncGroq", return_value=mock_groq),
        ):
            res = await client.post(
                "/api/v1/chat/completions",
                json={"messages": [{"role": "user", "content": "Hi"}]},
            )

        assert res.status_code == 200
        assert res.json()["provider"] == "groq"
        assert res.json()["routing_strategy"] == strategy


async def test_capability_and_model_filtering(client):
    settings = _all_configured_settings()
    cfg = (await client.get("/api/v1/routing/config")).json()
    cfg["strategy"] = "capability"
    await client.put("/api/v1/routing/config", json=cfg)

    fake_openai = SimpleNamespace(
        model="gpt-4o",
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content="JSON mode"),
                finish_reason="stop",
            )
        ],
        usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1, total_tokens=2),
    )
    mock_openai = MagicMock()
    mock_openai.chat.completions.create = AsyncMock(return_value=fake_openai)

    with (
        patch("app.providers.registry.get_settings", return_value=settings),
        patch("app.providers.openai_provider.openai.AsyncOpenAI", return_value=mock_openai),
    ):
        res = await client.post(
            "/api/v1/chat/completions",
            json={
                "model": "gpt-4o",
                "required_capability": "json_mode",
                "messages": [{"role": "user", "content": "Hi"}],
            },
        )

    assert res.status_code == 200
    assert res.json()["provider"] == "openai"
    assert res.json()["model"] == "gpt-4o"


async def test_no_available_providers_returns_503(client):
    settings = Settings(gemini_api_key=None, openai_api_key=None, groq_api_key=None)
    with patch("app.providers.registry.get_settings", return_value=settings):
        res = await client.post(
            "/api/v1/chat/completions",
            json={"messages": [{"role": "user", "content": "Hi"}]},
        )
    assert res.status_code == 503
    assert "No configured and enabled provider" in res.json()["error"]


async def test_decision_not_found_returns_404(client):
    res = await client.get("/api/v1/routing/decision/nonexistent-id")
    assert res.status_code == 404
