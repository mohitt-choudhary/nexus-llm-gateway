from collections import deque
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel

from app.providers.registry import list_provider_statuses

ProviderHealthState = Literal["unconfigured", "configured", "available", "degraded", "unavailable"]


class ProviderHealthInfo(BaseModel):
    """Rolling reliability and health status for a single provider."""

    name: str
    display_name: str
    configured: bool
    state: ProviderHealthState
    total_requests: int
    successful_requests: int
    failed_requests: int
    failure_rate: float
    avg_latency_ms: float | None = None


@dataclass
class _ProviderStats:
    outcomes: deque[bool] = field(default_factory=lambda: deque(maxlen=50))
    latencies_ms: deque[int] = field(default_factory=lambda: deque(maxlen=50))


_provider_stats: dict[str, _ProviderStats] = {}


def record_provider_outcome(provider: str, success: bool, latency_ms: int) -> None:
    """Record a provider execution outcome and latency for rolling health."""
    stats = _provider_stats.setdefault(provider, _ProviderStats())
    stats.outcomes.append(success)
    stats.latencies_ms.append(latency_ms)


def get_providers_health() -> list[ProviderHealthInfo]:
    """Compute current health state for all providers without fabricating metrics."""
    statuses = list_provider_statuses()
    results: list[ProviderHealthInfo] = []
    for p in statuses:
        stats = _provider_stats.get(p.name)
        total = len(stats.outcomes) if stats else 0
        successes = sum(1 for ok in stats.outcomes if ok) if stats else 0
        failures = total - successes
        failure_rate = round(failures / total, 4) if total > 0 else 0.0
        avg_lat = (
            round(sum(stats.latencies_ms) / len(stats.latencies_ms), 2)
            if stats and stats.latencies_ms
            else None
        )

        if not p.configured:
            state: ProviderHealthState = "unconfigured"
        elif total == 0:
            state = "configured"
        elif failure_rate >= 0.8:
            state = "unavailable"
        elif failure_rate > 0.2:
            state = "degraded"
        else:
            state = "available"

        results.append(
            ProviderHealthInfo(
                name=p.name,
                display_name=p.display_name,
                configured=p.configured,
                state=state,
                total_requests=total,
                successful_requests=successes,
                failed_requests=failures,
                failure_rate=failure_rate,
                avg_latency_ms=avg_lat,
            )
        )
    return results
