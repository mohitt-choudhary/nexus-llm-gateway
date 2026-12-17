import contextvars
import json
import logging
import re
import sys
from datetime import UTC, datetime
from typing import Any

request_id_ctx: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "request_id", default=None
)
trace_id_ctx: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "trace_id", default=None
)

_SECRET_PATTERNS = [
    re.compile(r"(nx_[A-Za-z0-9_\-]+)"),
    re.compile(r"(sk-[A-Za-z0-9_\-]+)"),
    re.compile(r"(gsk_[A-Za-z0-9_\-]+)"),
    re.compile(r"(AIza[A-Za-z0-9_\-]+)"),
    re.compile(r"(Bearer\s+[A-Za-z0-9_\-\.]+)", re.IGNORECASE),
]


def redact_secrets(text: str) -> str:
    """Redact API keys and bearer tokens from log strings."""
    redacted = text
    for pattern in _SECRET_PATTERNS:
        redacted = pattern.sub("[REDACTED]", redacted)
    return redacted


class StructuredFormatter(logging.Formatter):
    """Formats log records as single-line JSON with request/trace context."""

    def __init__(self, service_name: str = "NEXUS", environment: str = "development"):
        super().__init__()
        self.service_name = service_name
        self.environment = environment

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "service": self.service_name,
            "environment": self.environment,
            "logger": record.name,
            "message": redact_secrets(record.getMessage()),
        }
        req_id = getattr(record, "request_id", None) or request_id_ctx.get()
        if req_id:
            payload["request_id"] = req_id
        tr_id = getattr(record, "trace_id", None) or trace_id_ctx.get()
        if tr_id:
            payload["trace_id"] = tr_id
        for field in ("provider", "model", "latency_ms", "status"):
            val = getattr(record, field, None)
            if val is not None:
                payload[field] = val
        if record.exc_info:
            payload["exception"] = redact_secrets(self.formatException(record.exc_info))
        return json.dumps(payload, default=str)


def configure_logging(
    log_level: str = "INFO",
    service_name: str = "NEXUS",
    environment: str = "development",
) -> None:
    """Configure root application logger with structured JSON output."""
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level.upper())

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(StructuredFormatter(service_name=service_name, environment=environment))

    root_logger.handlers.clear()
    root_logger.addHandler(handler)
