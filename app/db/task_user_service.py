from typing import Optional

import psycopg

from app.domain_errors import UserNotFoundError
from app.literals import (
    DomainMessages,
    ServiceDescriptors,
    ServiceTimingDescriptions,
    TaskStatuses,
)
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


class TaskUserService:
    """Database-backed operations for users, tasks, and aggregate stats."""

    def __init__(self, connection: psycopg.Connection) -> None:
        self.connection = connection

    def get_users(self) -> list[User]:
        """Return all users ordered by ID for stable API responses."""
        with timed(ServiceDescriptors.DB, ServiceTimingDescriptions.LIST_USERS):
            with self.connection.cursor() as cursor:
                cursor.execute(
                    "SELECT id, name, email, role FROM users ORDER BY id"
                )
                return [self._user_to_schema(row) for row in cursor.fetchall()]

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Return one user by ID, or None when the row does not exist."""
        with timed(ServiceDescriptors.DB, ServiceTimingDescriptions.GET_USER_BY_ID):
            with self.connection.cursor() as cursor:
                cursor.execute(
                    "SELECT id, name, email, role FROM users WHERE id = %s",
                    (user_id,),
                )
                row = cursor.fetchone()
                if row is None:
                    return None
                return self._user_to_schema(row)

    def create_user(self, request: CreateUserRequest) -> User:
        """Insert a new user and return the created row."""
        try:
            with timed(ServiceDescriptors.DB, ServiceTimingDescriptions.CREATE_USER):
                with self.connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO users (name, email, role)
                        VALUES (%s, %s, %s)
                        RETURNING id, name, email, role
                        """,
                        (request.name, request.email, request.role),
                    )
                    row = cursor.fetchone()
                self.connection.commit()
                return self._user_to_schema(row)
        except Exception:
            self.connection.rollback()
            raise

    def get_tasks(self, status: str = "", user_id: str = "") -> list[Task]:
        """Return tasks filtered by status and/or user ID when provided."""
        with timed(ServiceDescriptors.DB, ServiceTimingDescriptions.LIST_TASKS):
            where_clauses = []
            params: list[object] = []

            if status:
                where_clauses.append("status = %s")
                params.append(status)

            if user_id:
                try:
                    parsed_user_id = int(user_id)
                except ValueError:
                    return []
                where_clauses.append("user_id = %s")
                params.append(parsed_user_id)

            query = "SELECT id, title, status, user_id FROM tasks"
            if where_clauses:
                query += " WHERE " + " AND ".join(where_clauses)
            query += " ORDER BY id"

            with self.connection.cursor() as cursor:
                cursor.execute(query, params)
                return [self._task_to_schema(row) for row in cursor.fetchall()]

    def create_task(self, request: CreateTaskRequest) -> Task:
        """Create a task only when its assigned user exists."""
        try:
            with timed(ServiceDescriptors.DB, ServiceTimingDescriptions.CREATE_TASK):
                self._ensure_user_exists(request.userId)
                with self.connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO tasks (title, status, user_id)
                        VALUES (%s, %s, %s)
                        RETURNING id, title, status, user_id
                        """,
                        (request.title, request.status, request.userId),
                    )
                    row = cursor.fetchone()
                self.connection.commit()
                return self._task_to_schema(row)
        except Exception:
            self.connection.rollback()
            raise

    def update_task(self, task_id: int, request: UpdateTaskRequest) -> Optional[Task]:
        """Partially update a task and preserve fields omitted by the client."""
        try:
            with timed(ServiceDescriptors.DB, ServiceTimingDescriptions.UPDATE_TASK):
                with self.connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT id, title, status, user_id FROM tasks WHERE id = %s",
                        (task_id,),
                    )
                    current_task = cursor.fetchone()
                    if current_task is None:
                        return None

                updates = request.model_dump(exclude_unset=True)
                if "userId" in updates:
                    self._ensure_user_exists(updates["userId"])

                title = updates.get("title", current_task["title"])
                task_status = updates.get("status", current_task["status"])
                user_id = updates.get("userId", current_task["user_id"])

                with self.connection.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE tasks
                        SET title = %s, status = %s, user_id = %s
                        WHERE id = %s
                        RETURNING id, title, status, user_id
                        """,
                        (title, task_status, user_id, task_id),
                    )
                    row = cursor.fetchone()
                self.connection.commit()
                return self._task_to_schema(row)
        except Exception:
            self.connection.rollback()
            raise

    def get_stats(self) -> StatsResponse:
        """Build dashboard counts directly from the current database state."""
        with timed(ServiceDescriptors.DB, ServiceTimingDescriptions.GET_STATS):
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) AS count FROM users")
                user_total = cursor.fetchone()["count"]
                cursor.execute("SELECT COUNT(*) AS count FROM tasks")
                task_total = cursor.fetchone()["count"]
                cursor.execute(
                    """
                    SELECT status, COUNT(*) AS count
                    FROM tasks
                    GROUP BY status
                    """
                )
                status_counts = {
                    row["status"]: row["count"]
                    for row in cursor.fetchall()
                }

            return StatsResponse(
                users=UsersStats(total=user_total),
                tasks=TasksStats(
                    total=task_total,
                    pending=status_counts.get(TaskStatuses.PENDING, 0),
                    inProgress=status_counts.get(TaskStatuses.IN_PROGRESS, 0),
                    completed=status_counts.get(TaskStatuses.COMPLETED, 0),
                ),
            )

    def _ensure_user_exists(self, user_id: int) -> None:
        """Raise a domain error when a task references a missing user."""
        with self.connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM users WHERE id = %s", (user_id,))
            if cursor.fetchone() is None:
                raise UserNotFoundError(DomainMessages.USER_NOT_FOUND)

    @staticmethod
    def _user_to_schema(row: dict) -> User:
        """Convert a database user row into the API schema."""
        return User(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            role=row["role"],
        )

    @staticmethod
    def _task_to_schema(row: dict) -> Task:
        """Convert a database task row into the API schema."""
        return Task(
            id=row["id"],
            title=row["title"],
            status=row["status"],
            userId=row["user_id"],
        )
