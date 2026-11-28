"""Structured logging: one JSON object per line on standard output.

Container platforms and log pipelines ingest JSON lines without custom parsing. Records must not
carry personal data: request bodies and client addresses are never logged. The uvicorn access log
is therefore suppressed here (it records client IP addresses) until a privacy-reviewed request
logger exists.
"""

import json
import logging
import logging.config
from datetime import UTC, datetime
from typing import override

lazy from railspot_api.settings import LogLevel

# Attributes present on every LogRecord; any other attribute was passed through ``extra=``.
_STANDARD_RECORD_ATTRIBUTES = frozenset(vars(logging.makeLogRecord({}))) | {"message", "asctime"}
# Uvicorn duplicates each message with ANSI colour codes under this attribute.
_IGNORED_EXTRA_ATTRIBUTES = frozenset({"color_message"})
_UVICORN_SERVER_LOGGERS = ("uvicorn", "uvicorn.error")
_UVICORN_ACCESS_LOGGER = "uvicorn.access"


class JsonFormatter(logging.Formatter):
    """Format log records as single-line JSON objects with UTC timestamps."""

    @override
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(
                timespec="milliseconds",
            ),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        payload.update(
            (key, value)
            for key, value in vars(record).items()
            if key not in _STANDARD_RECORD_ATTRIBUTES and key not in _IGNORED_EXTRA_ATTRIBUTES
        )
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        if record.stack_info:
            payload["stack"] = self.formatStack(record.stack_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(level: LogLevel) -> None:
    """Send the root logger and the uvicorn loggers to a single JSON handler on stdout.

    Args:
        level: Minimum level of the records that are emitted.
    """
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {"json": {"()": JsonFormatter}},
            "handlers": {
                "stdout": {
                    "class": "logging.StreamHandler",
                    "formatter": "json",
                    "stream": "ext://sys.stdout",
                },
            },
            "loggers": {
                # Uvicorn installs its own plain-text handlers: remove them so that its server
                # records propagate to the root JSON handler.
                **{name: {"handlers": [], "propagate": True} for name in _UVICORN_SERVER_LOGGERS},
                # Access records contain client IP addresses (personal data): never emit them,
                # whatever the server flags say.
                _UVICORN_ACCESS_LOGGER: {"handlers": [], "propagate": False},
            },
            "root": {"level": level, "handlers": ["stdout"]},
        },
    )
