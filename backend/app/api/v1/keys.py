import hmac
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.core.config import get_settings
from app.schemas.keys import APIKeyCreateRequest, APIKeyCreateResponse, APIKeyInfo
from app.schemas.usage import UsageSummaryResponse
from app.services.api_key_service import create_api_key, list_api_keys, revoke_api_key
from app.services.usage_service import get_usage_summary


async def require_admin(x_admin_key: str | None = Header(default=None)) -> None:
    """Require valid X-Admin-Key on all administrative endpoints."""
    settings = get_settings()
    if not settings.admin_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin authentication is not configured (ADMIN_API_KEY unset).",
        )
    if not x_admin_key or not hmac.compare_digest(x_admin_key, settings.admin_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing admin key.",
        )


router = APIRouter(prefix="/keys", tags=["API Keys"], dependencies=[Depends(require_admin)])


@router.post("", response_model=APIKeyCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_key(payload: APIKeyCreateRequest) -> APIKeyCreateResponse:
    """Create a new gateway API key. The raw key is returned only once."""
    return await create_api_key(payload)


@router.get("", response_model=list[APIKeyInfo])
async def get_keys() -> list[APIKeyInfo]:
    """List all gateway API keys."""
    return await list_api_keys()


@router.delete("/{key_id}", response_model=APIKeyInfo)
async def delete_key(key_id: UUID) -> APIKeyInfo:
    """Revoke an API key by ID."""
    revoked = await revoke_api_key(key_id)
    if revoked is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found.")
    return revoked


@router.get("/{key_id}/usage", response_model=UsageSummaryResponse)
async def get_key_usage(key_id: UUID) -> UsageSummaryResponse:
    """Return usage summary for a specific API key."""
    return get_usage_summary(key_id=str(key_id))
