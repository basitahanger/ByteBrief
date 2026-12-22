"""One place to set up logging for the whole application."""

import logging
from logging.handlers import RotatingFileHandler


def setup_logging(settings: dict) -> logging.Logger:
    """Log to a rotating file, and show errors in the terminal too."""
    log_file = settings["file"]
    log_file.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("bytebrief")
    logger.setLevel(settings["level"])
    for handler in list(logger.handlers):  # avoid duplicate lines
        logger.removeHandler(handler)
        handler.close()

    to_file = RotatingFileHandler(
        log_file, maxBytes=settings["max_bytes"],
        backupCount=settings["backup_count"], encoding="utf-8",
    )
    to_file.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    to_screen = logging.StreamHandler()
    to_screen.setLevel(logging.ERROR)
    to_screen.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))

    logger.addHandler(to_file)
    logger.addHandler(to_screen)
    return logger
