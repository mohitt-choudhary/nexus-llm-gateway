import hmac

from fastapi import APIRouter, Header, HTTPException, Response, status
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.core.config import get_settings

router = APIRouter(tags=["Metrics"])


@router.get("/metrics")
async def prometheus_metrics(x_admin_key: str | None = Header(default=None)) -> Response:
    """Expose Prometheus-compatible metrics."""
    settings = get_settings()
    if not settings.metrics_enabled:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Metrics endpoint is disabled.",
        )
    if settings.metrics_auth_required:
        if not settings.admin_api_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Metrics auth required but ADMIN_API_KEY is unset.",
            )
        if not x_admin_key or not hmac.compare_digest(x_admin_key, settings.admin_api_key):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing admin key.",
            )
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
