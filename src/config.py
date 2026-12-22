"""Load and check the settings in config/settings.json."""

import json
import re
from pathlib import Path

# The folder that contains main.py. Relative paths in the settings start here.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "settings.json"


class ConfigError(Exception):
    """Raised when the settings file is missing or has a bad value."""


def _require(condition: bool, message: str) -> None:
    """Raise ConfigError with a helpful message if a check fails."""
    if not condition:
        raise ConfigError(message)


def _is_int(value: object, minimum: int) -> bool:
    """True for a whole number >= minimum (True/False do not count)."""
    return type(value) is int and value >= minimum


def validate_time(value: object) -> str:
    """Check a 24-hour HH:MM time such as 08:00."""
    _require(
        isinstance(value, str)
        and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value) is not None,
        f"Time must be in 24-hour HH:MM format, got {value!r}",
    )
    return value


def load_config(path: Path = DEFAULT_CONFIG, base_dir: Path = PROJECT_ROOT) -> dict:
    """Read the JSON file, validate it and turn file paths into Path objects."""
    try:
        config = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError as error:
        raise ConfigError(f"Cannot read settings file {path}: {error}") from error
    except ValueError as error:
        raise ConfigError(f"Settings file {path} is not valid JSON: {error}") from error

    _require(isinstance(config, dict), "Settings must be a JSON object")
    required = [
        "website_url", "keywords", "max_pages", "max_articles", "headless",
        "page_load_timeout", "wait_timeout", "request_delay_seconds",
        "csv_path", "reports_dir", "report_enabled", "logging", "scheduler",
    ]
    missing = [key for key in required if key not in config]
    _require(not missing, f"Missing settings: {', '.join(missing)}")

    url = config["website_url"]
    _require(isinstance(url, str) and url.startswith(("http://", "https://")),
             "website_url must start with http:// or https://")
    words = config["keywords"]
    _require(isinstance(words, list)
             and all(isinstance(w, str) and w.strip() for w in words) and bool(words),
             "keywords must be a non-empty list of words")
    for key, minimum in [("max_pages", 1), ("max_articles", 0),
                         ("page_load_timeout", 1), ("wait_timeout", 1),
                         ("request_delay_seconds", 1)]:
        _require(_is_int(config[key], minimum),
                 f"{key} must be a whole number of at least {minimum}")
    for key in ("headless", "report_enabled"):
        _require(isinstance(config[key], bool), f"{key} must be true or false")
    for key in ("csv_path", "reports_dir"):
        _require(isinstance(config[key], str) and config[key].strip() != "",
                 f"{key} must be a path")

    log = config["logging"]
    _require(isinstance(log, dict), "logging must be an object")
    _require(isinstance(log.get("file"), str) and log["file"] != "",
             "logging.file must be a path")
    _require(log.get("level") in ("DEBUG", "INFO", "WARNING", "ERROR"),
             "logging.level must be DEBUG, INFO, WARNING or ERROR")
    _require(_is_int(log.get("max_bytes"), 1) and _is_int(log.get("backup_count"), 1),
             "logging.max_bytes and logging.backup_count must be at least 1")

    schedule = config["scheduler"]
    _require(isinstance(schedule, dict), "scheduler must be an object")
    _require(isinstance(schedule.get("task_name"), str) and schedule["task_name"] != "",
             "scheduler.task_name must be text")
    validate_time(schedule.get("time"))

    # Joining with base_dir leaves absolute paths unchanged.
    config["csv_path"] = Path(base_dir) / config["csv_path"]
    config["reports_dir"] = Path(base_dir) / config["reports_dir"]
    log["file"] = Path(base_dir) / log["file"]
    return config
