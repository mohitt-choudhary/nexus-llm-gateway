from pydantic import BaseModel


class GatewayInfoResponse(BaseModel):
    """Response schema for gateway metadata."""

    name: str
    version: str
    environment: str
