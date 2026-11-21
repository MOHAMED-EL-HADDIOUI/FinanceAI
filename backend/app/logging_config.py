"""Structured JSON logging with request_id correlation and secret redaction."""
import contextvars
import json
import logging
import re
import sys
from datetime import UTC, datetime

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")

_REDACT_PATTERNS = [
    re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
    re.compile(r"nvapi-[A-Za-z0-9\-_]{10,}"),
    re.compile(r"sb_secret_[A-Za-z0-9\-_]{10,}"),
]


def _redact(msg: str) -> str:
    for pat in _REDACT_PATTERNS:
        msg = pat.sub("[REDACTED]", msg)
    return msg


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": request_id_var.get("-"),
            "msg": _redact(record.getMessage()),
        }
        for attr in ("method", "path", "status", "duration_ms", "circuit", "cache"):
            val = getattr(record, attr, None)
            if val is not None:
                payload[attr] = val
        return json.dumps(payload, ensure_ascii=False)


def setup_logging():
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for h in list(root.handlers):
        root.removeHandler(h)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLogFormatter())
    root.addHandler(handler)
    # Never log noisy third-party connection debug internals
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)


setup_logging()
