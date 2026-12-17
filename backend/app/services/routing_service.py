from collections import OrderedDict
from datetime import UTC, datetime

from fastapi import status
from sqlalchemy import select

from app.core.database import get_session_factory
from app.core.exceptions import ProviderNotConfiguredError, RoutingError
from app.models.routing import RoutingConfig, RoutingDecision
from app.providers.base import BaseLLMProvider
from app.providers.registry import build_providers
from app.schemas.chat import ChatCompletionRequest, ProviderName
from app.schemas.routing import (
    ProviderRoutingRule,
    RoutingConfigSchema,
    RoutingDecisionSchema,
)

_DEFAULT_CONFIG = RoutingConfigSchema(
    strategy="priority",
    default_provider="gemini",
    providers={
        "gemini": ProviderRoutingRule(
            enabled=True,
            priority=10,
            supported_models=["gemini-2.5-flash", "gemini-2.5-pro"],
            cost_per_1k_tokens=0.0005,
            avg_latency_ms=250.0,
            capabilities=["chat", "reasoning", "vision"],
        ),
        "openai": ProviderRoutingRule(
            enabled=True,
            priority=20,
            supported_models=["gpt-4o-mini", "gpt-4o"],
            cost_per_1k_tokens=0.0015,
            avg_latency_ms=300.0,
            capabilities=["chat", "reasoning", "json_mode"],
        ),
        "groq": ProviderRoutingRule(
            enabled=True,
            priority=30,
            supported_models=["llama-3.3-70b-versatile", "mixtral-8x7b-32768"],
            cost_per_1k_tokens=0.0003,
            avg_latency_ms=120.0,
            capabilities=["chat", "fast_inference"],
        ),
    },
)

_in_memory_config: RoutingConfigSchema = _DEFAULT_CONFIG.model_copy(deep=True)
_in_memory_decisions: OrderedDict[str, RoutingDecisionSchema] = OrderedDict()
_MAX_IN_MEMORY_DECISIONS = 1000


async def get_routing_config() -> RoutingConfigSchema:
    """Load routing configuration from PostgreSQL if available, else in-memory."""
    factory = get_session_factory()
    if factory is not None:
        async with factory() as session:
            stmt = select(RoutingConfig).order_by(RoutingConfig.updated_at.desc()).limit(1)
            result = await session.execute(stmt)
            row = result.scalar_one_or_none()
            if row is not None:
                return RoutingConfigSchema(
                    strategy=row.strategy,  # type: ignore[arg-type]
                    default_provider=row.default_provider,  # type: ignore[arg-type]
                    providers={
                        k: ProviderRoutingRule(**v)
                        for k, v in row.provider_configs.items()
                    },
                )
    return _in_memory_config.model_copy(deep=True)


async def update_routing_config(new_config: RoutingConfigSchema) -> RoutingConfigSchema:
    """Validate and persist routing configuration."""
    global _in_memory_config
    if new_config.default_provider not in new_config.providers:
        raise RoutingError(
            f"default_provider '{new_config.default_provider}' must exist in providers.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    _in_memory_config = new_config.model_copy(deep=True)

    factory = get_session_factory()
    if factory is not None:
        async with factory() as session:
            stmt = select(RoutingConfig).limit(1)
            result = await session.execute(stmt)
            row = result.scalar_one_or_none()
            serialized = {k: v.model_dump() for k, v in new_config.providers.items()}
            if row is None:
                row = RoutingConfig(
                    strategy=new_config.strategy,
                    default_provider=new_config.default_provider,
                    provider_configs=serialized,
                )
                session.add(row)
            else:
                row.strategy = new_config.strategy
                row.default_provider = new_config.default_provider
                row.provider_configs = serialized
            await session.commit()

    return new_config


async def record_routing_decision(decision: RoutingDecisionSchema) -> None:
    """Persist routing decision in PostgreSQL (if configured) and in-memory cache."""
    _in_memory_decisions[decision.request_id] = decision
    while len(_in_memory_decisions) > _MAX_IN_MEMORY_DECISIONS:
        _in_memory_decisions.popitem(last=False)

    factory = get_session_factory()
    if factory is not None:
        async with factory() as session:
            row = RoutingDecision(
                request_id=decision.request_id,
                selected_provider=decision.selected_provider,
                selected_model=decision.selected_model,
                strategy=decision.strategy,
                reason=decision.reason,
                routed_at=decision.routed_at,
            )
            session.add(row)
            await session.commit()


async def get_routing_decision(request_id: str) -> RoutingDecisionSchema | None:
    """Retrieve a recorded routing decision by request_id."""
    if request_id in _in_memory_decisions:
        return _in_memory_decisions[request_id]

    factory = get_session_factory()
    if factory is not None:
        async with factory() as session:
            stmt = select(RoutingDecision).where(RoutingDecision.request_id == request_id)
            result = await session.execute(stmt)
            row = result.scalar_one_or_none()
            if row is not None:
                return RoutingDecisionSchema(
                    request_id=row.request_id,
                    selected_provider=row.selected_provider,  # type: ignore[arg-type]
                    selected_model=row.selected_model,
                    strategy=row.strategy,  # type: ignore[arg-type]
                    reason=row.reason,
                    routed_at=row.routed_at,
                )
    return None


async def select_provider(
    request: ChatCompletionRequest,
    request_id: str,
) -> tuple[BaseLLMProvider, RoutingDecisionSchema]:
    """Select an eligible provider according to the active routing strategy."""
    config = await get_routing_config()
    adapters = build_providers()

    # Explicit provider selection
    if request.provider is not None:
        adapter = adapters[request.provider]
        rule = config.providers.get(request.provider, ProviderRoutingRule())
        if not adapter.is_configured():
            raise ProviderNotConfiguredError(request.provider)
        if not rule.enabled:
            raise RoutingError(f"Provider '{request.provider}' is disabled by routing config.")
        if (
            request.model
            and rule.supported_models
            and request.model not in rule.supported_models
        ):
            raise RoutingError(
                f"Model '{request.model}' is not supported by provider '{request.provider}'.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        selected_model = adapter.resolve_model(request.model)
        decision = RoutingDecisionSchema(
            request_id=request_id,
            selected_provider=request.provider,
            selected_model=selected_model,
            strategy="explicit",
            reason=f"Explicitly selected provider '{request.provider}'.",
            routed_at=datetime.now(UTC),
        )
        await record_routing_decision(decision)
        return adapter, decision

    # Automatic routing: filter to configured + enabled providers
    candidates: list[tuple[ProviderName, BaseLLMProvider, ProviderRoutingRule]] = []
    for name, adapter in adapters.items():
        rule = config.providers.get(name)
        if rule is None or not rule.enabled or not adapter.is_configured():
            continue
        if (
            request.model
            and rule.supported_models
            and request.model not in rule.supported_models
        ):
            continue
        if (
            request.required_capability
            and request.required_capability not in rule.capabilities
        ):
            continue
        candidates.append((name, adapter, rule))

    if not candidates:
        raise RoutingError(
            "No configured and enabled provider satisfies the request constraints."
        )

    strategy = config.strategy
    if strategy == "priority":
        chosen_name, chosen_adapter, chosen_rule = min(
            candidates, key=lambda item: (item[2].priority, item[0])
        )
        reason = f"Selected '{chosen_name}' with highest priority ({chosen_rule.priority})."
    elif strategy == "lowest_cost":
        chosen_name, chosen_adapter, chosen_rule = min(
            candidates,
            key=lambda item: (item[2].cost_per_1k_tokens, item[2].priority, item[0]),
        )
        reason = (
            f"Selected '{chosen_name}' with lowest configured cost "
            f"(${chosen_rule.cost_per_1k_tokens}/1k tokens)."
        )
    elif strategy == "lowest_latency":
        chosen_name, chosen_adapter, chosen_rule = min(
            candidates,
            key=lambda item: (item[2].avg_latency_ms, item[2].priority, item[0]),
        )
        reason = (
            f"Selected '{chosen_name}' with lowest observed latency "
            f"({chosen_rule.avg_latency_ms} ms)."
        )
    elif strategy == "capability":
        chosen_name, chosen_adapter, chosen_rule = min(
            candidates, key=lambda item: (item[2].priority, item[0])
        )
        cap = request.required_capability or "chat"
        reason = f"Selected '{chosen_name}' matching capability '{cap}'."
    else:  # explicit strategy without provider in request -> use default_provider
        match = [c for c in candidates if c[0] == config.default_provider]
        if not match:
            raise RoutingError(
                f"Default provider '{config.default_provider}' is not available."
            )
        chosen_name, chosen_adapter, chosen_rule = match[0]
        reason = f"Selected default provider '{chosen_name}'."

    selected_model = chosen_adapter.resolve_model(request.model)
    decision = RoutingDecisionSchema(
        request_id=request_id,
        selected_provider=chosen_name,
        selected_model=selected_model,
        strategy=strategy,
        reason=reason,
        routed_at=datetime.now(UTC),
    )
    await record_routing_decision(decision)
    return chosen_adapter, decision
