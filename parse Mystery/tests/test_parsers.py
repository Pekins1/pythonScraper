import json
import unittest
from pathlib import Path

from src.parsers import next_page_url, parse_list_page, parse_detail_page
from bs4 import BeautifulSoup

TRAVEL_URL = "https://books.toscrape.com/catalogue/category/books/travel_2/index.html"
MYSTERY_URL = "https://books.toscrape.com/catalogue/category/books/mystery_3/index.html"

class TestListParser(unittest.TestCase):
    def test_travel_saved_html_has_11_books(self):
        html = Path("data/raw/travel_list.html").read_text(encoding="utf-8")
        books = parse_list_page(html, TRAVEL_URL)
        self.assertEqual(len(books), 11)
        self.assertEqual(books[0]["title"], "It's Only the Himalayas")
        self.assertTrue(books[0]["detail_url"].startswith("https://books.toscrape.com/"))
        self.assertTrue(books[0]["price_text"].startswith("£"))

    def test_mystery_saved_pages_total_32_unique(self):
        books = []
        for page in (1,2):
            html = Path(f"data/raw/mystery_page{page}.html").read_text(encoding="utf-8")
            books.extend(parse_list_page(html, MYSTERY_URL))
        urls = [b["detail_url"] for b in books]
        self.assertEqual(len(books), 32)
        self.assertEqual(len(set(urls)), 32)

    def test_next_page_link_present_on_page1_absent_on_page2(self):
        page1 = BeautifulSoup(
            Path("data/raw/mystery_page1.html").read_text(encoding="utf-8"), "html.parser"
        )
        page2 = BeautifulSoup(
            Path("data/raw/mystery_page2.html").read_text(encoding="utf-8"), "html.parser"
        )

        self.assertIsNotNone(next_page_url(page1,MYSTERY_URL))
        self.assertIsNone(next_page_url(page2, MYSTERY_URL))

class TestDetailParser(unittest.TestCase):
    def test_detail_parser_known_book(self):
        # Needs the runner to have saved the 32 detail pages first.
        files = sorted(Path("data/raw/details").glob("*.html"))
        self.assertEqual(len(files), 32)
        d = parse_detail_page(files[0].read_text(encoding="utf-8"))
        self.assertTrue(d["upc"])
        self.assertTrue(d["price_text"].startswith("£"))
        self.assertIn("stock", d["availability_text"].lower())
        self.assertEqual(d["category"], "Mystery")

    def test_detail_json_all_32_have_unique_upc(self):
        rows = json.loads(Path("data/processed/mystery_books_detail.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 32)
        upcs = [r["upc"] for r in rows]
        self.assertTrue(all(upcs))
        self.assertEqual(len(set(upcs)), 32)

    def test_detail_missing_description_returns_none(self):
        # A book with no description block must parse, not crash.
        html = ('<div class="product_main"><h1>X</h1>'
                '<p class="price_color">£1.00</p>'
                '<p class="instock availability">In Stock</p></div>'
                '<table class="table table-striped">'
                '<tr><th>UPC</th><td>abc123</td></tr></table>')
        d = parse_detail_page(html)
        self.assertIsNone(d["description"])
        self.assertEqual(d["upc"], "abc123")

if __name__ == "__main__":
    unittest.main()