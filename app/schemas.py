from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

from app.literals import Patterns, TaskStatuses, ValidationMessages


class User(BaseModel):
    id: int
    name: str
    email: str
    role: str


class Task(BaseModel):
    id: int
    title: str
    status: str
    userId: int


class CreateUserRequest(BaseModel):
    name: str = Field(..., min_length=1)
    email: str = Field(..., min_length=1)
    role: str = Field(..., min_length=1)

    @field_validator("name", "email", "role")
    @classmethod
    def validate_non_empty_string(cls, value: str) -> str:
        """Trim and reject empty user string fields."""
        value = value.strip()
        if not value:
            raise ValueError(ValidationMessages.EMPTY_FIELD)
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        """Validate basic email shape for user creation."""
        if not Patterns.EMAIL.match(value):
            raise ValueError(ValidationMessages.INVALID_EMAIL)
        return value


class CreateTaskRequest(BaseModel):
    title: str = Field(..., min_length=1)
    status: str
    userId: int

    @field_validator("title", "status")
    @classmethod
    def validate_non_empty_string(cls, value: str) -> str:
        """Trim and reject empty task string fields."""
        value = value.strip()
        if not value:
            raise ValueError(ValidationMessages.EMPTY_FIELD)
        return value

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        """Ensure new tasks use one of the supported statuses."""
        if value not in TaskStatuses.ALL:
            raise ValueError(ValidationMessages.INVALID_TASK_STATUS)
        return value


class UpdateTaskRequest(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None
    userId: Optional[int] = None

    @field_validator("title", "status")
    @classmethod
    def validate_optional_non_empty_string(cls, value: Optional[str]) -> Optional[str]:
        """Allow omitted fields while rejecting empty provided strings."""
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError(ValidationMessages.EMPTY_FIELD)
        return value

    @field_validator("status")
    @classmethod
    def validate_optional_status(cls, value: Optional[str]) -> Optional[str]:
        """Validate task status when it is included in an update."""
        if value is not None and value not in TaskStatuses.ALL:
            raise ValueError(ValidationMessages.INVALID_TASK_STATUS)
        return value


class UsersResponse(BaseModel):
    users: List[User]
    count: int


class TasksResponse(BaseModel):
    tasks: List[Task]
    count: int


class UsersStats(BaseModel):
    total: int


class TasksStats(BaseModel):
    total: int
    pending: int
    inProgress: int
    completed: int


class StatsResponse(BaseModel):
    users: UsersStats
    tasks: TasksStats


class HealthResponse(BaseModel):
    status: str
    message: str
