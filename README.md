# Book Scraper — Practice Project

A small, complete web scraper for [books.toscrape.com](https://books.toscrape.com),
the standard public practice site. It scrapes one category (Mystery, 32 books),
cleans the data, stores it in CSV, Excel, and SQLite, and can be rerun to produce
a change report. Built as a learning project — **a practice sample, not client work.**

## What it does

1. **List pages** — walks the Mystery category across 2 pages, capturing each
   book's title, price, and detail-page URL.
2. **Detail pages** — fetches each book's detail page for its UPC, price,
   availability, and description. The UPC is available only on the detail page.
3. **Clean and validate** — converts price and stock to numbers, keeps one row
   per UPC, and logs rejected rows with their reason. The current run has
   32 accepted rows and 0 rejected rows.
4. **Dedupe and store** — deduplicates on UPC, writes CSV and Excel, and stores
   books in SQLite with UPC as the primary key. Re-running the load inserts
   0 new rows when the database already contains the same books.
5. **Recurring run and change detection** — compares fresh results with the
   stored data and writes a report of new, removed, and changed books. The
   latest report has 0 new, 0 removed, and 0 changed.
6. **Hardening** — HTTP requests use a 15-second timeout, retry transient
   failures with 2/4/8-second backoff, and append failures to an error log.
   The detail scraper saves progress after each book; after an interruption,
   it reloads saved detail rows and skips those URLs. The Scrapy spider also
   observes `robots.txt`.
7. **Scrapy spider** — `scripts/books_spider.py` combines list-page pagination
   and detail-page parsing in one spider.
8. **Visualize** — `scripts/phase9_visualize.py` summarizes stored prices,
   charts prices and ratings, and appends one row to the run-history log.

## Stack

Python 3 · requests · BeautifulSoup · pandas · Matplotlib · SQLite · unittest
· Scrapy spider (optional dependency)

## Setup

Run these commands from the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The Scrapy spider is optional and Scrapy is not in `requirements.txt`. To use
it, install Scrapy in the virtual environment:

```powershell
python -m pip install scrapy
```

## How to run

Run the pipeline from the project root, in order:

```powershell
python -m scripts.phase2_list_parse
python -m scripts.phase3_detail_scrape
python -m scripts.phase4_clean_validation
python -m scripts.phase5_dedupe_store
python -m scripts.phase6_change_detect
python -m scripts.phase9_visualize
```

The first phase uses the saved Travel HTML as a local parser example and
fetches the Mystery category from the practice site. Later scraping phases
require an internet connection.

Run the optional Scrapy spider with:

```powershell
scrapy runspider scripts\books_spider.py -O data\processed\mystery_books_scrapy.json
```

Use uppercase `-O` instead of `-o` to overwrite the previous output on each run;
lowercase `-o` appends and can leave multiple JSON arrays in one file.

Run the project tests from the project root:

```powershell
python -m unittest discover -s "parse Mystery\tests" -p "test_*.py" -v
```

The suite currently has 26 tests.

## Sample output

| File | Contents |
|---|---|
| `data/processed/mystery_books_clean.csv` | 32 rows with title, UPC, price, and stock |
| `data/processed/mystery_books_clean.xlsx` | The same 32 rows in the `books` sheet |
| `data/processed/books.db` | SQLite `books` table; 32 rows, UPC primary key |
| `data/processed/change_report.json` | Latest run: 0 new, 0 removed, 0 changed |

## Gallery

Screenshots below show the generated project outputs.

### Clean CSV

![Clean CSV sample showing the book data](docs/gallery/csv-sample.png)

### Excel workbook

![Excel workbook with the books sheet](docs/gallery/excel-sample.png)

### SQLite database

![SQLite books table with UPC values visible](docs/gallery/sqlite-rows.png)

### Change report

![Change report with empty new, removed, and changed lists](docs/gallery/change-report.png)

## What I learned building it

- A missing field should return `None` instead of crashing the parser.
- The site sends no charset header, so `requests` can guess Latin-1 and corrupt
  `£`. Setting `resp.encoding = "utf-8"` after the GET fixes the text.
- Avoid hard-coding a value a test is meant to verify; read it from the store.
- Save detail-page results as they are completed so an interrupted run can
  resume without refetching already-saved books.
- Be polite when scraping: use a one-second delay, retry transient failures
  with backoff, and have the Scrapy spider obey `robots.txt`.

## What the data shows

- **32 Mystery books** from one category by design; prices range from £10.69 to
  £59.48, with a median of £25.38 and a mean of £31.72.
- **By rating:** 7 1-star, 5 2-star, 8 3-star, 7 4-star, 5 5-star, and 0 unrated.
- **Across runs:** all 3 recorded change-detection runs had 0 new, 0 removed,
  and 0 changed books.
- **Charts:** [dashboard](docs/gallery/dashboard.png),
  [price distribution](docs/gallery/price-distribution.png),
  [books by rating](docs/gallery/books-by-rating.png), and
  [changes across runs](docs/gallery/run-history.png). Full cleaned data:
  [CSV](data/processed/mystery_books_clean.csv).