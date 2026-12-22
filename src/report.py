"""Build the HTML digest with Jinja2."""

import logging
from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, TemplateError, select_autoescape

from src.config import PROJECT_ROOT
from src.exporter import normalize_url

log = logging.getLogger("bytebrief.report")
TEMPLATE_DIR = PROJECT_ROOT / "templates"


class ReportError(Exception):
    """Raised when the report cannot be created."""


def generate_report(articles: list[dict], reports_dir: Path, total: int,
                    new_count: int, saved_only: bool = False,
                    now: datetime | None = None) -> Path:
    """Write one HTML file and return its path. Older reports are kept."""
    now = now or datetime.now()
    # Only real web links are allowed to become clickable.
    safe = [
        {**item,
         "url": item["url"] if normalize_url(item.get("url", "")) else "",
         "discussion_url": item.get("discussion_url", "")
         if normalize_url(item.get("discussion_url", "")) else ""}
        for item in articles
    ]
    try:
        env = Environment(loader=FileSystemLoader(TEMPLATE_DIR),
                          autoescape=select_autoescape(["html"]))
        html = env.get_template("digest.html").render(
            articles=safe, total=total, new_count=new_count, saved_only=saved_only,
            date=now.strftime("%A, %d %B %Y"), time=now.strftime("%H:%M"),
        )
        reports_dir = Path(reports_dir)
        reports_dir.mkdir(parents=True, exist_ok=True)
        path = reports_dir / f"bytebrief_{now:%Y-%m-%d}.html"
        if path.exists():
            path = reports_dir / f"bytebrief_{now:%Y-%m-%d_%H%M%S}.html"
        path.write_text(html, encoding="utf-8")
    except (OSError, TemplateError) as error:
        raise ReportError(f"Could not create the report: {error}") from error
    log.info("Report written: %s", path)
    return path
