from unittest.mock import MagicMock

import pytest
from selenium.common.exceptions import WebDriverException

from src import browser


def test_headless_option():
    assert "--headless=new" in browser.build_options(True).arguments
    assert "--headless=new" not in browser.build_options(False).arguments


def test_start_failure(monkeypatch):
    monkeypatch.setattr(browser.webdriver, "Chrome",
                        MagicMock(side_effect=WebDriverException("no chrome")))
    with pytest.raises(browser.BrowserError):
        with browser.open_browser(True, 10):
            pass


def test_browser_closed_even_after_error(monkeypatch):
    driver = MagicMock()
    monkeypatch.setattr(browser.webdriver, "Chrome", MagicMock(return_value=driver))
    with pytest.raises(RuntimeError):
        with browser.open_browser(True, 10):
            raise RuntimeError("boom")
    driver.set_page_load_timeout.assert_called_once_with(10)
    driver.quit.assert_called_once()
