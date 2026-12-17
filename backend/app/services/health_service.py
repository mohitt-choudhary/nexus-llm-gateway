from app.core.database import check_db_connection
from app.core.redis import check_redis_connection
from app.schemas.health import HealthResponse, ReadinessResponse


async def get_health_status() -> HealthResponse:
    """Return basic application liveness status."""
    return HealthResponse(status="ok")


async def get_readiness_status() -> tuple[ReadinessResponse, bool]:
    """Check readiness including database and Redis connectivity when configured."""
    is_healthy, db_detail = await check_db_connection()
    _, redis_detail = await check_redis_connection()

    if db_detail == "not_configured":
        return ReadinessResponse(
            status="ready",
            database="not_configured",
            redis=redis_detail,
        ), True
    if is_healthy:
        return ReadinessResponse(
            status="ready",
            database="connected",
            redis=redis_detail,
        ), True
    return ReadinessResponse(
        status="not_ready",
        database=db_detail,
        redis=redis_detail,
    ), False
