import re


class AppMetadata:
    TITLE = "Python Backend Test Project"


class ApiPaths:
    HEALTH = "/health"
    USERS = "/api/users"
    USER_BY_ID = "/api/users/{user_id}"
    TASKS = "/api/tasks"
    TASK_BY_ID = "/api/tasks/{task_id}"
    STATS = "/api/stats"


class HealthLiterals:
    STATUS_OK = "OK"
    MESSAGE = "Server is running."


class TaskStatuses:
    PENDING = "pending"
    IN_PROGRESS = "in-progress"
    COMPLETED = "completed"

    ALL = {PENDING, IN_PROGRESS, COMPLETED}


class ValidationMessages:
    EMPTY_FIELD = "field cannot be empty"
    INVALID_EMAIL = "invalid email format"
    INVALID_TASK_STATUS = "status must be one of: pending, in-progress, completed"


class DomainMessages:
    USER_NOT_FOUND = "User not found"
    TASK_NOT_FOUND = "Task not found"
    DATABASE_CONNECTION_FAILED = "Database connection failed"
    RATE_LIMIT_EXCEEDED = "Rate limit exceeded"


class RateLimitLiterals:
    REQUEST_LIMIT = 100
    WINDOW_SECONDS = 60


class HeaderNames:
    SERVER_TIMING = "Server-Timing"


class ServerTimingLiterals:
    TOTAL = "total"
    TOTAL_DESCRIPTION = "Total"


class ServiceDescriptors:
    PREPROCESS = "preprocess"
    COMPUTE = "compute"
    DB = "db"
    CACHE = "cache"
    EXTERNAL_API = "external_api"


class ServiceTimingDescriptions:
    LIST_USERS = "List users"
    GET_USER_BY_ID = "Get user by id"
    CREATE_USER = "Create user"
    LIST_TASKS = "List tasks"
    CREATE_TASK = "Create task"
    UPDATE_TASK = "Update task"
    GET_STATS = "Get stats"


class Patterns:
    EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
