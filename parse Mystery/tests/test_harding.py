import json
import unittest
from pathlib import Path
from unittest.mock import Mock

import requests

from scripts.http_helpers import BACKOFFS, fetch


class FakeResp:
    def __init__(self, status=200, text="<html></html>"):
        self.status_code = status
        self.text = text
        self.content = text.encode()
        self.encoding = None

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"status {self.status_code}")


def failing_then_ok(failures):
    """A fake get() that fails `failures` times (500), then returns 200."""
    calls = {"n": 0}

    def get(url, headers=None, timeout=None):
        calls["n"] += 1
        if calls["n"] <= failures:
            return FakeResp(status=500)
        return FakeResp(status=200)

    get.calls = calls
    return get


class TestHardening(unittest.TestCase):
    def test_fetch_retries_then_succeeds(self):
        get = failing_then_ok(2)
        resp = fetch("http://x", get=get, sleep=lambda s: None)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(get.calls["n"], 3)  # 2 failures + 1 success

    def test_fetch_gives_up_after_max_retries_and_logs(self):
        import scripts.http_helpers as h
        old_log = h.ERROR_LOG
        h.ERROR_LOG = Path("data/processed/test_error_log.txt")
        try:
            get = failing_then_ok(99)
            with self.assertRaises(requests.HTTPError):
                fetch("http://x", get=get, sleep=lambda s: None)
            self.assertEqual(get.calls["n"], 4)  # 1 try + 3 retries
            lines = h.ERROR_LOG.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 4)
            self.assertIn("http://x", lines[0])
        finally:
            h.ERROR_LOG.unlink(missing_ok=True)
            h.ERROR_LOG = old_log

    def test_fetch_does_not_retry_a_404(self):
        get = Mock(return_value=FakeResp(status=404))
        with self.assertRaises(requests.HTTPError):
            fetch("http://x", get=get, sleep=lambda s: None)
        self.assertEqual(get.call_count, 1)  # wrong URL: one attempt, no retries

    def test_backoff_waits_grow(self):
        waits = []
        get = failing_then_ok(2)
        fetch("http://x", get=get, sleep=waits.append)
        # Sleeps: 2s + 4s backoff, then 1s polite delay after the success.
        self.assertEqual(waits, [BACKOFFS[0], BACKOFFS[1], 1.0])


if __name__ == "__main__":
    unittest.main()
