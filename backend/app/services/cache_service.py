import hashlib
import json
import logging

from app.core.config import get_settings
from app.core.redis import check_redis_connection, get_redis_client
from app.schemas.chat import ChatCompletionRequest, ChatCompletionResponse
from app.schemas.usage import CacheStatsResponse

logger = logging.getLogger(__name__)

_CACHE_PREFIX = "nexus:cache:resp:"
_HITS_KEY = "nexus:cache:hits"
_MISSES_KEY = "nexus:cache:misses"


def get_runtime_cache_settings() -> tuple[bool, int]:
    """Return (cache_enabled, default_ttl_seconds)."""
    settings = get_settings()
    return settings.cache_enabled, settings.default_cache_ttl_seconds


def build_cache_key(
    request: ChatCompletionRequest,
    scope_id: str,
) -> str:
    """Build a deterministic SHA-256 cache key without any secrets or raw API keys."""
    payload = {
        "scope": scope_id,
        "provider": request.provider or "auto",
        "model": request.model or "default",
        "messages": [m.model_dump() for m in request.messages],
        "temperature": request.temperature,
        "max_tokens": request.max_tokens,
        "required_capability": request.required_capability,
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(encoded).hexdigest()
    return f"{_CACHE_PREFIX}{digest}"


async def get_cached_response(cache_key: str) -> ChatCompletionResponse | None:
    """Retrieve a cached ChatCompletionResponse from Redis if enabled and available."""
    enabled, _ = get_runtime_cache_settings()
    if not enabled:
        return None
    client = get_redis_client()
    if client is None:
        return None
    try:
        raw = await client.get(cache_key)
        if raw is None:
            await client.incr(_MISSES_KEY)
            return None
        await client.incr(_HITS_KEY)
        return ChatCompletionResponse.model_validate_json(raw)
    except Exception as exc:
        logger.warning("Redis cache get failed: %s", exc)
        return None


async def set_cached_response(
    cache_key: str,
    response: ChatCompletionResponse,
    ttl_seconds: int | None = None,
) -> None:
    """Store a successful ChatCompletionResponse in Redis with TTL."""
    enabled, default_ttl = get_runtime_cache_settings()
    if not enabled:
        return
    client = get_redis_client()
    if client is None:
        return
    ttl = ttl_seconds or default_ttl
    try:
        await client.set(cache_key, response.model_dump_json(), ex=ttl)
    except Exception as exc:
        logger.warning("Redis cache set failed: %s", exc)


async def invalidate_cache() -> int:
    """Delete all cached completion responses from Redis."""
    client = get_redis_client()
    if client is None:
        return 0
    try:
        keys = [k async for k in client.scan_iter(match=f"{_CACHE_PREFIX}*")]
        if not keys:
            return 0
        return int(await client.delete(*keys))
    except Exception as exc:
        logger.warning("Redis cache invalidation failed: %s", exc)
        return 0


async def get_cache_stats() -> CacheStatsResponse:
    """Return Redis cache status and hit/miss metrics."""
    enabled, default_ttl = get_runtime_cache_settings()
    _, redis_status = await check_redis_connection()
    hits = 0
    misses = 0
    client = get_redis_client()
    if client is not None and redis_status == "connected":
        try:
            hits = int(await client.get(_HITS_KEY) or 0)
            misses = int(await client.get(_MISSES_KEY) or 0)
        except Exception as exc:
            logger.warning("Failed to read cache stats: %s", exc)
    total = hits + misses
    hit_ratio = round(hits / total, 4) if total > 0 else 0.0
    return CacheStatsResponse(
        enabled=enabled,
        redis_status=redis_status,
        default_ttl_seconds=default_ttl,
        hits=hits,
        misses=misses,
        hit_ratio=hit_ratio,
    )
