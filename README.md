# Python Backend Test Project

This is the **Python developer test project** backend. It provides the FastAPI data source used by the Node.js API gateway and React frontend.

## Stack

- Python 3.13 (works with 3.9+)
- FastAPI
- Uvicorn
- Pytest
- Postgres
- psycopg

## Project Structure

```text
python-backend/
├── app/
│   ├── __init__.py
│   ├── config.py        # Runtime configuration
│   ├── db/
│   │   ├── connection.py
│   │   └── task_user_service.py
│   ├── dependencies.py  # FastAPI dependency providers
│   ├── domain_errors.py # Domain exceptions
│   ├── exceptions.py    # HTTP exception handlers
│   ├── literals.py      # Project-level string literals and descriptors
│   ├── main.py          # FastAPI app assembly and server entrypoint
│   ├── middleware/
│   │   ├── rate_limiter.py
│   │   ├── request_logging.py
│   │   └── server_timing.py
│   ├── routes/
│   │   ├── health.py
│   │   ├── stats.py
│   │   ├── tasks.py
│   │   └── users.py
│   └── schemas.py       # Pydantic request/response models
├── sql/
│   ├── schema.sql       # Supabase/Postgres table setup
│   └── seed.sql         # Assessment sample data
├── tests/
│   └── test_main.py     # Endpoint tests with service injection
├── requirements.txt
└── README.md
```

## API Overview

The Python backend exposes these endpoints:

- `GET /health` - Health check
- `GET /api/users` - Get all users
- `GET /api/users/{id}` - Get a single user by ID
- `POST /api/users` - Create a user
- `GET /api/tasks` - Get tasks, supports optional `status` and `userId` filters
- `POST /api/tasks` - Create a task
- `PUT /api/tasks/{id}` - Partially update a task
- `GET /api/stats` - Aggregate statistics for users and tasks

Data is persisted in Postgres using direct `psycopg` queries. The route layer does not contain SQL; all database access lives in `app/db/task_user_service.py`.

## Running the Python Backend

Create or use a hosted Postgres database, then set `DATABASE_URL` before starting the app. Do not commit real hosted database credentials to the repository; keep them in environment variables or a local `.env` file.

```bash
cd python-backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
DATABASE_URL=postgresql://user:password@host:5432/postgres?sslmode=require python -m app.main
```

The backend starts at `http://localhost:8080`. You can override the port with `PORT`:

```bash
PORT=8081 DATABASE_URL=postgresql://user:password@host:5432/postgres?sslmode=require python -m app.main
```

## Database Setup

The app does not create tables or seed data. For Supabase, run the SQL setup manually:

1. Open your Supabase project.
2. Go to SQL Editor.
3. Run `sql/schema.sql`.
4. Run `sql/seed.sql`.
5. Put the hosted connection string in `python-backend/.env`.

Use `.env.example` as the template for local configuration. Replace the placeholder `DATABASE_URL` with your hosted Postgres connection string outside version control. Supabase URLs usually need `sslmode=require`.

## Endpoints

### `GET /health`

```json
{"status": "ok", "message": "Python backend is running"}
```

### `GET /api/users`

```json
{
  "users": [{ "id": 1, "name": "John Doe", "email": "john@example.com", "role": "developer" }],
  "count": 3
}
```

### `GET /api/users/{id}`

Returns `404` if the user is not found.

### `POST /api/users`

```json
{"name": "Ada Lovelace", "email": "ada@example.com", "role": "developer"}
```

Returns `201` with the created user. Returns `400` for missing, empty, or invalid fields.

### `GET /api/tasks`

Supports optional filters:

- `GET /api/tasks?status=pending`
- `GET /api/tasks?userId=1`
- `GET /api/tasks?status=pending&userId=1`

### `POST /api/tasks`

```json
{"title": "Write tests", "status": "pending", "userId": 1}
```

Returns `201` with the created task. Returns `400` if `status` is invalid or `userId` does not exist.

### `PUT /api/tasks/{id}`

Request supports partial updates:

```json
{"status": "completed"}
```

Returns `200` with the updated task. Returns `400` for invalid fields and `404` if the task is not found.

### `GET /api/stats`

```json
{
  "users": { "total": 3 },
  "tasks": {
    "total": 3,
    "pending": 1,
    "inProgress": 1,
    "completed": 1
  }
}
```

## Logging

All HTTP requests are logged with method, path, response status, and duration in milliseconds. Unexpected request failures are logged with exception context.

## Rate Limiting

The API includes a simple in-memory rate limiter by client IP: 100 requests per 60 seconds. When the limit is exceeded, the API returns `429` with `{"detail": "Rate limit exceeded"}`.

## Code Organization

- `main.py` builds the FastAPI application, registers middleware, registers exception handlers, and mounts routes.
- `routes/` translates HTTP requests/responses and status codes by resource.
- `schemas.py` owns Pydantic validation and API shapes.
- `literals.py` owns project-level statuses, messages, route paths, headers, and timing descriptors.
- `db/task_user_service.py` owns raw SQL reads/writes and maps database rows to API schemas.
- `db/connection.py` owns only psycopg connection handling.
- `sql/schema.sql` and `sql/seed.sql` own hosted database setup.
- `dependencies.py` provides request-scoped database connections/services and keeps tests easy to isolate.
- `middleware/` owns request logging, fixed-window rate limiting, and Server-Timing headers.
- `exceptions.py` converts FastAPI validation errors into assessment-friendly `400` responses.

## Testing

Install dependencies, then run:

```bash
pytest
```

The endpoint tests inject a fake task/user service, so they verify HTTP behavior without requiring a live Postgres instance. Run the app manually with `DATABASE_URL` set to verify the real Postgres path.

Useful manual checks:

```bash
curl http://localhost:8080/health
curl http://localhost:8080/api/users
curl -X POST http://localhost:8080/api/users -H "Content-Type: application/json" -d "{\"name\":\"Ada Lovelace\",\"email\":\"ada@example.com\",\"role\":\"developer\"}"
curl -X POST http://localhost:8080/api/tasks -H "Content-Type: application/json" -d "{\"title\":\"Write tests\",\"status\":\"pending\",\"userId\":1}"
curl -X PUT http://localhost:8080/api/tasks/1 -H "Content-Type: application/json" -d "{\"status\":\"completed\"}"
```

## For Python Candidates

As a Python developer, you will primarily work in the `python-backend/` folder. Focus on clean, idiomatic FastAPI code, good validation, useful errors, tests, and clear documentation.
