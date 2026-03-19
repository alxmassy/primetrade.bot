"""
Logging configuration for the trading bot.

Provides a rotating file handler (DEBUG level) and a console handler (WARNING level).
The file handler captures everything including raw request/response bodies.
The console handler only shows warnings and errors to keep CLI output clean.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")
LOG_FORMAT = "[%(asctime)s] [%(levelname)s] [%(name)s] - %(message)s"

# Max 5 MB per log file, keep 3 backups
MAX_BYTES = 5 * 1024 * 1024
BACKUP_COUNT = 3


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger with file and console handlers.

    Args:
        name: Module name (typically __name__).

    Returns:
        A logging.Logger instance with rotating file handler (DEBUG)
        and console handler (WARNING).
    """
    logger = logging.getLogger(name)

    # Avoid adding duplicate handlers on repeated calls
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(LOG_FORMAT)

    # --- Rotating file handler (captures everything) ---
    os.makedirs(LOG_DIR, exist_ok=True)
    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=MAX_BYTES, backupCount=BACKUP_COUNT, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # --- Console handler (warnings and errors only) ---
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger
