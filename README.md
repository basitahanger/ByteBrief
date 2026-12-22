# ByteBrief

An automated technology news collector. ByteBrief opens Hacker News with Selenium, keeps the articles whose titles match your keywords, saves them to CSV and builds a daily HTML digest.

## Purpose
It replaces the daily routine of visiting the site, scanning headlines and copying links. No API keys, logins or paid services are needed.

## Features
- Visible or headless Chrome, with explicit waits and safe shutdown
- Pagination with a polite delay, page and article limits
- Case-insensitive, whole-word keyword filtering
- Duplicate detection across runs, append-only CSV history
- Self-contained, responsive HTML report
- Rotating log file, command-line options, Windows Task Scheduler scripts

## Technology stack
Python, Selenium (WebDriverWait, Selenium Manager), BeautifulSoup4, Pandas, Jinja2, Pytest, `logging`, CSV, Windows Task Scheduler.

## Project structure
```
ByteBrief/
├── main.py              command-line program
├── src/                 browser, scraper, filters, exporter, report, scheduler,
│                        config and logger modules
├── config/settings.json all settings
├── templates/digest.html
├── scripts/             run, set up and remove the scheduled task
├── tests/               offline Pytest tests
├── samples/             example output (made-up data)
└── data/ reports/ logs/ created content
```

## Requirements
- Windows 10 or 11
- Python 3.10 to 3.13 (tick "Add Python to PATH" during installation)
- Google Chrome
- Internet access. On first use Selenium Manager may download a matching driver.

## Windows setup
Open the `ByteBrief` folder in VS Code, then open a terminal.

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```
If PowerShell blocks activation, use a Command Prompt terminal instead.

## Running
```bat
python main.py                        full collection
python main.py --headless             hide the browser
python main.py --visible              show the browser
python main.py --pages 3              visit up to 3 pages
python main.py --report-only          report from saved history, no browser
python main.py --no-report            collect and save only
python main.py --config config\settings.json
python main.py --help
```

Exit codes: 0 success, 1 unexpected error, 2 bad settings or arguments, 3 browser could not start, 4 scraping failed, 5 CSV or report problem, 130 stopped by user.

## Settings and keywords
Edit `config/settings.json`; no code changes are needed.

```json
"keywords": ["Python", "AI", "LLM", "Automation"]
```
Matching looks at titles only and at whole words. "Machine Learning" also matches "machine-learning". Add short forms such as "AI" yourself, as "Artificial Intelligence" does not match them.

| Setting | Meaning |
|---|---|
| `max_pages`, `max_articles` | Limits (`max_articles` 0 means no limit) |
| `headless` | Default browser mode |
| `page_load_timeout`, `wait_timeout` | Seconds |
| `request_delay_seconds` | Gap between pages. 30 follows the site's robots.txt crawl delay |
| `csv_path`, `reports_dir` | Output locations (relative to the project) |
| `report_enabled` | Create a report after collecting |
| `logging`, `scheduler` | Log file, level, rotation; task name and time |

## Duplicate detection
Each URL is normalized (http and https treated alike; `www.`, trailing slash, `#fragment` and tracking parameters removed). A SHA-256 hash of the result, shortened to 16 characters, is the article ID. An ID already in the CSV is not saved again. Bad URLs are skipped.

## CSV storage
Matching articles are appended to `data/articles.csv` (UTF-8) with the columns `id, title, url, discussion_url, author, points, comments, keywords, collected_at`. Existing rows are never rewritten, so points and comments show the values at first collection. A file with unexpected columns is left untouched and reported. Text starting with `=`, `+`, `-` or `@` gets a leading apostrophe so Excel does not run it as a formula. Close the file in Excel before running ByteBrief.

## HTML reports
Saved as `reports/bytebrief_YYYY-MM-DD.html`; a second report on the same day also gets the time in its name. It lists this run's matches and marks new ones. `--report-only` lists the whole saved history. The page works offline.

## Headless mode
Headless Chrome runs without a window, which suits scheduled runs. Use `--visible` to watch or debug.

## Daily schedule (Windows)
Nothing is scheduled until you run the script yourself.

```bat
scripts\setup_scheduler.bat          daily at 08:00
scripts\setup_scheduler.bat 18:30    daily at 18:30 (also changes an existing task)
scripts\remove_scheduler.bat         remove the task
```
The task runs `run_bytebrief.bat --headless` with `.venv` if present. It runs while you are logged in, and a run missed while the PC is off is not repeated automatically. Run the setup again if you move the folder.

## Tests
```bat
python -m pytest
```
The tests are offline: Selenium is replaced with fakes and files go to temporary folders. They do not check that the live site still uses the same page layout; run `python main.py --visible --pages 1` for that.

## Troubleshooting
| Problem | What to try |
|---|---|
| Chrome could not start | Install or update Chrome, and allow the driver download on first use |
| Could not load the page | Check the connection. If the site is limiting requests, wait and try later; ByteBrief does not bypass blocks |
| No articles recognised | The site layout may have changed; update the selectors at the top of `src/scraper.py` |
| Nothing matched | Add keywords or use `--pages 3` |
| Scheduled run did nothing | Read `logs/bytebrief.log` |

## Example output
```
Collecting articles from Hacker News...
Pages: 2  Collected: 60  Matched: 7  New: 5
CSV: C:\...\ByteBrief\data\articles.csv
Report: C:\...\ByteBrief\reports\bytebrief_2026-12-22.html
```
The numbers are illustrative. See `samples/` for an example CSV and report built from made-up articles.

## Future improvements
- Email the digest
- Update points and comments for saved articles
- Search and sorting inside the report
