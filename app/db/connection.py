from collections.abc import Generator

import psycopg
from fastapi import HTTPException
from psycopg.rows import dict_row

from app.config import get_database_url
from app.literals import DomainMessages


def get_connection() -> Generator[psycopg.Connection, None, None]:
    """Yield a request-scoped Postgres connection and close it after the request."""
    try:
        connection = psycopg.connect(get_database_url(), row_factory=dict_row)
    except psycopg.OperationalError as exc:
        raise HTTPException(
            status_code=503,
            detail=DomainMessages.DATABASE_CONNECTION_FAILED,
        ) from exc

    try:
        yield connection
    finally:
        connection.close()
