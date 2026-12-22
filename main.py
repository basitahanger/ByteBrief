"""ByteBrief command-line program."""

import argparse
import sys
from pathlib import Path

from src.browser import BrowserError, open_browser
from src.config import DEFAULT_CONFIG, ConfigError, load_config
from src.exporter import ExportError, load_history, save_articles
from src.filters import filter_articles
from src.logger import setup_logging
from src.report import ReportError, generate_report
from src.scraper import ScraperError, scrape

# Exit codes (argparse also uses 2 for bad arguments)
OK, UNEXPECTED, BAD_CONFIG, BROWSER_FAILED, SCRAPE_FAILED, FILE_FAILED = range(6)


def positive_int(text: str) -> int:
    """argparse helper: accept whole numbers from 1 upwards."""
    if not text.isdigit() or int(text) < 1:
        raise argparse.ArgumentTypeError("must be a whole number of 1 or more")
    return int(text)


def build_parser() -> argparse.ArgumentParser:
    """Define the command-line options."""
    parser = argparse.ArgumentParser(
        description="Collect Hacker News articles that match your keywords.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--headless", action="store_true", help="hide the browser")
    mode.add_argument("--visible", action="store_true", help="show the browser")
    report = parser.add_mutually_exclusive_group()
    report.add_argument("--report-only", action="store_true",
                        help="make a report from the saved CSV, no browser")
    report.add_argument("--no-report", action="store_true",
                        help="collect and save without making a report")
    parser.add_argument("--pages", type=positive_int, help="maximum pages to visit")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG,
                        help="path to a settings JSON file")
    return parser


def run(args: argparse.Namespace, config: dict, logger) -> None:
    """Do the work chosen on the command line."""
    if args.report_only:
        history = load_history(config["csv_path"])
        path = generate_report(history[::-1], config["reports_dir"],
                               total=len(history), new_count=0, saved_only=True)
        print(f"Report created from {len(history)} saved articles: {path}")
        return

    headless = config["headless"]
    if args.headless:
        headless = True
    elif args.visible:
        headless = False

    print("Collecting articles from Hacker News...")
    with open_browser(headless, config["page_load_timeout"]) as driver:
        articles, pages = scrape(
            driver, config["website_url"], args.pages or config["max_pages"],
            config["max_articles"], config["wait_timeout"],
            config["request_delay_seconds"])

    matched = filter_articles(articles, config["keywords"])
    logger.info("Pages: %s, collected: %s, matched: %s", pages, len(articles), len(matched))
    new = save_articles(matched, config["csv_path"])
    print(f"Pages: {pages}  Collected: {len(articles)}  "
          f"Matched: {len(matched)}  New: {len(new)}")
    print(f"CSV: {config['csv_path']}")

    if config["report_enabled"] and not args.no_report:
        new_urls = {item["url"] for item in new}
        for item in matched:
            item["is_new"] = item["url"] in new_urls
        path = generate_report(matched, config["reports_dir"],
                               total=len(articles), new_count=len(new))
        print(f"Report: {path}")


def main(argv: list[str] | None = None) -> int:
    """Entry point. Returns an exit code."""
    args = build_parser().parse_args(argv)
    try:
        config = load_config(args.config)
        logger = setup_logging(config["logging"])
    except (ConfigError, OSError) as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return BAD_CONFIG

    logger.info("ByteBrief started")
    try:
        run(args, config, logger)
    except BrowserError as error:
        logger.error("%s", error)
        return BROWSER_FAILED
    except ScraperError as error:
        logger.error("%s", error)
        return SCRAPE_FAILED
    except (ExportError, ReportError) as error:
        logger.error("%s", error)
        return FILE_FAILED
    except KeyboardInterrupt:
        logger.warning("Stopped by user")
        return 130
    except Exception:  # last resort: record the full details, never hide them
        logger.exception("Unexpected error")
        return UNEXPECTED
    logger.info("ByteBrief finished")
    return OK


if __name__ == "__main__":
    sys.exit(main())
