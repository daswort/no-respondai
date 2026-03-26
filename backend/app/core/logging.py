"""Structured logging — JSON output for Cloud Run observability.

Configures Python logging to emit JSON lines compatible with
Google Cloud Logging (severity, message, labels).
Call `setup_logging()` once at app startup.
"""

import logging
import sys
from datetime import UTC, datetime


class StructuredFormatter(logging.Formatter):
    """Formats log records as single-line JSON for Cloud Logging.

    Google Cloud Logging auto-parses JSON with 'severity' and 'message' fields.
    In local dev (when DEBUG=true), falls back to a human-readable format.
    """

    def __init__(self, *, json_mode: bool = True) -> None:
        super().__init__()
        self._json_mode = json_mode

    def format(self, record: logging.LogRecord) -> str:
        if not self._json_mode:
            # Human-friendly format for local development
            return (
                f"{record.levelname:<8} "
                f"[{record.name}] "
                f"{record.getMessage()}"
            )

        import json

        log_entry = {
            "severity": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
            "timestamp": datetime.now(UTC).isoformat(),
        }

        # Add exception info if present
        if record.exc_info and record.exc_info[0]:
            log_entry["exception"] = self.formatException(record.exc_info)

        # Add extra fields if set via `logger.info("msg", extra={...})`
        for key in ("business_id", "contact_wa_id", "conversation_id",
                     "tool_name", "duration_ms", "request_id"):
            if hasattr(record, key):
                log_entry[key] = getattr(record, key)

        return json.dumps(log_entry, ensure_ascii=False, default=str)


def setup_logging(*, debug: bool = False) -> None:
    """Configure root logger with structured output.

    Args:
        debug: If True, use human-readable format and DEBUG level.
               If False, use JSON format and INFO level (production).
    """
    root = logging.getLogger()

    # Remove existing handlers to avoid duplicates on reload
    root.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(StructuredFormatter(json_mode=not debug))

    root.addHandler(handler)
    root.setLevel(logging.DEBUG if debug else logging.INFO)

    # Silence noisy third-party loggers
    logging.getLogger("google").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("grpc").setLevel(logging.WARNING)

    root.info("Logging configured: level=%s, format=%s",
              "DEBUG" if debug else "INFO",
              "text" if debug else "json")
