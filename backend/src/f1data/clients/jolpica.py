"""
Jolpica F1 API client. Base: https://api.jolpi.ca/ergast/f1/

Thin wrapper over BaseClient. Methods return the raw MRData JSON dicts; the
transform layer shapes them into rows. Handles offset pagination using the
`total` field so multi-page responses are fully retrieved.
"""
from __future__ import annotations

from typing import Any, Iterator

from backend.src.f1data.clients.base import BaseClient

JOLPICA_BASE = "https://api.jolpi.ca/ergast/f1"
MAX_LIMIT = 100  # Jolpica's documented maximum page size


class JolpicaClient(BaseClient):
    def __init__(self, **kwargs: Any) -> None:
        super().__init__(base_url=JOLPICA_BASE, **kwargs)

    def get_results(self, season: int, rnd: int) -> dict:
        """
        Race results for one round. A single race has <=33 drivers (22 main and upto 11 academy drivers),
        so one page (limit 100) is sufficient.
        """
        return self.get_json(f"/{season}/{rnd}/results.json", {"limit": MAX_LIMIT})

    def get_season_schedule(self, season: int) -> dict:
        """All races (calendar) for a season."""
        return self.get_json(f"/{season}/races.json", {"limit": MAX_LIMIT})

    def _paginate(self, path: str) -> Iterator[dict]:
        """
        Yield each page dict for an endpoint, walking offset until we've
        seen `MRData.total` items, then merges the inner lists.
        """
        offset = 0
        while True:
            page = self.get_json(path, {"limit": MAX_LIMIT, "offset": offset})
            yield page
            mr = page.get("MRData", {})
            total = int(mr.get("total", 0))
            limit = int(mr.get("limit", MAX_LIMIT))
            offset += limit
            if offset >= total:
                break

    def get_season_results(self, season: int) -> Iterator[dict]:
        """
        Every race result in a season, yielded page by page.
        One filtered query per page is far cheaper than one request per round
        (Jolpica's own rate-limit advice).
        """
        yield from self._paginate(f"/{season}/results.json")
