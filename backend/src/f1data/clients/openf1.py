"""
OpenF1 API client. Base: https://api.openf1.org/v1

Everything is fetched per session_key (no bulk download).
Responses are plain json lists, so no pagination needed.
Free, no auth for historical data (2023-present, non-live).
"""
from __future__ import annotations

from typing import Any

from f1data.clients.base import BaseClient

__all__ = ["OpenF1Client"]


class OpenF1Client(BaseClient):
    OPENF1_BASE = "https://api.openf1.org/v1"

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(base_url=self.OPENF1_BASE, **kwargs)

    def get_json_list(self, path: str, params: dict | None = None) -> list[dict]:
        result = self.get_json(path, params)
        if isinstance(result, list):
            return result
        return result.get("data", []) if isinstance(result, dict) else []

    def get_sessions(
        self,
        *,
        year: int | None = None,
        country_name: str | None = None,
        session_name: str | None = None,
    ) -> list[dict]:
        params = {
            k: v for k, v in {
                "year": year, "country_name": country_name, "session_name": session_name,
            }.items() if v is not None
        }
        return self.get_json_list("/sessions", params)

    def get_drivers(self, session_key: int) -> list[dict]:
        return self.get_json_list("/drivers", {"session_key": session_key})

    def get_stints(self, session_key: int) -> list[dict]:
        return self.get_json_list("/stints", {"session_key": session_key})
