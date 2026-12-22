"""Whole-program tests with a fake browser, plus settings checks."""

import json
from contextlib import nullcontext

import pytest

import main
from src.config import DEFAULT_CONFIG, ConfigError, load_config


def temp_config(tmp_path, **changes):
    settings = json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
    settings.update(csv_path=str(tmp_path / "a.csv"), reports_dir=str(tmp_path / "r"), **changes)
    settings["logging"]["file"] = str(tmp_path / "test.log")
    path = tmp_path / "settings.json"
    path.write_text(json.dumps(settings), encoding="utf-8")
    return path


def test_invalid_setting(tmp_path):
    with pytest.raises(ConfigError, match="max_pages"):
        load_config(temp_config(tmp_path, max_pages=0))


def test_full_run_then_report_only(tmp_path, monkeypatch):
    found = [{"title": "Python news", "url": "https://a.com"}]
    monkeypatch.setattr(main, "open_browser", lambda *args: nullcontext())
    monkeypatch.setattr(main, "scrape", lambda *args: (found, 1))
    config = str(temp_config(tmp_path))

    assert main.main(["--config", config, "--no-report"]) == 0
    assert not (tmp_path / "r").exists()
    assert main.main(["--config", config, "--report-only"]) == 0
    assert len(list((tmp_path / "r").glob("*.html"))) == 1
