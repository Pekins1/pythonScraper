import json

from pathlib import Path

from scripts.http_helpers import fetch
from src.parsers import parse_detail_page

BASE_URL = "https://books.toscrape.com"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0 Safari/537.36"
}

INPUT = Path("data/processed/mystery_books.json")
OUT = Path("data/processed/mystery_books_detail.json")
RAW_DIR = Path("data/raw/details")

def slug(detail_url):
    """'.../catalogue/its-only-the-himalayas_981/index.html' -> 'its-only-the-himalayas_981'."""
    return detail_url.rstrip("/").split("/")[-2]

def load_done(out_path):
    """Rows already fetched in a previous (possibly interrupted) run, keyed by detail URL."""
    if not out_path.exists():
        return{}
    rows = json.loads(out_path.read_text(encoding="utf-8"))
    return {r["detail_url"]: r for r in rows}

def main():
    books = json.loads(INPUT.read_text(encoding="utf-8"))
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    done = load_done(OUT)
    if done: 
        print(f"Resuming: {len(done)} of {len(books)} detail rows already fetched, skipping those.")
    rows = list(done.values())

    for i, book in enumerate(books, 1):
        if book["detail_url"]in done:
            continue
        resp = fetch(book["detail_url"]) # retries + backoff + error log live in http_helpers

        print(f"[{i}/{len(books)}] {book["title"][:40]}: status {resp.status_code}")
        (RAW_DIR / f"{slug(book["detail_url"])}.html").write_bytes(resp.content)

        detail = parse_detail_page(resp.text)
        if detail["price_text"] != book["price_text"]:
            print(f" ! price mismatch: list {book["price_text"]} vs detail {detail["price_text"]}")
        rows.append({**book, **detail})
        # Write after EVERY book: Ctrl+C now keeps the progress, it doesn't lose it.
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    upcs = [r["upc"] for r in rows]
    print(f"Detail total: {len(rows)} books,"
            f"{len([u for u in upcs if u])} with UPC, {len(set(upcs))} unique UPCs")
    print(f"Saved detail rows to {OUT}")

    if len(rows) == 32 and all(upcs) and len(set(upcs)) == 32:
        print("PASS: 32 detail records, every UPC present and unique.")
    else:
        print("FAIL: expected 32 records with 32 unique UPCs - check the missing ones.")

if __name__ == "__main__":
    main()