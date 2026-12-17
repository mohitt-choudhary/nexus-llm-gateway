import asyncio
import logging
import time
from collections import OrderedDict
from datetime import UTC, datetime

from pydantic import BaseModel
from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import get_session_factory
from app.core.exceptions import NexusError
from app.core.metrics import (
    ACTIVE_PROVIDER_EXECUTIONS,
    LLM_FALLBACKS_TOTAL,
    LLM_REQUESTS_TOTAL,
    LLM_RETRIES_TOTAL,
    LLM_TOKENS_TOTAL,
)
from app.core.tracing import start_span
from app.models.execution import ExecutionLog
from app.providers.base import BaseLLMProvider
from app.providers.registry import build_providers
from app.schemas.chat import (
    AttemptRecord,
    ChatCompletionRequest,
    ChatCompletionResponse,
    ProviderName,
)
from app.services.provider_health_service import record_provider_outcome
from app.services.retry_service import (
    ClassifiedError,
    classify_error,
    compute_backoff_delay,
)
from app.services.routing_service import get_routing_config, select_provider

logger = logging.getLogger(__name__)


class ExecutionLogEntry(BaseModel):
    """Public execution log entry for observability."""

    request_id: str
    original_provider: ProviderName
    final_provider: ProviderName | None = None
    attempted_providers: list[ProviderName]
    attempt_count: int
    fallback_occurred: bool
    fallback_reason: str | None = None
    final_status: str
    failure_category: str | None = None
    total_duration_ms: int
    attempts: list[AttemptRecord]
    created_at: datetime


_in_memory_logs: OrderedDict[str, ExecutionLogEntry] = OrderedDict()
_MAX_IN_MEMORY_LOGS = 500


async def _record_execution_log(entry: ExecutionLogEntry) -> None:
    _in_memory_logs[entry.request_id] = entry
    while len(_in_memory_logs) > _MAX_IN_MEMORY_LOGS:
        _in_memory_logs.popitem(last=False)

    factory = get_session_factory()
    if factory is not None:
        async with factory() as session:
            row = ExecutionLog(
                request_id=entry.request_id,
                original_provider=entry.original_provider,
                final_provider=entry.final_provider,
                attempted_providers=list(entry.attempted_providers),
                attempt_count=entry.attempt_count,
                fallback_occurred=entry.fallback_occurred,
                fallback_reason=entry.fallback_reason,
                final_status=entry.final_status,
                failure_category=entry.failure_category,
                total_duration_ms=entry.total_duration_ms,
                attempts=[a.model_dump() for a in entry.attempts],
            )
            session.add(row)
            await session.commit()


async def list_execution_logs(limit: int = 50) -> list[ExecutionLogEntry]:
    """Return recent execution logs from PostgreSQL if configured, else in-memory."""
    factory = get_session_factory()
    if factory is not None:
        async with factory() as session:
            stmt = select(ExecutionLog).order_by(ExecutionLog.created_at.desc()).limit(limit)
            result = await session.execute(stmt)
            rows = result.scalars().all()
            return [
                ExecutionLogEntry(
                    request_id=r.request_id,
                    original_provider=r.original_provider,  # type: ignore[arg-type]
                    final_provider=r.final_provider,  # type: ignore[arg-type]
                    attempted_providers=r.attempted_providers,  # type: ignore[arg-type]
                    attempt_count=r.attempt_count,
                    fallback_occurred=r.fallback_occurred,
                    fallback_reason=r.fallback_reason,
                    final_status=r.final_status,
                    failure_category=r.failure_category,
                    total_duration_ms=r.total_duration_ms,
                    attempts=[AttemptRecord(**a) for a in r.attempts],
                    created_at=r.created_at,
                )
                for r in rows
            ]
    return list(reversed(list(_in_memory_logs.values())))[:limit]


async def _get_fallback_candidates(
    initial_adapter: BaseLLMProvider,
    payload: ChatCompletionRequest,
) -> list[BaseLLMProvider]:
    """Build ordered list of eligible providers without duplicates."""
    if payload.provider is not None:
        return [initial_adapter]

    config = await get_routing_config()
    adapters = build_providers()
    candidates: list[tuple[int, ProviderName, BaseLLMProvider]] = []

    for name, adapter in adapters.items():
        if name == initial_adapter.name:
            continue
        rule = config.providers.get(name)
        if rule is None or not rule.enabled or not adapter.is_configured():
            continue
        if payload.model and rule.supported_models and payload.model not in rule.supported_models:
            continue
        if payload.required_capability and payload.required_capability not in rule.capabilities:
            continue
        candidates.append((rule.priority, name, adapter))

    candidates.sort(key=lambda item: (item[0], item[1]))
    return [initial_adapter, *[item[2] for item in candidates]]


async def execute_with_fallback(
    payload: ChatCompletionRequest,
    request_id: str,
) -> ChatCompletionResponse:
    """Execute a chat completion with bounded retries and automatic provider fallback."""
    settings = get_settings()
    start_time = time.monotonic()
    deadline = start_time + settings.total_request_deadline_seconds

    initial_adapter, decision = await select_provider(payload, request_id=request_id)
    candidates = await _get_fallback_candidates(initial_adapter, payload)

    attempts: list[AttemptRecord] = []
    attempted_providers: list[ProviderName] = []
    last_error: ClassifiedError | None = None
    fallback_reason: str | None = None
    global_attempt = 0

    for idx, adapter in enumerate(candidates):
        if adapter.name in attempted_providers:
            continue
        attempted_providers.append(adapter.name)

        if idx > 0 and last_error is not None:
            fallback_reason = (
                f"Fallback from '{attempted_providers[idx - 1]}' "
                f"due to {last_error.category}: {last_error.message}"
            )

        max_attempts_for_provider = 1 + settings.max_retry_attempts
        for provider_attempt in range(1, max_attempts_for_provider + 1):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                last_error = ClassifiedError(
                    category="timeout",
                    retryable=False,
                    status_code=504,
                    message="Total request execution deadline exceeded.",
                )
                break

            global_attempt += 1
            attempt_start = time.monotonic()
            ACTIVE_PROVIDER_EXECUTIONS.labels(provider=adapter.name).inc()
            try:
                with start_span(
                    "llm.provider.execute",
                    attributes={"nexus.provider": adapter.name},
                ):
                    response = await adapter.chat_completion(payload, request_id=request_id)
                attempt_ms = int((time.monotonic() - attempt_start) * 1000)
                record_provider_outcome(adapter.name, True, attempt_ms)
                LLM_REQUESTS_TOTAL.labels(
                    provider=adapter.name, model=response.model, status="success"
                ).inc()
                LLM_TOKENS_TOTAL.labels(provider=adapter.name, type="prompt").inc(
                    response.usage.prompt_tokens
                )
                LLM_TOKENS_TOTAL.labels(provider=adapter.name, type="completion").inc(
                    response.usage.completion_tokens
                )
                if idx > 0:
                    LLM_FALLBACKS_TOTAL.labels(
                        from_provider=initial_adapter.name, to_provider=adapter.name
                    ).inc()
                attempts.append(
                    AttemptRecord(
                        provider=adapter.name,
                        attempt_number=global_attempt,
                        status="success",
                    )
                )
                total_ms = int((time.monotonic() - start_time) * 1000)
                fallback_occurred = adapter.name != initial_adapter.name

                response.routing_strategy = decision.strategy
                response.routing_reason = decision.reason
                response.selected_provider = initial_adapter.name
                response.fallback_occurred = fallback_occurred
                response.attempt_count = global_attempt
                response.total_latency_ms = total_ms
                response.attempts = attempts

                await _record_execution_log(
                    ExecutionLogEntry(
                        request_id=request_id,
                        original_provider=initial_adapter.name,
                        final_provider=adapter.name,
                        attempted_providers=attempted_providers,
                        attempt_count=global_attempt,
                        fallback_occurred=fallback_occurred,
                        fallback_reason=fallback_reason,
                        final_status="success",
                        total_duration_ms=total_ms,
                        attempts=attempts,
                        created_at=datetime.now(UTC),
                    )
                )
                return response

            except asyncio.CancelledError:
                raise
            except Exception as exc:
                attempt_ms = int((time.monotonic() - attempt_start) * 1000)
                record_provider_outcome(adapter.name, False, attempt_ms)
                classified = classify_error(exc)
                LLM_REQUESTS_TOTAL.labels(
                    provider=adapter.name,
                    model=payload.model or "default",
                    status="failed",
                ).inc()
                LLM_RETRIES_TOTAL.labels(
                    provider=adapter.name, category=classified.category
                ).inc()
                last_error = classified
                delay_sec = 0.0
                will_retry = (
                    classified.retryable
                    and provider_attempt < max_attempts_for_provider
                    and (deadline - time.monotonic()) > 0
                )
                if will_retry:
                    delay_sec = compute_backoff_delay(
                        attempt=provider_attempt,
                        base_delay=settings.retry_base_delay_seconds,
                        max_delay=settings.retry_max_delay_seconds,
                        retry_after=classified.retry_after_seconds,
                    )
                    delay_sec = min(delay_sec, max(0.0, deadline - time.monotonic()))

                attempts.append(
                    AttemptRecord(
                        provider=adapter.name,
                        attempt_number=global_attempt,
                        status="failed",
                        failure_category=classified.category,
                        retry_delay_ms=int(delay_sec * 1000),
                        error_message=classified.message,
                    )
                )

                if not classified.retryable:
                    # Permanent error: do not retry this provider
                    break
                if will_retry and delay_sec > 0:
                    await asyncio.sleep(delay_sec)
            finally:
                ACTIVE_PROVIDER_EXECUTIONS.labels(provider=adapter.name).dec()

        # If permanent error on explicit provider, stop immediately
        if last_error and not last_error.retryable and payload.provider is not None:
            break

    total_ms = int((time.monotonic() - start_time) * 1000)
    final_err = last_error or ClassifiedError(
        category="server_error",
        retryable=False,
        status_code=502,
        message="All eligible providers failed.",
    )

    await _record_execution_log(
        ExecutionLogEntry(
            request_id=request_id,
            original_provider=initial_adapter.name,
            final_provider=None,
            attempted_providers=attempted_providers,
            attempt_count=global_attempt,
            fallback_occurred=len(attempted_providers) > 1,
            fallback_reason=fallback_reason,
            final_status="failed",
            failure_category=final_err.category,
            total_duration_ms=total_ms,
            attempts=attempts,
            created_at=datetime.now(UTC),
        )
    )
    raise NexusError(final_err.message, status_code=final_err.status_code)
