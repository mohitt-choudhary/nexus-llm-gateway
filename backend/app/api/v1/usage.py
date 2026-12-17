from fastapi import APIRouter, Depends

from app.api.v1.keys import require_admin
from app.core.config import get_settings
from app.schemas.usage import (
    CacheStatsResponse,
    GatewayRuntimeSettings,
    UsageSummaryResponse,
)
from app.services.cache_service import get_cache_stats, invalidate_cache
from app.services.usage_service import get_usage_summary

router = APIRouter(tags=["Usage & Cache"], dependencies=[Depends(require_admin)])


@router.get("/usage/summary", response_model=UsageSummaryResponse)
async def read_usage_summary() -> UsageSummaryResponse:
    """Return gateway-wide usage and analytics summary."""
    return get_usage_summary()


@router.get("/cache/stats", response_model=CacheStatsResponse)
async def read_cache_stats() -> CacheStatsResponse:
    """Return Redis cache status and hit/miss statistics."""
    return await get_cache_stats()


@router.delete("/cache")
async def clear_cache() -> dict[str, int]:
    """Invalidate all cached completion responses."""
    deleted = await invalidate_cache()
    return {"deleted_keys": deleted}


@router.get("/settings", response_model=GatewayRuntimeSettings)
async def read_runtime_settings() -> GatewayRuntimeSettings:
    """Return current cache and rate-limit defaults."""
    s = get_settings()
    return GatewayRuntimeSettings(
        cache_enabled=s.cache_enabled,
        default_cache_ttl_seconds=s.default_cache_ttl_seconds,
        default_rate_limit_rpm=s.default_rate_limit_rpm,
        default_daily_quota=s.default_daily_quota,
    )


@router.put(
    "/settings",
    response_model=GatewayRuntimeSettings,
)
async def update_runtime_settings(
    payload: GatewayRuntimeSettings,
) -> GatewayRuntimeSettings:
    """Update runtime cache and rate-limit defaults."""
    s = get_settings()
    s.cache_enabled = payload.cache_enabled
    s.default_cache_ttl_seconds = payload.default_cache_ttl_seconds
    s.default_rate_limit_rpm = payload.default_rate_limit_rpm
    s.default_daily_quota = payload.default_daily_quota
    return payload
