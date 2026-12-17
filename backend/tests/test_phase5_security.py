from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.config import Settings
from app.core.exceptions import NexusError
from app.services import api_key_service, usage_service
from app.services.rate_limit_service import check_rate_limit


@pytest.fixture(autouse=True)
def reset_security_state():
    api_key_service._in_memory_keys.clear()
    usage_service._usage_events.clear()
    yield
    api_key_service._in_memory_keys.clear()
    usage_service._usage_events.clear()


async def test_admin_endpoints_reject_missing_and_invalid_admin_key(client):
    settings = Settings(admin_api_key="super-secret-admin")
    with patch("app.api.v1.keys.get_settings", return_value=settings):
        for method, path in [
            ("GET", "/api/v1/keys"),
            ("POST", "/api/v1/keys"),
            ("GET", "/api/v1/usage/summary"),
            ("GET", "/api/v1/cache/stats"),
            ("DELETE", "/api/v1/cache"),
            ("GET", "/api/v1/settings"),
        ]:
            res_missing = await client.request(method, path)
            assert res_missing.status_code == 401

            res_invalid = await client.request(
                method, path, headers={"X-Admin-Key": "wrong-key"}
            )
            assert res_invalid.status_code == 401


async def test_public_key_cannot_access_admin_endpoints(client):
    settings = Settings(admin_api_key="super-secret-admin")
    with patch("app.api.v1.keys.get_settings", return_value=settings):
        create_res = await client.post(
            "/api/v1/keys",
            headers={"X-Admin-Key": "super-secret-admin"},
            json={"name": "public-app"},
        )
        raw_key = create_res.json()["raw_key"]

        res = await client.get(
            "/api/v1/keys",
            headers={"X-Admin-Key": raw_key, "Authorization": f"Bearer {raw_key}"},
        )
        assert res.status_code == 401


async def test_rate_limit_fail_closed_when_redis_unavailable():
    settings = Settings(rate_limit_fail_open=False)
    with (
        patch("app.services.rate_limit_service.get_settings", return_value=settings),
        patch("app.services.rate_limit_service.get_redis_client", return_value=None),
        pytest.raises(NexusError) as exc_info,
    ):
        await check_rate_limit("key-1", rpm_limit=60, daily_quota=1000)

    assert exc_info.value.status_code == 503


async def test_cache_bypass_and_redis_unavailable_safe_for_llm(client):
    settings = Settings(gemini_api_key="g-key", cache_enabled=True)
    fake_gemini = SimpleNamespace(
        text="OK",
        usage_metadata=SimpleNamespace(
            prompt_token_count=1, candidates_token_count=1, total_token_count=2
        ),
        candidates=[SimpleNamespace(finish_reason="STOP")],
    )
    mock_client = MagicMock()
    mock_client.aio.models.generate_content = AsyncMock(return_value=fake_gemini)

    with (
        patch("app.providers.registry.get_settings", return_value=settings),
        patch("app.services.cache_service.get_redis_client", return_value=None),
        patch("app.providers.gemini.genai.Client", return_value=mock_client),
    ):
        res = await client.post(
            "/api/v1/chat/completions",
            headers={"X-Cache-Bypass": "true"},
            json={"provider": "gemini", "messages": [{"role": "user", "content": "Hi"}]},
        )

    assert res.status_code == 200
    assert res.json()["cache_hit"] is False
