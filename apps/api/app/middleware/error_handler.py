"""Central exception-handler registration (delegates to core.exceptions)."""

from fastapi import FastAPI

from app.core.exceptions import register_exception_handlers


def setup_error_handling(app: FastAPI) -> None:
    register_exception_handlers(app)
