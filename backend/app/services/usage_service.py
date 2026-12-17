from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime

from app.schemas.usage import (
    DailyUsagePoint,
    ProviderModelBreakdown,
    UsageSummaryResponse,
)


@dataclass
class _UsageEvent:
    key_id: str | None
    provider: str
    model: str
    success: bool
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cache_hit: bool
    date: str


_usage_events: list[_UsageEvent] = []


def record_usage_event(
    *,
    key_id: str | None,
    provider: str,
    model: str,
    success: bool,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    total_tokens: int = 0,
    cache_hit: bool = False,
) -> None:
    """Record a request usage event for analytics."""
    _usage_events.append(
        _UsageEvent(
            key_id=key_id,
            provider=provider,
            model=model,
            success=success,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            cache_hit=cache_hit,
            date=datetime.now(UTC).strftime("%Y-%m-%d"),
        )
    )


def get_usage_summary(key_id: str | None = None) -> UsageSummaryResponse:
    """Aggregate usage metrics globally or for a specific API key."""
    events = [e for e in _usage_events if key_id is None or e.key_id == key_id]

    total_requests = len(events)
    successful_requests = sum(1 for e in events if e.success)
    failed_requests = total_requests - successful_requests
    prompt_tokens = sum(e.prompt_tokens for e in events)
    completion_tokens = sum(e.completion_tokens for e in events)
    total_tokens = sum(e.total_tokens for e in events)
    cache_hits = sum(1 for e in events if e.cache_hit)
    cache_misses = total_requests - cache_hits
    cache_hit_ratio = round(cache_hits / total_requests, 4) if total_requests > 0 else 0.0

    pm_map: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
    daily_map: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0])

    for e in events:
        pm_map[(e.provider, e.model)][0] += 1
        pm_map[(e.provider, e.model)][1] += e.total_tokens

        d = daily_map[e.date]
        d[0] += 1
        if e.success:
            d[1] += 1
        else:
            d[2] += 1
        d[3] += e.total_tokens

    breakdown = [
        ProviderModelBreakdown(
            provider=prov,
            model=mod,
            requests=counts[0],
            total_tokens=counts[1],
        )
        for (prov, mod), counts in sorted(pm_map.items())
    ]

    daily = [
        DailyUsagePoint(
            date=day,
            total_requests=vals[0],
            successful_requests=vals[1],
            failed_requests=vals[2],
            total_tokens=vals[3],
        )
        for day, vals in sorted(daily_map.items())
    ]

    return UsageSummaryResponse(
        total_requests=total_requests,
        successful_requests=successful_requests,
        failed_requests=failed_requests,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        estimated_cost_usd=None,
        cache_hits=cache_hits,
        cache_misses=cache_misses,
        cache_hit_ratio=cache_hit_ratio,
        breakdown=breakdown,
        daily=daily,
    )
