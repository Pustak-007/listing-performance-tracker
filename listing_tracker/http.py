"""Small HTTP GET client: on-disk cache, per-host pacing, retry with backoff."""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from urllib.parse import urlencode, urlparse

import requests

# Minimum seconds between two requests to the same host. CoinGecko's keyless
# tier is the strictest of the APIs used here.
MIN_INTERVAL = {"api.coingecko.com": 4.0, "api.mexc.com": 0.2,
                "api.geckoterminal.com": 6.5}
RETRY_STATUS = {429, 500, 502, 503, 504}


class FetchError(Exception):
    """A request that failed for good (after retries, or not retryable)."""


class HttpClient:
    def __init__(self, cache_dir: str | Path = ".cache", ttl: int = 900,
                 max_attempts: int = 4, session=None, sleep=time.sleep):
        self.cache_dir = Path(cache_dir)
        self.ttl = ttl
        self.max_attempts = max_attempts
        self.session = session or requests.Session()
        self.sleep = sleep
        self._last_call: dict[str, float] = {}

    def _cache_path(self, url: str) -> Path:
        return self.cache_dir / f"{hashlib.sha256(url.encode()).hexdigest()}.json"

    def get_json(self, url: str, params: dict | None = None, headers: dict | None = None,
                 ttl: int | None = None):
        full = f"{url}?{urlencode(sorted(params.items()))}" if params else url
        path = self._cache_path(full)  # headers (API keys) are never cached
        if path.exists() and time.time() - path.stat().st_mtime < (self.ttl if ttl is None else ttl):
            return json.loads(path.read_text())

        host = urlparse(full).netloc
        error = "no attempt made"
        for attempt in range(self.max_attempts):
            wait = MIN_INTERVAL.get(host, 0) - (time.monotonic() - self._last_call.get(host, -1e9))
            if wait > 0:
                self.sleep(wait)
            self._last_call[host] = time.monotonic()
            delay = 2 ** (attempt + 1)
            try:
                response = self.session.get(full, headers=headers, timeout=30)
            except requests.RequestException as exc:
                error = type(exc).__name__
            else:
                if response.status_code == 200:
                    try:
                        data = response.json()
                    except ValueError as exc:
                        raise FetchError(f"{host}: response was not JSON") from exc
                    self.cache_dir.mkdir(parents=True, exist_ok=True)
                    path.write_text(json.dumps(data))
                    return data
                error = f"HTTP {response.status_code}"
                if response.status_code not in RETRY_STATUS:
                    break
                retry_after = response.headers.get("Retry-After", "")
                if retry_after.isdigit():
                    delay = min(int(retry_after), 120)
            if attempt + 1 < self.max_attempts:
                self.sleep(delay)
        raise FetchError(f"{host}: {error}")
