from fastapi import APIRouter

from app.core.config import get_settings
from app.schemas.info import GatewayInfoResponse

router = APIRouter(tags=["Info"])


@router.get("/info", response_model=GatewayInfoResponse)
async def gateway_info() -> GatewayInfoResponse:
    """Return gateway name, version, and environment."""
    settings = get_settings()
    return GatewayInfoResponse(
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )
