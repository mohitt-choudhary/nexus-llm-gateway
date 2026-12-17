import logging
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.core.config import get_settings
from app.core.logging import trace_id_ctx

logger = logging.getLogger(__name__)

_tracer_provider: TracerProvider | None = None


def configure_tracing() -> None:
    """Initialize OpenTelemetry TracerProvider with optional OTLP exporter."""
    global _tracer_provider
    settings = get_settings()
    if not settings.otel_enabled:
        return
    try:
        resource = Resource.create(
            {
                "service.name": settings.app_name,
                "service.version": settings.app_version,
                "deployment.environment": settings.environment,
            }
        )
        provider = TracerProvider(resource=resource)
        if settings.otel_exporter_otlp_endpoint:
            exporter = OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint)
            provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)
        _tracer_provider = provider
    except Exception as exc:
        logger.warning("Failed to configure OpenTelemetry tracing: %s", exc)


def shutdown_tracing() -> None:
    """Flush and shut down OpenTelemetry TracerProvider."""
    global _tracer_provider
    if _tracer_provider is not None:
        try:
            _tracer_provider.shutdown()
        except Exception as exc:
            logger.warning("Error shutting down tracing: %s", exc)
        finally:
            _tracer_provider = None


def get_current_trace_id() -> str | None:
    """Return the active 32-char hex trace ID if a span is recording."""
    span = trace.get_current_span()
    ctx = span.get_span_context() if span else None
    if ctx and ctx.is_valid:
        return format(ctx.trace_id, "032x")
    return None


@contextmanager
def start_span(name: str, attributes: dict[str, str | int | float | bool] | None = None):
    """Start an OpenTelemetry span safely, updating trace_id_ctx."""
    tracer = trace.get_tracer("nexus")
    with tracer.start_as_current_span(name) as span:
        if attributes:
            for k, v in attributes.items():
                span.set_attribute(k, v)
        tr_id = get_current_trace_id()
        token = trace_id_ctx.set(tr_id) if tr_id else None
        try:
            yield span
        finally:
            if token is not None:
                trace_id_ctx.reset(token)
