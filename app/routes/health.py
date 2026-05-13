from fastapi import APIRouter

from app.literals import ApiPaths, HealthLiterals
from app.schemas import HealthResponse


router = APIRouter()


@router.get(ApiPaths.HEALTH, response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(
        status=HealthLiterals.STATUS_OK,
        message=HealthLiterals.MESSAGE,
    )
