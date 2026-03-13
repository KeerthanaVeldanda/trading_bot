from __future__ import annotations

import json
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

LOGGER_NAME = "trading_bot"


def configure_logging(
    log_dir: str = "logs",
    log_file: str = "trading_bot.log",
    level: int = logging.INFO,
) -> logging.Logger:
    """Configure and return an application logger."""
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)
    logger.propagate = False

    if logger.handlers:
        return logger

    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    file_handler = RotatingFileHandler(
        log_path / log_file,
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def log_event(logger: logging.Logger, level: int, event: str, **fields: Any) -> None:
    """Write a structured log line as JSON payload."""
    payload = {"event": event, **fields}
    logger.log(level, json.dumps(payload, default=str))
