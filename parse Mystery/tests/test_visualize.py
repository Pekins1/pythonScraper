import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import matplotlib.pyplot as plt
import pandas as pd

from scripts import phase9_visualize as visualize


def make_books():
    return pd.DataFrame({
        "title": ["A", "B", "C", "D", "E"],
        "upc": ["a", "b", "c", "d", "e"],
        "price": [10, 20, 30, 40, 50],
        "stock": [1, 2, 3, 4, 5],
        "category": ["Mystery"] * 5,
        "rating": [5, 3, None, 3, 5],
    })


class TestVisualize(unittest.TestCase):
    def test_histogram_bins_include_every_book(self):
        books = make_books()
        fig, ax = plt.subplots()
        try:
            counts, _ = visualize.draw_price_histogram(ax, books)
            self.assertEqual(int(sum(counts)), len(books))
        finally:
            plt.close(fig)

    def test_rating_counts_keep_unrated_book(self):
        books = make_books()
        labels, counts = visualize.rating_counts(books)

        self.assertEqual(dict(zip(labels, counts)), {
            "3 star": 2,
            "5 star": 2,
            "Unrated": 1,
        })

    def test_summary_stats_match_synthetic_prices(self):
        stats = visualize.summary_stats(make_books())

        self.assertEqual(stats["price_min"], 10)
        self.assertEqual(stats["price_max"], 50)
        self.assertEqual(stats["price_median"], 30)

    def test_run_history_appends_one_row_and_preserves_existing_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            report_path = Path(directory) / "change_report.json"
            history_path = Path(directory) / "run_history.json"
            existing_rows = [
                {"run": "run 1", "new": 0, "removed": 0, "changed": 0},
                {"run": "run 2", "new": 1, "removed": 0, "changed": 2},
            ]
            report_path.write_text(json.dumps({
                "new": [{"upc": "new-book"}],
                "removed": [],
                "changed": [{"upc": "changed-book"}],
            }), encoding="utf-8")
            history_path.write_text(json.dumps(existing_rows), encoding="utf-8")

            with patch.object(visualize, "REPORT", report_path), \
                    patch.object(visualize, "HISTORY", history_path):
                history = visualize.append_run_history()

            self.assertEqual(len(history), 3)
            self.assertEqual(history[:2], existing_rows)
            self.assertEqual(history[2], {
                "run": "run 3",
                "new": 1,
                "removed": 0,
                "changed": 1,
            })
            self.assertEqual(json.loads(history_path.read_text(encoding="utf-8")), history)


if __name__ == "__main__":
    unittest.main()
