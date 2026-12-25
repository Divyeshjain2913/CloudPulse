"""Logging utilities for the ETL pipeline and monitoring layer."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from config.settings import get_settings

_CONFIGURED_LOGGERS: set[str] = set()


def get_logger(name: str, log_file: str = "pipeline.log") -> logging.Logger:
    """Return a configured logger that writes to both console and a rotating-style file.

    Args:
        name: Usually ``__name__`` of the calling module.
        log_file: Filename placed inside ``logs/``.
    """
    logger = logging.getLogger(name)
    if name in _CONFIGURED_LOGGERS:
        return logger

    settings = get_settings()
    level = getattr(logging, settings.log_level, logging.INFO)
    logger.setLevel(level)
    logger.propagate = False

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    log_path: Path = settings.logs_dir / log_file
    log_path.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    _CONFIGURED_LOGGERS.add(name)
    return logger
