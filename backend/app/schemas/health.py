from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response schema for liveness check."""

    status: str


class ReadinessResponse(BaseModel):
    """Response schema for readiness check."""

    status: str
    database: str
    redis: str = "not_configured"
