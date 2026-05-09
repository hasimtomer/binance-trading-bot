# app/logger.py
# Centralized logging configuration for the Trading Bot
# Supports both file and console logging with timestamps and color formatting

import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler

# ANSI color codes for terminal output
class Colors:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    BLUE    = "\033[94m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"
    MAGENTA = "\033[95m"


class ColoredFormatter(logging.Formatter):
    """
    Custom log formatter that adds ANSI colors to console output
    based on the log level severity.
    """

    # Map each log level to a specific color
    LEVEL_COLORS = {
        logging.DEBUG:    Colors.CYAN,
        logging.INFO:     Colors.GREEN,
        logging.WARNING:  Colors.YELLOW,
        logging.ERROR:    Colors.RED,
        logging.CRITICAL: Colors.RED + Colors.BOLD,
    }

    def format(self, record: logging.LogRecord) -> str:
        color = self.LEVEL_COLORS.get(record.levelno, Colors.WHITE)
        record.levelname = f"{color}{record.levelname:<8}{Colors.RESET}"
        record.msg = f"{color}{record.msg}{Colors.RESET}"
        return super().format(record)


def setup_logger(name: str = "TradingBot", log_dir: str = "logs") -> logging.Logger:
    """
    Create and configure a logger with both file and console handlers.

    Args:
        name    : Name of the logger (appears in log output)
        log_dir : Directory where log files are stored

    Returns:
        Configured logging.Logger instance
    """

    # Ensure the logs directory exists
    os.makedirs(log_dir, exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # Avoid adding duplicate handlers when logger is retrieved again
    if logger.handlers:
        return logger

    # --- Timestamp-based log filename ---
    today = datetime.now().strftime("%Y-%m-%d")
    log_file = os.path.join(log_dir, f"trading_bot_{today}.log")

    # --- File Handler (plain text, rotating, max 5 MB × 3 backups) ---
    file_format = logging.Formatter(
        fmt="[%(asctime)s] [%(levelname)-8s] [%(module)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler = RotatingFileHandler(
        filename=log_file,
        maxBytes=5 * 1024 * 1024,   # 5 MB per file
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_format)

    # --- Console Handler (colored output) ---
    console_format = ColoredFormatter(
        fmt="[%(asctime)s] %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_format)

    # Attach both handlers to the logger
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    logger.info(f"Logger initialized → {log_file}")
    return logger


# Module-level default logger (imported by other modules)
logger = setup_logger()
