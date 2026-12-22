import pytest

from src.exporter import (COLUMNS, ExportError, load_history, make_id,
                          normalize_url, save_articles)


def article(url, title="Python"):
    return {"title": title, "url": url, "points": None, "comments": 3}


def test_url_normalization():
    assert normalize_url("http://WWW.Example.com/a/?utm_source=x&b=2#top") == \
        "https://example.com/a?b=2"
    assert make_id("https://x.com/item?id=1") != make_id("https://x.com/item?id=2")


@pytest.mark.parametrize("bad", ["", None, "not a url", "javascript:alert(1)", "http://[bad"])
def test_bad_urls(bad):
    assert normalize_url(bad) == "" and make_id(bad) == ""


def test_creates_appends_and_preserves(tmp_path):
    path = tmp_path / "new" / "articles.csv"
    assert len(save_articles([article("https://a.com")], path)) == 1
    added = save_articles([article("https://a.com/"), article("https://b.com", "Café")], path)
    assert len(added) == 1
    rows = load_history(path)
    assert [row["url"] for row in rows] == ["https://a.com", "https://b.com"]
    assert list(rows[0]) == COLUMNS
    assert (rows[0]["points"], rows[0]["comments"], rows[1]["title"]) == ("", "3", "Café")


def test_formula_protection_round_trip(tmp_path):
    path = tmp_path / "a.csv"
    save_articles([article("https://a.com", "=1+1")], path)
    assert "'=1+1" in path.read_text(encoding="utf-8")
    assert load_history(path)[0]["title"] == "=1+1"


def test_unknown_file_is_not_overwritten(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("name,age\nx,1\n", encoding="utf-8")
    with pytest.raises(ExportError):
        save_articles([article("https://a.com")], path)
    assert path.read_text(encoding="utf-8") == "name,age\nx,1\n"
