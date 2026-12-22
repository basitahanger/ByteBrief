from datetime import datetime

from src.report import generate_report

NOW = datetime(2026, 12, 22, 8, 0)


def test_report_content_and_escaping(tmp_path):
    item = {"title": "<script>x</script>", "url": "https://a.com", "author": "ana",
            "discussion_url": "https://news.ycombinator.com/item?id=1",
            "points": 0, "comments": 4, "keywords": "Python", "is_new": True}
    path = generate_report([item], tmp_path, total=5, new_count=1, now=NOW)
    html = path.read_text(encoding="utf-8")
    assert path.name == "bytebrief_2026-12-22.html"
    assert "&lt;script&gt;" in html and "<script>" not in html
    for text in ('href="https://a.com"', "item?id=1", "ana", "Python",
                 "Total articles collected: 5", "New: 1"):
        assert text in html


def test_empty_report_and_no_overwrite(tmp_path):
    first = generate_report([], tmp_path, total=0, new_count=0, now=NOW)
    second = generate_report([], tmp_path, total=0, new_count=0, now=NOW)
    assert first != second
    assert "No articles matched" in first.read_text(encoding="utf-8")
