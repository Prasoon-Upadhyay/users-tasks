import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


DEFAULT_PORT = 8080
DEFAULT_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/python_test"


def get_port() -> int:
    """Return the configured HTTP port, falling back to the default port."""
    port_str = os.getenv("PORT", str(DEFAULT_PORT))
    try:
        return int(port_str)
    except ValueError:
        return DEFAULT_PORT


def get_database_url() -> str:
    """Return the Postgres connection URL used by psycopg."""
    return os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
