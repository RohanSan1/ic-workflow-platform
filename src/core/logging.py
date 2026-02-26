from __future__ import annotations

import sys

from loguru import logger


def configure_logging(debug: bool, log_level: str = "INFO") -> None:
    logger.remove()
    level = "DEBUG" if debug else (log_level.upper() if log_level else "INFO")
    logger.add(sys.stdout, level=level, enqueue=True, backtrace=debug, diagnose=debug)
