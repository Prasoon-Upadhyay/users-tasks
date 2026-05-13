from fastapi import APIRouter, Depends, HTTPException, status

from app.db.task_user_service import TaskUserService
from app.dependencies import get_task_user_service
from app.literals import ApiPaths, DomainMessages
from app.schemas import CreateUserRequest, User, UsersResponse


router = APIRouter()


@router.get(ApiPaths.USERS, response_model=UsersResponse)
async def get_users(
    service: TaskUserService = Depends(get_task_user_service),
) -> UsersResponse:
    users = service.get_users()
    return UsersResponse(users=users, count=len(users))


@router.post(ApiPaths.USERS, response_model=User, status_code=status.HTTP_201_CREATED)
async def create_user(
    request: CreateUserRequest,
    service: TaskUserService = Depends(get_task_user_service),
) -> User:
    return service.create_user(request)


@router.get(ApiPaths.USER_BY_ID, response_model=User)
async def get_user_by_id(
    user_id: int,
    service: TaskUserService = Depends(get_task_user_service),
) -> User:
    user = service.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=DomainMessages.USER_NOT_FOUND)
    return user
