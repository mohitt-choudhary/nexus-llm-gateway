from pydantic import BaseModel


class ProviderModelBreakdown(BaseModel):
    """Usage breakdown by provider and model."""

    provider: str
    model: str
    requests: int
    total_tokens: int


class DailyUsagePoint(BaseModel):
    """Daily aggregated usage summary."""

    date: str
    total_requests: int
    successful_requests: int
    failed_requests: int
    total_tokens: int


class UsageSummaryResponse(BaseModel):
    """Gateway-wide or per-key usage summary."""

    total_requests: int
    successful_requests: int
    failed_requests: int
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost_usd: float | None = None
    cache_hits: int
    cache_misses: int
    cache_hit_ratio: float
    breakdown: list[ProviderModelBreakdown]
    daily: list[DailyUsagePoint]


class CacheStatsResponse(BaseModel):
    """Redis cache status and hit/miss statistics."""

    enabled: bool
    redis_status: str
    default_ttl_seconds: int
    hits: int
    misses: int
    hit_ratio: float


class GatewayRuntimeSettings(BaseModel):
    """Runtime-configurable cache and rate-limit defaults."""

    cache_enabled: bool
    default_cache_ttl_seconds: int
    default_rate_limit_rpm: int
    default_daily_quota: int
