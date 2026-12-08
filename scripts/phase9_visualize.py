"""Phase 9 - charts from books.db. Reads the store; nothing hard-coded."""

import json
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg") # no window - writes PNG files only
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "books.db"
REPORT = ROOT / "data" / "processed" / "change_report.json"
HISTORY = ROOT / "data" / "processed" / "run_history.json"
GALLERY = ROOT / "docs" / "gallery"

def load_books():
    conn = sqlite3.connect(DB)
    try:
        return pd.read_sql_query("SELECT title, upc, price, stock, category, rating FROM books", conn)
    finally:
        conn.close()

def summary_stats(df):
    return {
        "n": len(df),
        "price_min": round(float(df["price"].min()), 2),
        "price_max": round(float(df["price"].max()), 2),
        "price_median": round(float(df["price"].median()), 2),
        "price_mean": round(float(df["price"].mean()), 2),
        "categories": sorted(df["category"].dropna().unique().tolist()),
    }

def rating_counts(df):
    counts = df["rating"].value_counts(dropna=False).sort_index()
    labels = ["Unrated" if pd.isna(r) else f"{int(r)} star" for r in counts.index]
    return labels, counts.tolist()

def draw_price_histogram(ax, df):
    bins = range(0, int(df["price"].max()) + 6, 5)
    counts, edges, _ = ax.hist(df["price"], bins=bins)
    return counts, edges

def append_run_history():
    """One row per run, from the current change_report.json. Never rewrite past rows."""
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    history = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []

    row = {
        "run": f"run {len(history) + 1}",
        "new": len(report["new"]),
        "removed": len(report["removed"]),
        "changed": len(report["changed"]),
    }
    history.append(row)
    HISTORY.write_text(json.dumps(history, indent=2), encoding="utf-8")
    return history

def main():
    GALLERY.mkdir(parents=True, exist_ok=True)
    df = load_books()
    stats = summary_stats(df)
    print(f"{stats['n']} books | price £{stats['price_min']}–£{stats['price_max']} | "
          f"median £{stats['price_median']} | mean £{stats['price_mean']} | "
          f"categories: {', '.join(stats['categories'])}")

    # Chart 1 - price distribution(£5 bins)
    fig, ax = plt.subplots()
    draw_price_histogram(ax, df)
    ax.set_xlabel("Price (£)")
    ax.set_ylabel("Books")
    ax.set_title(f"Price distribution — {stats['n']} Mystery books")
    fig.savefig(GALLERY / "price-distribution.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Chart 2 — books by rating (unrated kept as its own bar)
    labels, values = rating_counts(df)
    fig, ax = plt.subplots()
    ax.bar(labels, values)
    ax.set_xlabel("Star rating")
    ax.set_ylabel("Books")
    ax.set_title("Books by rating")
    fig.savefig(GALLERY / "books-by-rating.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Chart 3 — run history (flat at zero so far is the finding, not a failure)
    history = append_run_history()
    runs = [h["run"] for h in history]
    fig, ax = plt.subplots()
    ax.bar(runs, [h["new"] for h in history], label="new")
    ax.bar(runs, [h["removed"] for h in history], label="removed")
    ax.bar(runs, [h["changed"] for h in history], label="changed")
    ax.set_ylabel("Books")
    ax.set_title("Change detection — new / removed / changed per run")
    total_changes = sum(
        h[key] for h in history for key in ("new", "removed", "changed")
    )
    ax.set_ylim(0, max(1, total_changes * 1.2))
    ax.tick_params(axis="x", rotation=20)
    if total_changes == 0:
        ax.text(0.5, 0.5, "No changes recorded", ha="center", va="center",
                transform=ax.transAxes, color="#666666")
    ax.legend()
    fig.savefig(GALLERY / "run-history.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    print(f"wrote {len(list(GALLERY.glob('*.png')))} PNGs to docs/gallery/; "
          f"run history now {len(history)} runs")

if __name__ == "__main__":
    main()