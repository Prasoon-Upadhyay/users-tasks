from fastapi import Depends
import psycopg

from app.db.connection import get_connection
from app.db.task_user_service import TaskUserService


def get_task_user_service(
    connection: psycopg.Connection = Depends(get_connection),
) -> TaskUserService:
    """Provide the DB-backed task/user service for route handlers."""
    return TaskUserService(connection)
