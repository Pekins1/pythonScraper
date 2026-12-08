import unittest

from scripts.phase6_change_detect import detect

def row(upc, title="T", price=10.0, stock=5):
    return{"upc": upc, "title": title, "price": price, "stock": stock,
           "category": "Mystery", "rating": 3, "reviews": 0,
           "description": None, "detail_url": "http://x"}

class TestChangeDetect(unittest.TestCase):
    def test_detects_new_and_removed(self):
        stored = {"u1": row("u1"), "u2": row("u2")}
        fresh = [row("u1"), row("u3", title="New book")]
        new, removed, changed = detect(fresh, stored)
        self.assertEqual([r["upc"] for r in new], ["u3"])
        self.assertEqual([r["upc"] for r in removed], ["u2"])
        self.assertEqual(changed, [])

    def test_detects_price_and_stock_change(self):
        stored = {"u1": row("u1", price=10.0, stock=5)}
        fresh = [row("u1", price=12.5, stock=2)]
        new, removed, changed = detect(fresh, stored)
        self.assertEqual(new, [])
        self.assertEqual(removed, [])
        self.assertEqual(len(changed), 1)
        self.assertEqual(changed[0]["changes"]["price"], {"old": 10.0, "new": 12.5})
        self.assertEqual(changed[0]["changes"]["stock"], {"old": 5, "new": 2})#

    def test_no_change_when_rows_identical(self):
        stored = {"u1": row("u1"), "u2": row("u2")}
        fresh = [row("u1"), row("u2")]
        new, removed, changed = detect(fresh, stored)
        self.assertEqual((new, removed, changed), ([], [], []))

    def test_unchanged_fields_do_not_count_as_changed(self):
        # Same price/stock/title, different description only — not a change.
        stored = {"u1": row("u1")}
        stored["u1"]["description"] = "old text"
        fresh = [row("u1")]
        fresh[0]["description"] = "new text"
        new, removed, changed = detect(fresh, stored)
        self.assertEqual(changed, [])

if __name__ == "__main__":
    unittest.main()