import logging

import redis.asyncio as aioredis

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_redis_client: aioredis.Redis | None = None


def get_redis_client() -> aioredis.Redis | None:
    """Return lazily initialized async Redis client if REDIS_URL is configured."""
    global _redis_client
    settings = get_settings()
    if not settings.redis_url:
        return None
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=5.0,
            socket_timeout=5.0,
            retry_on_timeout=True,
        )
    return _redis_client


async def check_redis_connection() -> tuple[bool, str]:
    """Verify Redis connectivity. Returns (is_healthy, detail)."""
    client = get_redis_client()
    if client is None:
        return False, "not_configured"
    try:
        await client.ping()
        return True, "connected"
    except Exception as exc:
        logger.warning("Redis readiness check failed: %s", exc)
        return False, "unreachable"


async def close_redis_client() -> None:
    """Close the async Redis client on application shutdown."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None
