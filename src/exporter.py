"""Detect duplicates and save articles to the CSV history."""

import hashlib
import logging
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import pandas as pd

log = logging.getLogger("bytebrief.exporter")

COLUMNS = ["id", "title", "url", "discussion_url", "author",
           "points", "comments", "keywords", "collected_at"]
TRACKING_PARAMS = ("fbclid", "gclid")


class ExportError(Exception):
    """Raised when the CSV file cannot be read or written safely."""


def normalize_url(url: str) -> str:
    """Make equivalent web addresses identical. Return "" if the URL is bad."""
    try:
        parts = urlsplit((url or "").strip())
        port = parts.port
    except ValueError:
        return ""
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        return ""
    host = parts.hostname.removeprefix("www.")
    if port and port not in (80, 443):
        host = f"{host}:{port}"
    query = sorted(
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in TRACKING_PARAMS
    )
    # http and https count as the same page; the #fragment is ignored.
    return urlunsplit(("https", host, parts.path.rstrip("/"), urlencode(query), ""))


def make_id(url: str) -> str:
    """Short unique ID built from the normalized URL ("" for a bad URL)."""
    normal = normalize_url(url)
    return hashlib.sha256(normal.encode("utf-8")).hexdigest()[:16] if normal else ""


def _protect(value: object) -> object:
    """Stop spreadsheet programs from running a title as a formula."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@")):
        return "'" + value
    return "" if value is None else value


def _unprotect(value: str) -> str:
    """Undo _protect when reading the file back."""
    if value.startswith(("'=", "'+", "'-", "'@")):
        return value[1:]
    return value


def load_history(path: Path) -> list[dict]:
    """Read all saved articles. A missing or empty file gives an empty list."""
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return []
    try:
        table = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except (OSError, ValueError) as error:
        raise ExportError(f"Cannot read {path}: {error}") from error
    if list(table.columns) != COLUMNS:
        raise ExportError(
            f"{path} does not have the expected columns. It was left unchanged; "
            "move or repair it and run again."
        )
    return [{key: _unprotect(value) for key, value in row.items()}
            for row in table.to_dict("records")]


def save_articles(articles: list[dict], path: Path) -> list[dict]:
    """Append only unseen articles. Return the ones that were added."""
    path = Path(path)
    seen = {row["id"] for row in load_history(path)}
    new: list[dict] = []
    for article in articles:
        article_id = make_id(article.get("url", ""))
        if not article_id:
            log.warning("Skipped an article with a bad URL: %r", article.get("url"))
        elif article_id in seen:
            log.debug("Duplicate skipped: %s", article["url"])
        else:
            seen.add(article_id)
            new.append({**article, "id": article_id})

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        needs_header = not path.exists() or path.stat().st_size == 0
        if new or needs_header:
            # If the file was edited and lost its last newline, add it back.
            if not needs_header and not path.read_bytes().endswith(b"\n"):
                with path.open("a", encoding="utf-8", newline="") as file:
                    file.write("\n")
            rows = [[_protect(item.get(column)) for column in COLUMNS] for item in new]
            pd.DataFrame(rows, columns=COLUMNS, dtype=object).to_csv(
                path, mode="a", header=needs_header, index=False, encoding="utf-8"
            )
    except OSError as error:
        raise ExportError(
            f"Cannot write {path}: {error}. Is it open in Excel?"
        ) from error

    log.info("CSV: %s added, %s skipped", len(new), len(articles) - len(new))
    return new
