import random
from dataclasses import dataclass
from typing import Literal

from fastapi import status

from app.core.exceptions import (
    ProviderAPIError,
    ProviderNotConfiguredError,
    ProviderTimeoutError,
)

FailureCategory = Literal[
    "timeout",
    "rate_limit",
    "server_error",
    "auth_error",
    "invalid_request",
    "network_error",
]


@dataclass(frozen=True)
class ClassifiedError:
    """Normalized classification of a provider failure."""

    category: FailureCategory
    retryable: bool
    status_code: int
    message: str
    retry_after_seconds: float | None = None


def _extract_retry_after(exc: Exception) -> float | None:
    """Extract Retry-After seconds from an underlying SDK exception if present."""
    cause = getattr(exc, "__cause__", None) or exc
    response = getattr(cause, "response", None)
    headers = getattr(response, "headers", None) if response is not None else None
    if headers and isinstance(headers, dict):
        raw = headers.get("retry-after") or headers.get("Retry-After")
        if raw is not None:
            try:
                val = float(raw)
                if val > 0:
                    return val
            except (TypeError, ValueError):
                pass
    return None


def classify_error(exc: Exception) -> ClassifiedError:
    """Classify a provider exception into a retryable or permanent failure category."""
    if isinstance(exc, (ProviderTimeoutError, TimeoutError)):
        return ClassifiedError(
            category="timeout",
            retryable=True,
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            message=str(exc),
        )

    if isinstance(exc, ProviderNotConfiguredError):
        return ClassifiedError(
            category="auth_error",
            retryable=False,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            message=str(exc),
        )

    msg = str(exc)
    lower = msg.lower()
    retry_after = _extract_retry_after(exc)

    if "429" in lower or "rate limit" in lower or "too many requests" in lower:
        return ClassifiedError(
            category="rate_limit",
            retryable=True,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            message=msg,
            retry_after_seconds=retry_after,
        )

    if any(tok in lower for tok in ("401", "403", "unauthorized", "forbidden", "invalid api key")):
        return ClassifiedError(
            category="auth_error",
            retryable=False,
            status_code=status.HTTP_401_UNAUTHORIZED,
            message=msg,
        )

    if any(tok in lower for tok in ("400", "422", "bad request", "invalid request")):
        return ClassifiedError(
            category="invalid_request",
            retryable=False,
            status_code=status.HTTP_400_BAD_REQUEST,
            message=msg,
        )

    if any(tok in lower for tok in ("connection", "network", "dns", "reset", "unreachable")):
        return ClassifiedError(
            category="network_error",
            retryable=True,
            status_code=status.HTTP_502_BAD_GATEWAY,
            message=msg,
        )

    if isinstance(exc, ProviderAPIError):
        return ClassifiedError(
            category="server_error",
            retryable=True,
            status_code=status.HTTP_502_BAD_GATEWAY,
            message=msg,
        )

    return ClassifiedError(
        category="server_error",
        retryable=True,
        status_code=status.HTTP_502_BAD_GATEWAY,
        message=msg,
    )


def compute_backoff_delay(
    attempt: int,
    base_delay: float,
    max_delay: float,
    retry_after: float | None = None,
) -> float:
    """Compute exponential backoff with jitter, respecting Retry-After when present."""
    if retry_after is not None and retry_after > 0:
        return min(retry_after, max_delay)
    exp = min(base_delay * (2 ** max(0, attempt - 1)), max_delay)
    return random.uniform(0.5, 1.0) * exp
