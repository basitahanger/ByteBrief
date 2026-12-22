"""Start and safely close Google Chrome with Selenium."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager

from selenium import webdriver
from selenium.common.exceptions import WebDriverException

log = logging.getLogger("bytebrief.browser")


class BrowserError(Exception):
    """Raised when Chrome cannot be started."""


def build_options(headless: bool) -> webdriver.ChromeOptions:
    """Return the Chrome options used by ByteBrief."""
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1280,900")
    options.add_argument("--disable-extensions")
    options.add_argument("--no-first-run")
    return options


@contextmanager
def open_browser(headless: bool, page_load_timeout: int) -> Iterator[webdriver.Chrome]:
    """Use as: with open_browser(...) as driver. Chrome is always closed."""
    log.info("Starting Chrome (headless=%s)", headless)
    try:
        # Selenium Manager finds or downloads the matching driver by itself.
        driver = webdriver.Chrome(options=build_options(headless))
    except WebDriverException as error:
        raise BrowserError(f"Could not start Google Chrome: {error.msg}") from error

    try:
        driver.set_page_load_timeout(page_load_timeout)
        yield driver
    finally:
        try:
            driver.quit()
            log.info("Chrome closed")
        except WebDriverException as error:
            log.warning("Chrome did not close cleanly: %s", error.msg)
