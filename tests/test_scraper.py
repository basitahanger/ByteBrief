from unittest.mock import MagicMock

import pytest
from selenium.common.exceptions import TimeoutException

from src import scraper

BASE = "https://news.ycombinator.com/"


def story(number, href, extra=True):
    details = (
        f'<span class="score">12 points</span> <a class="hnuser">ana</a> '
        f'<a href="item?id={number}">5&nbsp;comments</a>' if extra else ""
    )
    return (f'<tr class="athing submission" id="{number}"><td>'
            f'<span class="titleline"><a href="{href}">Story {number}</a></span></td></tr>'
            f'<tr><td class="subtext">{details}</td></tr>')


def page(rows, more=""):
    link = f'<a class="morelink" href="{more}">More</a>' if more else ""
    return f"<table>{rows}</table>{link}"


class FakeDriver:
    """Stands in for Chrome: returns prepared HTML for each URL."""

    def __init__(self, pages):
        self.pages, self.visited, self.page_source = pages, [], ""

    def get(self, url):
        self.visited.append(url)
        if url not in self.pages:
            raise TimeoutException("offline")
        self.page_source = self.pages[url]

    def find_element(self, *args):
        return MagicMock()


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(scraper.time, "sleep", lambda seconds: None)


def test_extracts_all_fields():
    articles, _ = scraper.parse_page(page(story(1, "https://a.com/x")), BASE)
    first = articles[0]
    assert (first["title"], first["author"], first["points"], first["comments"]) == (
        "Story 1", "ana", 12, 5)
    assert first["discussion_url"] == BASE + "item?id=1"
    assert first["collected_at"]


def test_missing_fields_and_relative_url():
    articles, more = scraper.parse_page(page(story(2, "item?id=2", extra=False)), BASE)
    assert articles[0]["url"] == BASE + "item?id=2"
    assert articles[0]["author"] == ""
    assert articles[0]["points"] is None and articles[0]["comments"] is None
    assert more is None


def test_pagination_and_duplicates():
    driver = FakeDriver({
        BASE: page(story(1, "https://a.com"), "?p=2"),
        BASE + "?p=2": page(story(2, "https://a.com/") + story(3, "https://b.com"), "?p=3"),
    })
    articles, pages = scraper.scrape(driver, BASE, max_pages=2)
    assert pages == 2 and len(driver.visited) == 2
    assert [a["title"] for a in articles] == ["Story 1", "Story 3"]


def test_article_limit():
    driver = FakeDriver({BASE: page(story(1, "https://a.com") + story(2, "https://b.com"))})
    assert len(scraper.scrape(driver, BASE, 3, max_articles=1)[0]) == 1


def test_later_page_failure_keeps_results():
    driver = FakeDriver({BASE: page(story(1, "https://a.com"), "?p=2")})
    articles, pages = scraper.scrape(driver, BASE, max_pages=3)
    assert len(articles) == 1 and pages == 1


def test_first_page_failure():
    with pytest.raises(scraper.ScraperError):
        scraper.scrape(FakeDriver({}), BASE, max_pages=1)
