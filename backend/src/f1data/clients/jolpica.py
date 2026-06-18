"""
Jolpica F1 API client. Base: https://api.jolpi.ca/ergast/f1/

Methods return raw MRData dicts; the transform layer shapes them into rows.
Multi-page endpoints use offset pagination against `MRData.total`.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from f1data.clients.base import BaseClient

__all__ = ["JolpicaClient"]


class JolpicaClient(BaseClient):
    JOLPICA_BASE = "https://api.jolpi.ca/ergast/f1"
    MAX_LIMIT = 100  # Jolpica's documented maximum page size

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(base_url=self.JOLPICA_BASE, **kwargs)

    def get_results(self, season: int, rnd: int) -> dict:
        # A race has <=33 drivers (22 main + up to 11 academy), so one page fits well.
        return self.get_json(f"/{season}/{rnd}/results.json", {"limit": self.MAX_LIMIT})

    def get_season_schedule(self, season: int) -> dict:
        return self.get_json(f"/{season}/races.json", {"limit": self.MAX_LIMIT})

    def _paginate(self, path: str) -> Iterator[dict]:
        offset = 0
        while True:
            page = self.get_json(
                path, {"limit": self.MAX_LIMIT, "offset": offset}
            )
            yield page
            mr = page.get("MRData", {})
            total = int(mr.get("total", 0))
            limit = int(mr.get("limit", self.MAX_LIMIT))
            offset += limit
            if offset >= total:
                break

    def get_season_results(self, season: int) -> Iterator[dict]:
        # One filtered query per page is far cheaper than one request per round.
        yield from self._paginate(f"/{season}/results.json")

    def get_qualifying(self, season: int, rnd: int) -> dict:
        return self.get_json(f"/{season}/{rnd}/qualifying.json", {"limit": self.MAX_LIMIT})

    def get_season_qualifying(self, season: int):
        yield from self._paginate(f"/{season}/qualifying.json")

    def get_sprint(self, season: int, rnd: int) -> dict:
        return self.get_json(f"/{season}/{rnd}/sprint.json", {"limit": self.MAX_LIMIT})

    def get_season_sprint(self, season: int):
        yield from self._paginate(f"/{season}/sprint.json")
