import json
import sqlite3
import unittest
from pathlib import Path

import pandas as pd

from scripts.phase5_dedupe_store import dedupe

CLEAN = Path("data/processed/mystery_books_clean.json")
CSV = Path("data/processed/mystery_books_clean.csv")
XLSX = Path("data/processed/mystery_books_clean.xlsx")
DB = Path("data/processed/books.db")

class TestStorage(unittest.TestCase):
    def test_dedupe_first_seen_wins(self):
        rows = [
            {"title": "A", "upc": "u1", "price": 10.0, "stock": 3},
            {"title": "A again", "upc": "u1", "price": 99.0, "stock": 0},
            {"title": "B", "upc": "u2", "price": 5.0, "stock": 1},
        ]
        kept, dropped = dedupe(rows)
        self.assertEqual(len(kept), 2)
        self.assertEqual(kept[0]["title"], "A") # first seen wins, not the later copy
        self.assertEqual(len(dropped), 1)
        self.assertEqual(dropped[0]["reason"], "duplicate_upc")

    def test_csv_matches_clean_json(self):
        clean = json.loads(CLEAN.read_text(encoding="utf-8"))
        df = pd.read_csv(CSV)
        self.assertEqual(len(df), 32)
        self.assertEqual(len(clean), 32)
        self.assertEqual(sorted(df["upc"].tolist()), sorted(r["upc"] for r in clean))
        self.assertTrue((df["price"] > 0).all())

    def test_excel_matches_csv(self):
        df_csv = pd.read_csv(CSV)
        df_xlsx = pd.read_excel(XLSX, sheet_name="books")
        self.assertEqual(len(df_xlsx), 32)
        self.assertEqual(df_xlsx["upc"].tolist(), df_csv["upc"].tolist())
        self.assertEqual(df_xlsx["title"].tolist(), df_csv["title"].tolist())

    def test_sqlite_count_and_pk(self):
        conn = sqlite3.connect(DB)
        try:
            total = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
            self.assertEqual(total, 32)
            distinct = conn.execute("SELECT COUNT(DISTINCT upc) FROM books").fetchone()[0]
            self.assertEqual(distinct, 32)

            existing_upc = conn.execute("SELECT upc FROM books LIMIT 1").fetchone()[0]

            # The primary key must reject a duplicate key outright.
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO books (upc, title, price, stock)"
                    "VALUES (?, ?, ?, ?)",
                    (existing_upc, "dup", 1.0, 1),
                )
        finally:
            conn.close()

if __name__ == "__main__":
    unittest.main()