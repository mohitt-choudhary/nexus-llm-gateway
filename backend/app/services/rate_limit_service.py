import logging
import time
from datetime import UTC, datetime

from fastapi import status

from app.core.config import get_settings
from app.core.exceptions import NexusError
from app.core.metrics import RATE_LIMIT_REJECTIONS_TOTAL
from app.core.redis import get_redis_client

logger = logging.getLogger(__name__)

# Atomic Lua script: increments minute and day counters, sets TTLs on first write,
# and returns [min_count, day_count].
_RATE_LIMIT_LUA = """
local min_key = KEYS[1]
local day_key = KEYS[2]
local min_ttl = tonumber(ARGV[1])
local day_ttl = tonumber(ARGV[2])

local min_count = redis.call('INCR', min_key)
if min_count == 1 then
    redis.call('EXPIRE', min_key, min_ttl)
end

local day_count = redis.call('INCR', day_key)
if day_count == 1 then
    redis.call('EXPIRE', day_key, day_ttl)
end

return {min_count, day_count}
"""


class RateLimitExceededError(NexusError):
    """Raised when an API key exceeds its RPM or daily quota."""

    def __init__(self, message: str, retry_after_seconds: int):
        self.retry_after_seconds = retry_after_seconds
        super().__init__(message, status_code=status.HTTP_429_TOO_MANY_REQUESTS)


async def check_rate_limit(key_id: str, rpm_limit: int, daily_quota: int) -> None:
    """Enforce per-key RPM and daily quota using an atomic Redis Lua script.

    Defaults to fail-closed (503) when Redis is unavailable unless
    RATE_LIMIT_FAIL_OPEN=true is explicitly configured.
    """
    settings = get_settings()
    client = get_redis_client()
    if client is None:
        if settings.rate_limit_fail_open:
            logger.warning("Redis unconfigured; rate limiting failing open by policy.")
            return
        raise NexusError(
            "Rate limiting service unavailable (Redis not configured).",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    now = datetime.now(UTC)
    minute_bucket = int(time.time() // 60)
    day_bucket = now.strftime("%Y-%m-%d")

    min_key = f"nexus:rl:min:{key_id}:{minute_bucket}"
    day_key = f"nexus:rl:day:{key_id}:{day_bucket}"

    try:
        results = await client.eval(_RATE_LIMIT_LUA, 2, min_key, day_key, 120, 90000)
        min_count = int(results[0])
        day_count = int(results[1])

        if min_count > rpm_limit:
            RATE_LIMIT_REJECTIONS_TOTAL.inc()
            retry_after = 60 - int(time.time() % 60)
            raise RateLimitExceededError(
                f"Rate limit exceeded ({rpm_limit} requests/minute).",
                retry_after_seconds=max(1, retry_after),
            )

        if day_count > daily_quota:
            raise RateLimitExceededError(
                f"Daily quota exceeded ({daily_quota} requests/day).",
                retry_after_seconds=3600,
            )
    except RateLimitExceededError:
        raise
    except Exception as exc:
        logger.warning("Redis rate limit check failed: %s", exc)
        if settings.rate_limit_fail_open:
            return
        raise NexusError(
            "Rate limiting service unavailable.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        ) from exc
