import time
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE_URL = "https://books.toscrape.com"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0 Safari/537.36"
}
TIMEOUT = 15          # same timeout Phases 2–3 already used
DELAY = 1.0           # polite: 1 second between requests, unchanged
MAX_RETRIES = 3       # 1 first try + 3 retries = 4 attempts max
BACKOFFS = (2, 4, 8)  # seconds to wait before retry 1, 2, 3
ERROR_LOG = Path("data/processed/error_log.txt")


def log_error(url, error):
    """One timestamped line per failed attempt. Append-only — never overwrite."""
    ERROR_LOG.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with ERROR_LOG.open("a", encoding="utf-8") as f:
        f.write(f"{ts} | {url} | {error}\n")


def fetch(url, get=requests.get, sleep=time.sleep):
    """GET with retries. Retries on connection errors and on 429 / 5xx.
    A 4xx other than 429 is not retried — the URL is wrong, not the network —
    so the 4xx raise sits OUTSIDE the retry handling on purpose: anything
    raised there propagates on the first attempt.
    Sleeps DELAY after a successful fetch, so callers drop their own sleep."""
    last_error = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            resp = get(url, headers=HEADERS, timeout=TIMEOUT)
        except requests.RequestException as e:
            last_error = e
            log_error(url, f"attempt {attempt + 1}/{MAX_RETRIES + 1}: {e}")
            if attempt < MAX_RETRIES:
                sleep(BACKOFFS[attempt])
                continue
            raise
        if resp.status_code == 429 or resp.status_code >= 500:
            last_error = requests.HTTPError(f"status {resp.status_code}")
            log_error(url, f"attempt {attempt + 1}/{MAX_RETRIES + 1}: {last_error}")
            if attempt < MAX_RETRIES:
                sleep(BACKOFFS[attempt])
                continue
            raise last_error
        resp.raise_for_status()  # 4xx other than 429: wrong URL, no retry, raises here
        resp.encoding = "utf-8"  # same fix as Phase 3: site sends no charset
        sleep(DELAY)
        return resp
    raise last_error