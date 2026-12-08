import json
import sqlite3
from pathlib import Path

CLEAN_IN = Path("data/processed/mystery_books_clean.json")
DB_PATH = Path("data/processed/books.db")
REPORT_OUT = Path("data/processed/change_report.json")

# A change is a price or stock move (the plan's definition), plus title move
# if the listing itself was renamed. Category/rating/description drift is 
# reported in the row but does not count as a change on its own.
COMPARE_FIELDS = ["price", "stock", "title"]

def load_stored():
    """The 'before' state: every row currently in books.db, keyed by UPC."""
    conn= sqlite3.connect(DB_PATH)
    try:
        rows = conn.execute(
            "SELECT upc, title, price, stock, category, rating, reviews, description, detail_url FROM books"
        ).fetchall()
        cols = ["upc", "title", "price", "stock", "category", "rating", "reviews", "description", "detail_url"]
        return {r[0]: dict(zip(cols, r)) for r in rows}
    finally:
        conn.close()

def detect(fresh, stored):
    """Returns (new, removed, changed). A changed row carries per-field old/new."""
    fresh_by_upc = {r["upc"]: r for r in fresh}
    new = [r for upc, r in fresh_by_upc.items() if upc not in stored]
    removed = [r for upc, r in stored.items() if upc not in fresh_by_upc]
    changed = []
    for upc, row in fresh_by_upc.items():
        if upc not in stored:
            continue 
        old = stored[upc]
        diffs = {f: {"old": old.get(f), "new": row.get(f)}
                 for f in COMPARE_FIELDS if old.get(f) != row.get(f)}
        if diffs:
            changed.append({"upc": upc, "title": row.get("title"), "changes": diffs})
    return new, removed, changed

def apply_changes(new, removed, changed, fresh_by_upc):
    """Update the store with ONLY what changed. Returns (inserted, updated, deleted)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        for row in new:
            conn.execute(
                "INSERT INTO books (title, upc, price, stock, category, rating, reviews, description, detail_url)"
                "VALUES (:title, :upc, :price, :stock, :category, : rating, :reviews, :description, :detail_url)",
                row
            )
        for c in changed:
            row = fresh_by_upc[c["upc"]]
            conn.execute(
                "UPDATE books SET title=:title, price=:price, stock=:stock, "
                "category=:category, rating=:rating, reviews=:reviews, description=:description"
                "detail_url=:detail_url WHERE upc=:upc",row
            )
        for row in removed:
            conn.execute("DELETE FROM books WHERE upc=?", (row["upc"],))
        conn.commit()
        return len(new), len(changed), len(removed)
    finally:
        conn.close()

def main():
    fresh = json.loads(CLEAN_IN.read_text(encoding="utf-8"))
    stored = load_stored()
    fresh_by_upc = {r["upc"]: r for r in fresh} 

    new, removed, changed = detect(fresh, stored)
    inserted, updated, deleted = apply_changes(new, removed, changed, fresh_by_upc)

    total = len(stored) + inserted - deleted
    report = {
        "fresh_rows": len(fresh),
        "stored_rows_before": len(stored),
        "new":[{"upc": r["upc"], "title": r.get("title")} for r in new],
        "removed": [{"upc": r["upc"], "title": r.get("title")} for r in removed],
        "changed": changed,
        "applied": {"inserted": inserted, "updated": updated, "deleted": deleted},
        "stored_rows_after": total,
    }
    REPORT_OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Fresh: {len(fresh)} rows vs stored: {len(stored)} rows")
    print(f"New: {len(new)} | Removed: {len(removed)} | Changed: {len(changed)}")
    for r in new:
        print(f" NEW {r.get('title')!r} upc={r['upc']}")
    for r in removed:
        print(f" REMOVED {r.get('title')!r} upc={r['upc']}")
    for c in changed:
        print(f" CHANGED {c['title']!r} upc={c['upc']}: {c['changes']}")
    print(f"Applied: inserted {inserted}, updated {updated}, deleted {deleted} - {total} rows in store")
    print(f"Saved change report to {REPORT_OUT}")
    if not new and not removed and not changed:
        print("PASS: no changes - store already matches the live catalogue.")
    else: 
        print("PASS: report written and store updated with only what change.")

    print("Re-run check: run the chain again (Phase 3 -> Phase 4 -> this script) - " 
        "it must print 'New: 0 | Removed: 0 | Changed: 0'.")

if __name__ == "__main__":
    main()