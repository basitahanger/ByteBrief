"""Create or remove the daily Windows task using schtasks.exe."""

import argparse
import subprocess
import sys
from pathlib import Path

from src.config import PROJECT_ROOT, ConfigError, load_config, validate_time


def build_create_command(project_dir: Path, task_name: str, run_time: str) -> list[str]:
    """Return the schtasks command that registers the daily headless run."""
    validate_time(run_time)
    script = Path(project_dir).resolve() / "scripts" / "run_bytebrief.bat"
    action = f'"{script}" --headless'
    if len(action) > 261:  # limit set by schtasks
        raise ConfigError("Project path is too long. Move ByteBrief to a shorter folder.")
    return ["schtasks", "/Create", "/TN", task_name, "/TR", action,
            "/SC", "DAILY", "/ST", run_time, "/F"]


def build_delete_command(task_name: str) -> list[str]:
    """Return the schtasks command that removes the task."""
    return ["schtasks", "/Delete", "/TN", task_name, "/F"]


def main(argv: list[str] | None = None) -> int:
    """Run as: python -m src.scheduler create [HH:MM]  (or: remove)."""
    parser = argparse.ArgumentParser(description="Manage the daily ByteBrief task")
    parser.add_argument("action", choices=["create", "remove"])
    parser.add_argument("time", nargs="?", help="24-hour HH:MM, default from settings")
    args = parser.parse_args(argv)

    if sys.platform != "win32":
        print("Task Scheduler setup only works on Windows.")
        return 1
    try:
        settings = load_config()["scheduler"]
        if args.action == "create":
            command = build_create_command(
                PROJECT_ROOT, settings["task_name"], args.time or settings["time"])
        else:
            command = build_delete_command(settings["task_name"])
        return subprocess.run(command, check=False).returncode
    except (ConfigError, OSError) as error:
        print(f"Error: {error}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
