import json
import sqlite3
from pathlib import Path

import pandas as pd

CLEAN_IN = Path("data/processed/mystery_books_clean.json")
CSV_OUT = Path("data/processed/mystery_books_clean.csv")
XLSX_OUT = Path("data/processed/mystery_books_clean.xlsx")
DB_OUT = Path("data/processed/books.db")
REPORT_OUT = Path("data/processed/dedupe_report.json")



COLUMNS = ["title", "upc", "price", "stock", "category", 
           "rating", "reviews", "description", "detail_url"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS books(
    upc TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    price REAL NOT NULL CHECK (price > 0),
    stock INTEGER NOT NULL,
    category TEXT,
    rating INTEGER,
    reviews INTEGER,
    description TEXT,
    detail_url TEXT
)
"""

def dedupe(rows):
    """First-seen wins on UPC. Returns (kept, dropped) - dropped rows carry a reason."""
    kept, dropped, seen = [],[], set()
    for i, row in enumerate(rows):
        if row["upc"] in seen:
            dropped.append({"index": i, "title": row.get("title"),
                             "upc": row.get("upc"), "reason": "duplicate_upc"})#
            continue
        seen.add(row["upc"])
        kept.append(row)
    return kept, dropped

def load_sqlite(rows):
    """INSERT OR IGNORE — the UPC primary key rejects duplicates even if dedupe missed one. Returns (inserted, total_in_db)."""
    conn = sqlite3.connect(DB_OUT)
    try:
        conn.execute(SCHEMA)
        before = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        conn.executemany(
            "INSERT OR IGNORE INTO books"
            "(title, upc, price, stock, category, rating, reviews, description, detail_url)"
            "VALUES (:title, :upc, :price, :stock, :category, :rating, :reviews, :description, :detail_url)",
            rows,
        )
        conn.commit()
        after = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        return after - before, after # this tells us the ammount of data inserted and the total data after the insertion
    finally:
        conn.close()

def main():
    rows = json.loads(CLEAN_IN.read_text(encoding="utf-8"))
    kept, dropped = dedupe(rows)

    df = pd.DataFrame(kept, columns=COLUMNS)
    df.to_csv(CSV_OUT, index=False)
    df.to_excel(XLSX_OUT,index=False, sheet_name="books")

    inserted, total = load_sqlite(kept)

    report = {
        "input_rows": len(rows),
        "kept": len(kept),
        "dropped_duplicates": len(dropped),
        "dropped": dropped,
        "sqlite_inserted_this_run": inserted,
        "slite_total_rows": total,
    }

    REPORT_OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Input: {len(rows)} rows -> kept {len(kept)}, dropped {len(dropped)} duplicates")
    for d in dropped:
        print(f" DROP [{d['index']}] {d.get('title')!r} upc ={d.get('upc')}:{d['reason']}")
    print(f"Saved CSV to {CSV_OUT} ({len(df)} rows)")
    print(f"Saved XLSX to {XLSX_OUT} ({len(df)} rows)")
    print(f"SQLite: inserted {inserted} new rows, {total} total in books")
    print(f"Saved dedupe report to {REPORT_OUT}")

    if len(kept) == 32 and len(dropped) == 0 and total == 32:
        print("PASS: 32 rows stored, one per UPC, 0 duplicates.")
    else: 
        print("CHECK: see dedupe_report.json - every dropped row must have a reason.")

    print("Re-run check: run this script again - it must print 'inserted 0 new rows'.")


if __name__ == "__main__":
    main()
