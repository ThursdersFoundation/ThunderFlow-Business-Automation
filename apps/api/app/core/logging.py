"""Structured logging with request-id correlation.

Every log line carries the current ``X-Request-ID`` (set by
``middleware.request_id``) so a single request can be traced across
API, workers and integrations.
"""

import contextvars
import logging
import sys

_request_id: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")


class RequestIdFilter(logging.Filter):
    """Injects the current request id into every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = _request_id.get()
        return True


def get_request_id() -> str:
    return _request_id.get()


def set_request_id(value: str) -> contextvars.Token[str]:
    return _request_id.set(value)


def reset_request_id(token: contextvars.Token[str]) -> None:
    _request_id.reset(token)


LOG_FORMAT = "%(asctime)s | %(levelname)-8s | [%(request_id)s] | %(name)s | %(message)s"


def configure_logging(level: str | None = None) -> None:
    """Idempotently configure root logging with the request-id formatter."""
    root = logging.getLogger()
    if getattr(root, "_thunderflow_configured", False):
        return

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    handler.addFilter(RequestIdFilter())
    root.handlers = [handler]
    root.setLevel((level or "INFO").upper())
    root._thunderflow_configured = True  # type: ignore[attr-defined]

    # Quiet third-party noise.
    for name in ("uvicorn.access", "uvicorn.error", "sqlalchemy.engine"):
        logging.getLogger(name).setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
