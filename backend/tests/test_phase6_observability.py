import json
import logging
from unittest.mock import patch

from app.core.config import Settings
from app.core.logging import StructuredFormatter, redact_secrets
from app.core.tracing import configure_tracing, shutdown_tracing
from app.services.provider_health_service import (
    _provider_stats,
    record_provider_outcome,
)


def test_structured_log_format_and_secret_redaction():
    raw = "Authorization: Bearer sk-secret12345 and key nx_abcDEF123"
    redacted = redact_secrets(raw)
    assert "sk-secret12345" not in redacted
    assert "nx_abcDEF123" not in redacted
    assert "[REDACTED]" in redacted

    formatter = StructuredFormatter(service_name="NEXUS", environment="production")
    record = logging.LogRecord(
        name="nexus.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Test message with sk-secret12345",
        args=(),
        exc_info=None,
    )
    parsed = json.loads(formatter.format(record))
    assert parsed["service"] == "NEXUS"
    assert parsed["environment"] == "production"
    assert "sk-secret12345" not in parsed["message"]


async def test_metrics_endpoint_and_auth(client):
    res = await client.get("/metrics")
    assert res.status_code == 200
    assert "nexus_llm_requests_total" in res.text

    settings = Settings(metrics_auth_required=True, admin_api_key="admin-secret")
    with patch("app.api.metrics.get_settings", return_value=settings):
        unauth = await client.get("/metrics")
        assert unauth.status_code == 401

        auth = await client.get("/metrics", headers={"X-Admin-Key": "admin-secret"})
        assert auth.status_code == 200


async def test_provider_health_status(client):
    _provider_stats.clear()
    record_provider_outcome("gemini", True, 120)
    record_provider_outcome("gemini", True, 180)

    settings = Settings(gemini_api_key="g-key")
    with patch("app.providers.registry.get_settings", return_value=settings):
        res = await client.get("/api/v1/providers/health")
    assert res.status_code == 200
    data = {item["name"]: item for item in res.json()}
    assert data["gemini"]["state"] == "available"
    assert data["gemini"]["avg_latency_ms"] == 150.0
    assert data["openai"]["state"] == "unconfigured"
    _provider_stats.clear()


def test_tracing_graceful_when_exporter_unavailable():
    settings = Settings(
        otel_enabled=True,
        otel_exporter_otlp_endpoint="http://127.0.0.1:4318/v1/traces",
    )
    with patch("app.core.tracing.get_settings", return_value=settings):
        configure_tracing()
        shutdown_tracing()
