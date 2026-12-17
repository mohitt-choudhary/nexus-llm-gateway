from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class APIKeyCreateRequest(BaseModel):
    """Request to create a new gateway API key."""

    name: str = Field(min_length=1, max_length=128)
    description: str | None = Field(default=None, max_length=500)
    rate_limit_rpm: int = Field(default=60, ge=1, le=100000)
    daily_quota: int = Field(default=1000, ge=1, le=10000000)
    expires_at: datetime | None = None


class APIKeyInfo(BaseModel):
    """Public metadata for an API key (never includes raw key or hash)."""

    id: UUID
    name: str
    description: str | None = None
    key_prefix: str
    is_active: bool
    rate_limit_rpm: int
    daily_quota: int
    expires_at: datetime | None = None
    revoked_at: datetime | None = None
    last_used_at: datetime | None = None
    created_at: datetime


class APIKeyCreateResponse(APIKeyInfo):
    """Returned once upon key creation with the raw_key."""

    raw_key: str
