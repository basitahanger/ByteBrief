import pytest

from src.config import ConfigError
from src.scheduler import build_create_command, build_delete_command


def test_create_command(tmp_path):
    command = build_create_command(tmp_path / "My Projects", "ByteBrief", "08:00")
    action = command[command.index("/TR") + 1]
    assert action.startswith('"') and action.endswith('run_bytebrief.bat" --headless')
    assert command[command.index("/ST") + 1] == "08:00"
    assert "DAILY" in command


@pytest.mark.parametrize("bad", ["8am", "24:00", "7:5"])
def test_bad_time(tmp_path, bad):
    with pytest.raises(ConfigError):
        build_create_command(tmp_path, "ByteBrief", bad)


def test_delete_command():
    assert build_delete_command("ByteBrief") == ["schtasks", "/Delete", "/TN", "ByteBrief", "/F"]
