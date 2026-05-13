from fastapi import APIRouter, Depends

from app.db.task_user_service import TaskUserService
from app.dependencies import get_task_user_service
from app.literals import ApiPaths
from app.schemas import StatsResponse


router = APIRouter()


@router.get(ApiPaths.STATS, response_model=StatsResponse)
async def get_stats(
    service: TaskUserService = Depends(get_task_user_service),
) -> StatsResponse:
    """Return aggregate user and task counts for the dashboard."""
    return service.get_stats()
