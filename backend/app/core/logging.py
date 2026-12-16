"""Structured JSON logging with PII / sensitive resume payload redaction."""

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

REDACTED_KEYS = {
    "password",
    "hashed_password",
    "token",
    "secret",
    "secret_key",
    "api_key",
    "ai_api_key",
    "authorization",
    "cookie",
    "resume_data",
    "personalinfo",
    "email",
    "phone",
    "razorpay_signature",
    "razorpay_key_secret",
}


def sanitize_log_extra(data: dict[str, Any]) -> dict[str, Any]:
    """Strip sensitive PII and credentials before writing structured logs."""
    cleaned: dict[str, Any] = {}
    for key, value in data.items():
        if key.lower() in REDACTED_KEYS:
            cleaned[key] = "[REDACTED]"
        elif isinstance(value, dict):
            cleaned[key] = sanitize_log_extra(value)
        else:
            cleaned[key] = value
    return cleaned


class JsonFormatter(logging.Formatter):
    """Render log records as single-line JSON for Render/cloud log collectors."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        extra = getattr(record, "extra_data", None)
        if isinstance(extra, dict):
            payload["context"] = sanitize_log_extra(extra)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def setup_logging(level: str = "INFO") -> None:
    """Configure root and uvicorn loggers to emit structured JSON."""
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root.handlers = [handler]

    for logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uv_logger = logging.getLogger(logger_name)
        uv_logger.handlers = [handler]
        uv_logger.propagate = False


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
