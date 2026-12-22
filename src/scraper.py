"""Collect article listings from Hacker News.

Selenium loads each page and BeautifulSoup reads the HTML, which lets the
parsing be tested without a browser.
"""

import logging
import re
import time
from datetime import datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from src.exporter import make_id

log = logging.getLogger("bytebrief.scraper")

# All page selectors are kept here, so a site change is fixed in one place.
STORY_ROW = "tr.athing"            # one row per article
TITLE_LINK = "span.titleline > a"  # title and article URL
SCORE = "span.score"               # "123 points"
AUTHOR = "a.hnuser"
SUBTEXT_LINKS = "td.subtext a"     # includes the "45 comments" link
MORE_LINK = "a.morelink"           # next page


class ScraperError(Exception):
    """Raised when no articles could be loaded."""


def _first_number(text: str) -> int | None:
    """Return the first whole number in some text, or None."""
    found = re.search(r"\d+", text)
    return int(found.group()) if found else None


def _parse_story(row: Tag, page_url: str, collected_at: str) -> dict | None:
    """Turn one table row (and the details row below it) into a dictionary."""
    link = row.select_one(TITLE_LINK)
    if link is None or not link.get_text(strip=True) or not link.get("href"):
        return None

    details = row.find_next_sibling("tr")
    score = author = None
    comments = None
    if details is not None:
        score = details.select_one(SCORE)
        author = details.select_one(AUTHOR)
        for item in details.select(SUBTEXT_LINKS):
            text = item.get_text(" ", strip=True).replace("\xa0", " ")
            if text == "discuss":
                comments = 0
            elif re.fullmatch(r"\d+ comments?", text):
                comments = _first_number(text)

    story_id = row.get("id")
    return {
        "title": link.get_text(strip=True),
        "url": urljoin(page_url, link["href"]),
        "discussion_url": urljoin(page_url, f"item?id={story_id}") if story_id else "",
        "author": author.get_text(strip=True) if author else "",
        "points": _first_number(score.get_text()) if score else None,
        "comments": comments,
        "collected_at": collected_at,
    }


def parse_page(html: str, page_url: str) -> tuple[list[dict], str | None]:
    """Return (articles, next page URL or None) for one page of HTML."""
    soup = BeautifulSoup(html, "html.parser")
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    stories = [_parse_story(row, page_url, now) for row in soup.select(STORY_ROW)]
    more = soup.select_one(MORE_LINK)
    next_url = urljoin(page_url, more["href"]) if more and more.get("href") else None
    return [story for story in stories if story], next_url


def scrape(driver, start_url: str, max_pages: int, max_articles: int = 0,
           wait_timeout: int = 15, delay: int = 30) -> tuple[list[dict], int]:
    """Visit up to max_pages pages. Return (unique articles, pages visited)."""
    articles: list[dict] = []
    seen: set[str] = set()
    url: str | None = start_url
    pages = 0

    while url and pages < max_pages:
        if pages:
            log.info("Waiting %s seconds before the next page", delay)
            time.sleep(delay)  # polite gap between requests, not a load wait
        try:
            driver.get(url)
            WebDriverWait(driver, wait_timeout).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, STORY_ROW))
            )
            found, next_url = parse_page(driver.page_source, url)
        except (TimeoutException, WebDriverException) as error:
            reason = f"Could not load {url} ({type(error).__name__})"
            if not articles:
                raise ScraperError(
                    reason + ". Check your connection, or open the site in a "
                    "browser to see if it is limiting requests."
                ) from error
            log.warning("%s. Keeping the %s articles collected.", reason, len(articles))
            break

        pages += 1
        for story in found:
            key = make_id(story["url"])
            if key and key not in seen:
                seen.add(key)
                articles.append(story)
        log.info("Page %s: %s listings, %s unique so far", pages, len(found), len(articles))

        if max_articles and len(articles) >= max_articles:
            articles = articles[:max_articles]
            break
        url = next_url

    if not articles:
        raise ScraperError("The page loaded but no articles were recognised.")
    return articles, pages
