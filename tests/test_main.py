import pytest
from fastapi.testclient import TestClient
from app import main
from app.dependencies import get_task_user_service
from app.domain_errors import UserNotFoundError
from app.literals import DomainMessages, HeaderNames, RateLimitLiterals, TaskStatuses
from app.literals import ServiceDescriptors, ServiceTimingDescriptions
from app.middleware import rate_limiter
from app.middleware.server_timing import timed
from app.schemas import (
    CreateTaskRequest,
    CreateUserRequest,
    StatsResponse,
    Task,
    TasksStats,
    UpdateTaskRequest,
    User,
    UsersStats,
)


class FakeTaskUserService:
    def __init__(self) -> None:
        self.users = [
            User(id=1, name="John Doe", email="john@example.com", role="developer"),
            User(id=2, name="Jane Smith", email="jane@example.com", role="designer"),
            User(id=3, name="Bob Johnson", email="bob@example.com", role="manager"),
        ]
        self.tasks = [
            Task(id=1, title="Implement authentication", status=TaskStatuses.PENDING, userId=1),
            Task(id=2, title="Design user interface", status=TaskStatuses.IN_PROGRESS, userId=2),
            Task(id=3, title="Review code changes", status=TaskStatuses.COMPLETED, userId=3),
        ]

    def get_users(self) -> list[User]:
        with timed(ServiceDescriptors.DB, ServiceTimingDescriptions.LIST_USERS):
            return list(self.users)

    def get_user_by_id(self, user_id: int) -> User | None:
        return next((user for user in self.users if user.id == user_id), None)

    def create_user(self, request: CreateUserRequest) -> User:
        user = User(
            id=max(user.id for user in self.users) + 1,
            name=request.name,
            email=request.email,
            role=request.role,
        )
        self.users.append(user)
        return user

    def get_tasks(self, status: str = "", user_id: str = "") -> list[Task]:
        tasks = self.tasks
        if status:
            tasks = [task for task in tasks if task.status == status]
        if user_id:
            try:
                parsed_user_id = int(user_id)
            except ValueError:
                return []
            tasks = [task for task in tasks if task.userId == parsed_user_id]
        return list(tasks)

    def create_task(self, request: CreateTaskRequest) -> Task:
        self._ensure_user_exists(request.userId)
        task = Task(
            id=max(task.id for task in self.tasks) + 1,
            title=request.title,
            status=request.status,
            userId=request.userId,
        )
        self.tasks.append(task)
        return task

    def update_task(self, task_id: int, request: UpdateTaskRequest) -> Task | None:
        for index, task in enumerate(self.tasks):
            if task.id == task_id:
                updates = request.model_dump(exclude_unset=True)
                if "userId" in updates:
                    self._ensure_user_exists(updates["userId"])
                updated_task = task.model_copy(update=updates)
                self.tasks[index] = updated_task
                return updated_task
        return None

    def get_stats(self) -> StatsResponse:
        return StatsResponse(
            users=UsersStats(total=len(self.users)),
            tasks=TasksStats(
                total=len(self.tasks),
                pending=sum(task.status == TaskStatuses.PENDING for task in self.tasks),
                inProgress=sum(task.status == TaskStatuses.IN_PROGRESS for task in self.tasks),
                completed=sum(task.status == TaskStatuses.COMPLETED for task in self.tasks),
            ),
        )

    def _ensure_user_exists(self, user_id: int) -> None:
        if self.get_user_by_id(user_id) is None:
            raise UserNotFoundError(DomainMessages.USER_NOT_FOUND)


@pytest.fixture(autouse=True)
def reset_service():
    fake_service = FakeTaskUserService()
    rate_limiter.clear_rate_limit_state()
    main.app.dependency_overrides[get_task_user_service] = lambda: fake_service
    yield
    main.app.dependency_overrides.clear()
    rate_limiter.clear_rate_limit_state()


@pytest.fixture
def client():
    return TestClient(main.app)


def test_create_user_success(client):
    response = client.post(
        "/api/users",
        json={"name": "Ada Lovelace", "email": "ada@example.com", "role": "developer"},
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": 4,
        "name": "Ada Lovelace",
        "email": "ada@example.com",
        "role": "developer",
    }

    users_response = client.get("/api/users")
    assert users_response.json()["count"] == 4


def test_server_timing_header_is_present(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert HeaderNames.SERVER_TIMING in response.headers
    assert "total;" in response.headers[HeaderNames.SERVER_TIMING]


def test_server_timing_header_includes_service_span(client):
    response = client.get("/api/users")

    assert response.status_code == 200
    assert HeaderNames.SERVER_TIMING in response.headers
    assert 'db;desc="List users"' in response.headers[HeaderNames.SERVER_TIMING]


def test_rate_limit_blocks_excess_requests(client, monkeypatch):
    monkeypatch.setattr(RateLimitLiterals, "REQUEST_LIMIT", 2)
    rate_limiter.clear_rate_limit_state()

    assert client.get("/health").status_code == 200
    assert client.get("/health").status_code == 200

    response = client.get("/health")

    assert response.status_code == 429
    assert response.json()["detail"] == DomainMessages.RATE_LIMIT_EXCEEDED


def test_create_user_rejects_missing_or_empty_fields(client):
    missing_response = client.post(
        "/api/users",
        json={"name": "Ada Lovelace", "email": "ada@example.com"},
    )
    empty_response = client.post(
        "/api/users",
        json={"name": " ", "email": "ada@example.com", "role": "developer"},
    )

    assert missing_response.status_code == 400
    assert empty_response.status_code == 400


def test_create_user_rejects_invalid_email(client):
    response = client.post(
        "/api/users",
        json={"name": "Ada Lovelace", "email": "not-an-email", "role": "developer"},
    )

    assert response.status_code == 400


def test_create_task_success(client):
    response = client.post(
        "/api/tasks",
        json={"title": "Write tests", "status": "pending", "userId": 1},
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": 4,
        "title": "Write tests",
        "status": "pending",
        "userId": 1,
    }

    tasks_response = client.get("/api/tasks")
    assert tasks_response.json()["count"] == 4


def test_create_task_rejects_invalid_status(client):
    response = client.post(
        "/api/tasks",
        json={"title": "Write tests", "status": "blocked", "userId": 1},
    )

    assert response.status_code == 400


def test_create_task_rejects_unknown_user(client):
    response = client.post(
        "/api/tasks",
        json={"title": "Write tests", "status": "pending", "userId": 999},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == DomainMessages.USER_NOT_FOUND


def test_update_task_supports_partial_updates(client):
    response = client.put("/api/tasks/1", json={"status": "completed"})

    assert response.status_code == 200
    assert response.json() == {
        "id": 1,
        "title": "Implement authentication",
        "status": "completed",
        "userId": 1,
    }


def test_update_task_rejects_invalid_status(client):
    response = client.put("/api/tasks/1", json={"status": "blocked"})

    assert response.status_code == 400


def test_update_task_rejects_unknown_user(client):
    response = client.put("/api/tasks/1", json={"userId": 999})

    assert response.status_code == 400
    assert response.json()["detail"] == DomainMessages.USER_NOT_FOUND


def test_update_task_returns_404_for_missing_task(client):
    response = client.put("/api/tasks/999", json={"status": "completed"})

    assert response.status_code == 404
    assert response.json()["detail"] == DomainMessages.TASK_NOT_FOUND


def test_stats_reflect_created_users_and_tasks(client):
    client.post(
        "/api/users",
        json={"name": "Ada Lovelace", "email": "ada@example.com", "role": "developer"},
    )
    client.post(
        "/api/tasks",
        json={"title": "Write tests", "status": "completed", "userId": 4},
    )

    response = client.get("/api/stats")

    assert response.status_code == 200
    assert response.json() == {
        "users": {"total": 4},
        "tasks": {
            "total": 4,
            "pending": 1,
            "inProgress": 1,
            "completed": 2,
        },
    }
