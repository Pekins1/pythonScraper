import requests
from bs4 import BeautifulSoup
from pathlib import Path

BASE_URL = "https://books.toscrape.com"
CATEGORY_URL = BASE_URL + "/catalogue/category/books/travel_2/index.html"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows HT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0 Safari/537.36"
}

def main():
    resp = requests.get(CATEGORY_URL, headers=HEADERS, timeout=15)
    print(f"Status: {resp.status_code}")
    print(f"Bytes: {len(resp.content)}")

    raw_path = Path("data/raw/travel_list.html")
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_bytes(resp.content)
    print(f"Saved raw HTML to {raw_path}") ## Basically cloned the page

    soup = BeautifulSoup(resp.text, "html.parser")
    links = soup.select("article.product_pod h3 a")
    print(f"Product links found: {len(links)}")
    for a in links[:3]:
        print(" -", a["title"], "->", a["href"])

    if resp.status_code == 200 and links:
        print("PASS: requests works here - proceed with requests + BeautifulSoup.")
    else:
        print("FAIL: requests blocked or empty - switch to Playwright for Phase 1.")

if __name__ == "__main__":
    main()