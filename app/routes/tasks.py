from fastapi import APIRouter, Depends, HTTPException, status

from app.db.task_user_service import TaskUserService
from app.dependencies import get_task_user_service
from app.domain_errors import UserNotFoundError
from app.literals import ApiPaths, DomainMessages
from app.schemas import CreateTaskRequest, Task, TasksResponse, UpdateTaskRequest


router = APIRouter()


@router.get(ApiPaths.TASKS, response_model=TasksResponse)
async def get_tasks(
    status: str = "",
    userId: str = "",  # noqa: N803
    service: TaskUserService = Depends(get_task_user_service),
) -> TasksResponse:
    """Return tasks, optionally filtered by status or assigned user."""
    tasks = service.get_tasks(status=status, user_id=userId)
    return TasksResponse(tasks=tasks, count=len(tasks))


@router.post(ApiPaths.TASKS, response_model=Task, status_code=status.HTTP_201_CREATED)
async def create_task(
    request: CreateTaskRequest,
    service: TaskUserService = Depends(get_task_user_service),
) -> Task:
    """Create a task and translate invalid user references to 400 responses."""
    try:
        return service.create_task(request)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.put(ApiPaths.TASK_BY_ID, response_model=Task)
async def update_task(
    task_id: int,
    request: UpdateTaskRequest,
    service: TaskUserService = Depends(get_task_user_service),
) -> Task:
    """Partially update a task or return the appropriate error response."""
    try:
        task = service.update_task(task_id, request)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if task is None:
        raise HTTPException(status_code=404, detail=DomainMessages.TASK_NOT_FOUND)
    return task
