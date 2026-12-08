import json
from pathlib import Path

from src.cleaners import clean_row

INPUT = Path("data/processed/mystery_books_detail.json")
CLEAN_OUT = Path("data/processed/mystery_books_clean.json")
REPORT_OUT = Path("data/processed/validation_report.json")

def main():
    rows = json.loads(INPUT.read_text(encoding="utf-8"))
    clean, rejects, seen_upcs = [], [], set()
    for i, row in enumerate(rows):
        cleaned, reason = clean_row(row)
        if cleaned is None:
            rejects.append({"index": i, "title": row.get("title"),
                            "upc": row.get("upc"), "reason": reason})
            continue
        seen_upcs.add(cleaned["upc"])
        clean.append(cleaned)

    report = {
        "input_rows": len(rows),
        "accepted": len(clean),
        "rejected": len(rejects),
        "rejects": rejects,
    }

    CLEAN_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    
    CLEAN_OUT.write_text(json.dumps(clean, indent=2), encoding="utf-8")
    REPORT_OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Input: {len(rows)} rows -> accepted {len(clean)}, rejected {len(rejects)}")
    for r in rejects:
        print(f" REJECT [{r['index']}] {r.get("title")!r} upc={r.get('upc')}: {r['reason']}")
    print(f"Saved clean rows to {CLEAN_OUT}")
    print(f"Saved validation report to {REPORT_OUT}")

    if len(clean) == 32 and len(rejects) == 0 and len(seen_upcs) == 32:
        print("PASS: 32 clean rows, one per UPC, 0 rejects.")
    else:
        print("CHECK: see validation_report.json - every reject must have a reason.")


if __name__ == "__main__": 
    main()