import json
import unittest
from pathlib import Path

from src.cleaners import clean_price, clean_row, clean_stock

CLEAN = Path("data/processed/mystery_books_clean.json")


class TestCleaners(unittest.TestCase):
    def test_clean_price(self):
        self.assertEqual(clean_price("£45.17"), 45.17)
        self.assertEqual(clean_price("£1,299.00"), 1299.00)
        self.assertIsNone(clean_price(None))
        self.assertIsNone(clean_price("£abc"))

    def test_clean_stock(self):
        self.assertEqual(clean_stock("In stock (19 available)"), 19)
        self.assertEqual(clean_stock("Out of stock"), 0)
        self.assertIsNone(clean_stock(None))
        self.assertIsNone(clean_stock("In stock"))

    def test_clean_row_rejects_with_reasons(self):
        good = {"title": "X", "upc": "abc", "price_text": "£10.00",
                "availability_text": "In stock (3 available)"}
        row, reason = clean_row(good)
        self.assertIsNone(reason)
        self.assertEqual(row["price"], 10.00)
        self.assertEqual(row["stock"], 3)

        self.assertEqual(clean_row({**good, "price_text": "£0.00"})[1], "price_not_positive")
        self.assertEqual(clean_row({**good, "upc": None})[1], "missing_upc")
        self.assertEqual(clean_row({**good, "title": "   "})[1], "missing_title")
        self.assertEqual(clean_row({**good, "availability_text": "In stock"})[1], "stock_count_missing")

    def test_clean_output_32_rows_one_per_upc(self):
        rows = json.loads(CLEAN.read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 32)
        upcs = [r["upc"] for r in rows]
        self.assertEqual(len(set(upcs)), 32)
        self.assertTrue(all(r["price"] > 0 for r in rows))
        self.assertTrue(all(isinstance(r["stock"], int) for r in rows))

if __name__ == "__main__":
    unittest.main()