import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError

from app.config import get_port
from app.exceptions import validation_exception_handler
from app.literals import AppMetadata
from app.middleware.rate_limiter import rate_limit_middleware
from app.middleware.request_logging import request_logging_middleware
from app.middleware.server_timing import server_timing_middleware
from app.routes import router


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    application = FastAPI(title=AppMetadata.TITLE)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,
    )
    application.middleware("http")(server_timing_middleware)
    application.middleware("http")(request_logging_middleware)
    application.middleware("http")(rate_limit_middleware)
    application.include_router(router)

    return application


app = create_app()


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=get_port(), reload=False)
