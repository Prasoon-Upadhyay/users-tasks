import pytest

from app.db.task_user_service import TaskUserService
from app.schemas import CreateUserRequest


class FakeCursor:
    def __init__(self, row=None, execute_error=None):
        self.row = row
        self.execute_error = execute_error

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def execute(self, query, params=None):
        if self.execute_error:
            raise self.execute_error

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor
        self.commits = 0
        self.rollbacks = 0

    def cursor(self):
        return self._cursor

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


def test_create_user_commits_on_success():
    connection = FakeConnection(
        FakeCursor(
            row={
                "id": 4,
                "name": "Ada Lovelace",
                "email": "ada@example.com",
                "role": "developer",
            }
        )
    )
    service = TaskUserService(connection)

    user = service.create_user(
        CreateUserRequest(
            name="Ada Lovelace",
            email="ada@example.com",
            role="developer",
        )
    )

    assert user.id == 4
    assert connection.commits == 1
    assert connection.rollbacks == 0


def test_create_user_rolls_back_on_failure():
    connection = FakeConnection(FakeCursor(execute_error=RuntimeError("write failed")))
    service = TaskUserService(connection)

    with pytest.raises(RuntimeError):
        service.create_user(
            CreateUserRequest(
                name="Ada Lovelace",
                email="ada@example.com",
                role="developer",
            )
        )

    assert connection.commits == 0
    assert connection.rollbacks == 1
