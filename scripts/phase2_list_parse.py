import json

from pathlib import Path

from bs4 import BeautifulSoup

from scripts.http_helpers import fetch
from src.parsers import parse_list_page, next_page_url

BASE_URL = "https://books.toscrape.com"
TRAVEL_URL = BASE_URL + "/catalogue/category/books/travel_2/index.html"
MYSTERY_URL = BASE_URL + "/catalogue/category/books/mystery_3/index.html"


def main():
    # Job 1 - parse the saved Travel page (no network).
    travel_html = Path("data/raw/travel_list.html").read_text(encoding="utf-8")
    travel = parse_list_page(travel_html, TRAVEL_URL)
    print(f"Travel (saved HTML): {len(travel)} books")
    print(" - first:", travel[0]["title"], "|", travel[0]["price_text"])

    # Job 2 - fetch Mystery page by page until no next link.
    books, url, page = [], MYSTERY_URL, 1
    while url:
        resp = fetch(url)
        print(f"Mystery page {page}: status {resp.status_code}, {len(resp.content)} bytes")
        Path(f"data/raw/mystery_page{page}.html").write_bytes(resp.content)

        soup = BeautifulSoup(resp.text, "html.parser")
        page_books = parse_list_page(resp.text, url)
        print(f" -> {len(page_books)} books on this page")
        books.extend(page_books)

        url = next_page_url(soup, url)
        page += 1
    
    urls = [b["detail_url"] for b in books]
    print(f"Mystery total: {len(books)} books, {len(set(urls))} unique detail URLs")
    Path("data/processed/mystery_books.json").write_text(
        json.dumps(books, indent=2), encoding="utf-8"
    )
    print("Saved parsed rows to data/processed/mystery_books.json")

    if len(books) == 32 and len(set(urls)) == 32:
        print("PASS: 32 books, no duplicates - pagination works.")
    else:
        print("FAIL: expected 32 unique books - check the page count / duplicate URLs.")

if __name__ == "__main__":
    main()
    