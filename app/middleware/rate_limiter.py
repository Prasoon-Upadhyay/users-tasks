import threading
import time

from fastapi import Request
from fastapi.responses import JSONResponse

from app.literals import DomainMessages, RateLimitLiterals


requests_map: dict[str, list[float]] = {}
_lock = threading.Lock()


async def rate_limit_middleware(request: Request, call_next):
    """Apply a small in-memory per-IP fixed-window request limit."""
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()

    with _lock:
        recent_requests = [
            timestamp
            for timestamp in requests_map.get(client_ip, [])
            if now - timestamp < RateLimitLiterals.WINDOW_SECONDS
        ]

        if len(recent_requests) >= RateLimitLiterals.REQUEST_LIMIT:
            return JSONResponse(
                status_code=429,
                content={"detail": DomainMessages.RATE_LIMIT_EXCEEDED},
            )

        recent_requests.append(now)
        requests_map[client_ip] = recent_requests

    return await call_next(request)


def clear_rate_limit_state() -> None:
    """Clear limiter state between tests or manual local checks."""
    with _lock:
        requests_map.clear()
