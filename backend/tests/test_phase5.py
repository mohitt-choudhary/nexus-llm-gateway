from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.config import Settings
from app.schemas.chat import ChatCompletionRequest, ChatMessage
from app.services import api_key_service, cache_service, usage_service
from app.services.rate_limit_service import RateLimitExceededError, check_rate_limit


@pytest.fixture(autouse=True)
def reset_phase5_state():
    api_key_service._in_memory_keys.clear()
    usage_service._usage_events.clear()
    with patch("app.api.v1.keys.get_settings", return_value=Settings(admin_api_key="test-admin")):
        yield
    api_key_service._in_memory_keys.clear()
    usage_service._usage_events.clear()


ADMIN_HEADERS = {"X-Admin-Key": "test-admin"}


async def test_api_key_lifecycle_and_revocation(client):
    create_res = await client.post(
        "/api/v1/keys",
        headers=ADMIN_HEADERS,
        json={
            "name": "test-app",
            "description": "Integration test key",
            "rate_limit_rpm": 10,
            "daily_quota": 100,
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["raw_key"].startswith("nx_")
    key_id = created["id"]
    raw_key = created["raw_key"]

    list_res = await client.get("/api/v1/keys", headers=ADMIN_HEADERS)
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1
    assert "raw_key" not in list_res.json()[0]

    # Revoke key
    del_res = await client.delete(f"/api/v1/keys/{key_id}", headers=ADMIN_HEADERS)
    assert del_res.status_code == 200
    assert del_res.json()["is_active"] is False

    # Revoked key cannot access chat endpoint
    chat_res = await client.post(
        "/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {raw_key}"},
        json={"messages": [{"role": "user", "content": "Hello"}]},
    )
    assert chat_res.status_code == 401


async def test_expired_api_key_rejected(client):
    expired_at = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
    create_res = await client.post(
        "/api/v1/keys",
        headers=ADMIN_HEADERS,
        json={"name": "expired-key", "expires_at": expired_at},
    )
    raw_key = create_res.json()["raw_key"]

    chat_res = await client.post(
        "/api/v1/chat/completions",
        headers={"X-API-Key": raw_key},
        json={"messages": [{"role": "user", "content": "Hello"}]},
    )
    assert chat_res.status_code == 401


async def test_cache_key_excludes_secrets_and_isolates_scopes():
    req = ChatCompletionRequest(
        provider="gemini",
        model="gemini-2.5-flash",
        messages=[ChatMessage(role="user", content="Hi")],
    )
    k1 = cache_service.build_cache_key(req, scope_id="key-1")
    k2 = cache_service.build_cache_key(req, scope_id="key-2")
    assert k1 != k2
    assert "key-1" not in k1


async def test_rate_limit_enforced_with_mock_redis():
    mock_redis = MagicMock()
    mock_redis.eval = AsyncMock(return_value=[11, 11])

    with (
        patch("app.services.rate_limit_service.get_redis_client", return_value=mock_redis),
        pytest.raises(RateLimitExceededError) as exc_info,
    ):
        await check_rate_limit("key-1", rpm_limit=10, daily_quota=100)

    assert exc_info.value.status_code == 429
    assert exc_info.value.retry_after_seconds >= 1


async def test_usage_summary_and_cache_stats(client):
    settings = Settings(gemini_api_key="g-key")
    fake_gemini = SimpleNamespace(
        text="Hello!",
        usage_metadata=SimpleNamespace(
            prompt_token_count=4, candidates_token_count=2, total_token_count=6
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
            json={"provider": "gemini", "messages": [{"role": "user", "content": "Hi"}]},
        )
    assert res.status_code == 200

    summary = (await client.get("/api/v1/usage/summary", headers=ADMIN_HEADERS)).json()
    assert summary["total_requests"] == 1
    assert summary["successful_requests"] == 1
    assert summary["total_tokens"] == 6

    cache_stats = (await client.get("/api/v1/cache/stats", headers=ADMIN_HEADERS)).json()
    assert cache_stats["redis_status"] == "not_configured"
