from fastapi import APIRouter, HTTPException, status

from app.schemas.routing import RoutingConfigSchema, RoutingDecisionSchema
from app.services.routing_service import (
    get_routing_config,
    get_routing_decision,
    update_routing_config,
)

router = APIRouter(prefix="/routing", tags=["Routing"])


@router.get("/config", response_model=RoutingConfigSchema)
async def read_routing_config() -> RoutingConfigSchema:
    """Return the active gateway routing configuration."""
    return await get_routing_config()


@router.put("/config", response_model=RoutingConfigSchema)
async def write_routing_config(payload: RoutingConfigSchema) -> RoutingConfigSchema:
    """Update and persist the gateway routing configuration."""
    return await update_routing_config(payload)


@router.get("/decision/{request_id}", response_model=RoutingDecisionSchema)
async def read_routing_decision(request_id: str) -> RoutingDecisionSchema:
    """Retrieve the recorded routing decision for a given request_id."""
    decision = await get_routing_decision(request_id)
    if decision is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Routing decision for request_id '{request_id}' not found.",
        )
    return decision
