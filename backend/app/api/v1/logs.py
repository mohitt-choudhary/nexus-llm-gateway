from fastapi import APIRouter, Query

from app.services.execution_service import ExecutionLogEntry, list_execution_logs

router = APIRouter(tags=["Logs"])


@router.get("/logs", response_model=list[ExecutionLogEntry])
async def get_execution_logs(
    limit: int = Query(default=50, ge=1, le=200),
) -> list[ExecutionLogEntry]:
    """Return recent request execution logs including retry and fallback traces."""
    return await list_execution_logs(limit=limit)
