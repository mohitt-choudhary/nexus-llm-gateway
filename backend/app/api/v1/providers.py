from fastapi import APIRouter

from app.providers.registry import list_provider_statuses
from app.schemas.chat import ProviderStatusInfo
from app.services.provider_health_service import ProviderHealthInfo, get_providers_health

router = APIRouter(tags=["Providers"])


@router.get("/providers", response_model=list[ProviderStatusInfo])
async def get_providers() -> list[ProviderStatusInfo]:
    """Return configuration status for all supported LLM providers."""
    return list_provider_statuses()


@router.get("/providers/health", response_model=list[ProviderHealthInfo])
async def get_provider_health_metrics() -> list[ProviderHealthInfo]:
    """Return rolling reliability and health status for all providers."""
    return get_providers_health()
