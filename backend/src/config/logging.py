from __future__ import annotations

import logging

from pythonjsonlogger.jsonlogger import JsonFormatter
from src.config.settings import get_settings

settings = get_settings()


# Used by _DevFormatter to distinguish *extra* fields (application context)
# from the standard fields that the formatter already displays.
_STDLIB_ATTRS: frozenset[str] = frozenset(
    {
        "args",
        "asctime",
        "created",
        "exc_info",
        "exc_text",
        "filename",
        "funcName",
        "levelname",
        "levelno",
        "lineno",
        "error",
        "module",
        "msecs",
        "msg",
        "name",
        "pathname",
        "message",
        "process",
        "processName",
        "relativeCreated",
        "stack_info",
        "taskName",
        "thread",
        "threadName",
    }
)


def _extra_fields(record: logging.LogRecord) -> dict[str, object]:
    """Extract non-standard fields added via ``logger.info(..., extra=...)``."""
    return {
        k: v for k, v in record.__dict__.items() if not k.startswith("_") and k not in _STDLIB_ATTRS
    }


# Development formatter colourised, human-readable
_LEVEL_COLORS: dict[str, str] = {
    "DEBUG": "\033[36m",  # cyan
    "INFO": "\033[32m",  # green
    "WARNING": "\033[33m",  # yellow
    "ERROR": "\033[31m",  # red
    "CRITICAL": "\033[35m",  # magenta
}
_RESET = "\033[0m"


class _DevFormatter(logging.Formatter):
    """Human-readable, colourised formatter for local development.

    Example Output format::

        2026-06-01 12:00:00 INFO     src.api.rooms  Meeting created  meeting_id=abc-123  [req-id]
    """

    def __init__(self) -> None:
        super().__init__(
            fmt="%(asctime)s %(levelname)-8s %(name)s  %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    def format(self, record: logging.LogRecord) -> str:
        color = _LEVEL_COLORS.get(record.levelname, "")
        line = super().format(record)
        # append structured extra fields after the message
        extras = _extra_fields(record)
        if extras:
            line += "  " + "  ".join(f"{k}={v}" for k, v in extras.items())

        return f"{color}{line}{_RESET}"


def _build_json_formatter() -> JsonFormatter:
    """Return the production JSON formatter."""
    return JsonFormatter(
        # required logging fields
        fmt="%(levelname)s %(name)s %(message)s",
        rename_fields={"levelname": "level", "name": "logger"},
        # Adds a proper UTC ISO-8601 "timestamp" field automatically
        timestamp="timestamp",
    )


def setup_logging() -> None:
    """Configure application-wide logging"""
    # determine log level
    numeric_level = settings.LOG_LEVEL
    formatter: logging.Formatter = _DevFormatter() if settings.IS_DEV else _build_json_formatter()
    # configure handlers
    handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    # configure root handler
    root = logging.getLogger()
    root.setLevel(numeric_level)
    for h in root.handlers:
        h.close()  # close any existing handlers as we override them
    root.handlers = [handler]
    # configure uvicorn handler
    for name in ("uvicorn", "uvicorn.error"):
        uvi = logging.getLogger(name)
        uvi.handlers = [handler]
        uvi.propagate = False
    access_log = logging.getLogger("uvicorn.access")
    access_log.handlers = []
    access_log.propagate = False
    # silence noisy libraries
    logging.getLogger("python_http_client").setLevel(logging.ERROR)
    # logger health check
    logging.getLogger(__name__).debug(
        "Logging initialised",
        extra={"is_dev": settings.IS_DEV, "log_level": settings.LOG_LEVEL},
    )


def get_logger(name: str) -> logging.Logger:
    """Return a `logging.Logger` for *name*."""
    return logging.getLogger(name)
