"""Logging estruturado em JSON com redacao de segredos/caminhos pessoais."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .paths import redact_text

_RESERVED = {
    "name", "msg", "args", "levelname", "levelno", "pathname", "filename", "module",
    "exc_info", "exc_text", "stack_info", "lineno", "funcName", "created", "msecs",
    "relativeCreated", "thread", "threadName", "processName", "process", "message",
    "asctime", "taskName",
}


class JsonFormatter(logging.Formatter):
    def __init__(self, workspace: Path | None = None) -> None:
        super().__init__()
        self.workspace = workspace

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_text(record.getMessage(), self.workspace),
        }
        for key, value in record.__dict__.items():
            if key in _RESERVED or key.startswith("_"):
                continue
            if isinstance(value, (str, int, float, bool)) or value is None:
                payload[key] = redact_text(str(value), self.workspace) if isinstance(value, str) else value
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str = "INFO", workspace: Path | None = None) -> logging.Logger:
    logger = logging.getLogger("autopilotlab")
    logger.setLevel(getattr(logging, str(level).upper(), logging.INFO))
    logger.propagate = False
    for handler in list(logger.handlers):
        if getattr(handler, "_autopilotlab_handler", False):
            logger.removeHandler(handler)
    handler = logging.StreamHandler(sys.stderr)
    handler._autopilotlab_handler = True  # type: ignore[attr-defined]
    handler.setFormatter(JsonFormatter(workspace=workspace))
    logger.addHandler(handler)
    return logger


def get_logger(name: str = "autopilotlab") -> logging.Logger:
    return logging.getLogger(name)
