"""Tests for the HTTP client layer using httpx.MockTransport — no real network.

We verify the three behaviours that matter: 429 retry-then-succeed, honoring
Retry-After, and offset pagination stopping at `total`. Backoff sleeps are
patched to zero so tests run instantly.
"""
from __future__ import annotations

import httpx
import pytest

from f1data.clients.base import BaseClient, HTTPError
from f1data.clients.jolpica import JolpicaClient


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    # neutralise both the throttle and the backoff so tests are instant
    monkeypatch.setattr("f1data.clients.base.time.sleep", lambda *_: None)
    monkeypatch.setattr("f1data.clients.base.RateLimiter.wait", lambda self: None)


def _client_with(handler) -> BaseClient:
    transport = httpx.MockTransport(handler)
    http = httpx.Client(transport=transport)
    return BaseClient("https://example.test", client=http, backoff_base=0.0)


def test_retries_on_429_then_succeeds() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] < 3:
            return httpx.Response(429, text="Request was throttled")
        return httpx.Response(200, json={"ok": True})

    c = _client_with(handler)
    assert c.get_json("/x") == {"ok": True}
    assert calls["n"] == 3        # two 429s then success


def test_gives_up_after_max_retries() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429)

    transport = httpx.MockTransport(handler)
    c = BaseClient("https://example.test",
                   client=httpx.Client(transport=transport),
                   max_retries=2, backoff_base=0.0)
    with pytest.raises(HTTPError) as ei:
        c.get_json("/x")
    assert "429" in str(ei.value)


def test_non_retryable_4xx_raises_immediately() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(404, text="nope")

    c = _client_with(handler)
    with pytest.raises(HTTPError):
        c.get_json("/missing")
    assert calls["n"] == 1        # 404 not retried


def test_retry_after_header_parsed() -> None:
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        if not seen:
            seen.append(1)
            return httpx.Response(429, headers={"Retry-After": "2"})
        return httpx.Response(200, json={"ok": 1})

    # capture the sleep duration the client chooses
    slept = []
    c = _client_with(handler)
    import f1data.clients.base as base
    base.time.sleep = lambda s: slept.append(s)  # type: ignore
    assert c.get_json("/x") == {"ok": 1}
    assert slept and slept[0] == 2.0   # used Retry-After, not backoff


def test_pagination_walks_offset_until_total() -> None:
    # total=250 over pages of 100 -> 3 pages (offsets 0,100,200)
    def handler(request: httpx.Request) -> httpx.Response:
        offset = int(request.url.params.get("offset", "0"))
        return httpx.Response(200, json={
            "MRData": {"limit": "100", "offset": str(offset), "total": "250",
                       "RaceTable": {"Races": [{"round": str(offset)}]}}
        })

    http = httpx.Client(transport=httpx.MockTransport(handler))
    jc = JolpicaClient(client=http, backoff_base=0.0)
    pages = list(jc.get_season_results(2024))
    assert len(pages) == 3
    offsets = [int(p["MRData"]["offset"]) for p in pages]
    assert offsets == [0, 100, 200]
