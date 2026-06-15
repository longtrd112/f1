"""
Shared HTTP layer for all API clients.

Responsibilities (kept here so every client inherits them):
  - a single httpx.Client with a sane timeout and User-Agent
  - proactive throttling to stay under a requests-per-second ceiling
  - reactive retry with backoff on HTTP 429 and 5xx, honoring Retry-After
  - JSON decoding

Jolpica's documented limits (unauthenticated): burst 4 req/s, sustained
500 req/hour; over either -> HTTP 429. We default the throttle below 4 req/s
and back off on 429. Limits "will decrease" per their docs, so the rate is
configurable rather than hard-coded.
"""
from __future__ import annotations

import time
from typing import Any

import httpx


class RateLimiter:
    """Token-ish throttle: ensures at least `min_interval` seconds between requests."""

    def __init__(self, max_per_second: float) -> None:
        self.min_interval = 1.0 / max_per_second if max_per_second > 0 else 0.0
        self._last = 0.0

    def wait(self) -> None:
        if self.min_interval <= 0:
            return
        now = time.monotonic()
        elapsed = now - self._last
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self._last = time.monotonic()


class HTTPError(RuntimeError):
    """Raised when a request ultimately fails after retries."""
    pass


class BaseClient:
    def __init__(
        self,
        base_url: str,
        *,
        max_per_second: float = 3.0,  # under Jolpica's 4 req/s burst ceiling
        max_retries: int = 5,
        backoff_base: float = 1.0,
        timeout: float = 20.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.limiter = RateLimiter(max_per_second)
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self._client = client or httpx.Client(
            timeout=timeout,
            headers={"User-Agent": "f1data/0.1.0 (personal project)"},
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "BaseClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def get_json(self, path: str, params: dict | None = None) -> dict[str, Any]:
        """GET `path` relative to base_url, returning parsed JSON.

        Retries on 429 and 5xx with exponential backoff, honoring a
        Retry-After header when the server provides one. Raises HTTPError
        after exhausting retries, or on a non-retryable 4xx.
        """
        url = f"{self.base_url}/{path.lstrip('/')}"
        attempt = 0
        while True:
            self.limiter.wait()
            try:
                resp = self._client.get(url, params=params)
            except httpx.RequestError as exc:
                # network-level failure (DNS, connection) -> retry
                attempt += 1
                if attempt > self.max_retries:
                    raise HTTPError(f"network error after {attempt} tries: {exc}") from exc
                time.sleep(self._backoff(attempt))
                continue

            if resp.status_code == 200:
                return resp.json()

            if resp.status_code == 429 or resp.status_code >= 500:
                attempt += 1
                if attempt > self.max_retries:
                    raise HTTPError(
                        f"{resp.status_code} after {attempt} tries for {url}"
                    )
                time.sleep(self._retry_after(resp) or self._backoff(attempt))
                continue

            raise HTTPError(f"{resp.status_code} for {url}: {resp.text[:200]}")

    def _backoff(self, attempt: int) -> float:
        """Exponential backoff: base * 2^(attempt-1), capped at 60s."""
        return min(self.backoff_base * (2 ** (attempt - 1)), 60.0)

    @staticmethod
    def _retry_after(resp: httpx.Response) -> float | None:
        """Parse a Retry-After header (seconds form) if present."""
        val = resp.headers.get("Retry-After")
        if not val:
            return None
        try:
            return float(val)
        except ValueError:
            return None  # HTTP-date form is not handled, fall back to backoff
