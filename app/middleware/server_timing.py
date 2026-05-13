import contextlib
from contextlib import contextmanager
import threading
import time

from fastapi import Request

from app.literals import (
    HeaderNames,
    ServerTimingLiterals,
    ServiceDescriptors,
)


_thread_local = threading.local()


class TimedService:
    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description
        self._start = None
        self._end = None

    def start(self):
        """Start timing this service span and register it for the response."""
        self._start = time.time_ns()
        add_service(self)

    def end(self):
        """Stop timing this service span."""
        self._end = time.time_ns()

    @property
    def duration(self):
        """Return elapsed time in milliseconds."""
        if self._start is not None:
            with contextlib.suppress(ZeroDivisionError):
                return int(((self._end or time.time_ns()) - self._start) / 1_000_000)
        return 0

    def __str__(self):
        return f'{self.name};desc="{self.description}";dur={self.duration}'


def add_service(service: "TimedService"):
    """Add a timing span to the current request-local collection."""
    services = get_services()
    services.append(service)


def get_services() -> list["TimedService"]:
    """Return timing spans collected for the current request thread."""
    return _thread_local.__dict__.setdefault("services", [])


def discard_all_services():
    """Clear timing spans after the response header is generated."""
    _thread_local.__dict__["services"] = []


@contextmanager
def timed(name: str, description: str = ""):
    """
    Context manager for measuring execution time of a block
    and exposing it through Server-Timing headers.
    """
    service = TimedService(name, description)
    service.start()
    try:
        yield service
    finally:
        service.end()


def timed_wrapper(name: str, description: str = ""):
    """
    Decorator version of the timed context manager.
    """

    def wrapper(function):
        def func(*args, **kwargs):
            """Run the wrapped function inside a timing span."""
            service = TimedService(name, description)
            service.start()

            result = function(*args, **kwargs)

            service.end()
            return result

        return func

    return wrapper


class ServerTiming:
    """Attach collected timing spans to the outgoing Server-Timing header."""

    def process_response(self, request, response):
        """Aggregate collected spans and write the Server-Timing header."""
        services_dict = {}
        total_time = 0

        # Aggregated timing buckets (project-specific)
        service_timing_mapper = {
            ServiceDescriptors.PREPROCESS: 0,
            ServiceDescriptors.COMPUTE: 0,
            ServiceDescriptors.DB: 0,
            ServiceDescriptors.CACHE: 0,
            ServiceDescriptors.EXTERNAL_API: 0,
        }

        for service in get_services():
            duration = service.duration

            if duration != 0:
                if service.name in service_timing_mapper:
                    service_timing_mapper[service.name] += duration

            key = f'{service.name};desc="{service.description}'
            total_time += duration

            if key not in services_dict:
                services_dict[key] = duration
            else:
                services_dict[key] += duration

        services = [service + f'";dur={dur}' for service, dur in services_dict.items()]

        if services:
            response.headers[HeaderNames.SERVER_TIMING] = ",".join(services)

        discard_all_services()

        return response


async def server_timing_middleware(request: Request, call_next):
    """Measure total request time and publish collected spans on the response."""
    discard_all_services()
    with timed(
        ServerTimingLiterals.TOTAL,
        ServerTimingLiterals.TOTAL_DESCRIPTION,
    ):
        response = await call_next(request)
    return ServerTiming().process_response(request, response)
