from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.chat import ProviderName

RoutingStrategy = Literal[
    "priority",
    "lowest_cost",
    "lowest_latency",
    "explicit",
    "capability",
]


class ProviderRoutingRule(BaseModel):
    """Per-provider routing configuration."""

    enabled: bool = True
    priority: int = Field(default=100, ge=1, le=1000)
    supported_models: list[str] = Field(default_factory=list)
    cost_per_1k_tokens: float = Field(default=0.001, ge=0.0)
    avg_latency_ms: float = Field(default=200.0, ge=0.0)
    capabilities: list[str] = Field(default_factory=lambda: ["chat"])


class RoutingConfigSchema(BaseModel):
    """Full gateway routing configuration."""

    strategy: RoutingStrategy = "priority"
    default_provider: ProviderName = "gemini"
    providers: dict[ProviderName, ProviderRoutingRule]


class RoutingDecisionSchema(BaseModel):
    """Recorded routing decision for a single request."""

    request_id: str
    selected_provider: ProviderName
    selected_model: str
    strategy: RoutingStrategy
    reason: str
    routed_at: datetime
