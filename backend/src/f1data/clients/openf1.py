"""
OpenF1 API client. Base: https://api.openf1.org/v1

Thin wrapper over BaseClient. Provides the endpoints we need for tyre/identity data:
 - sessions (to resolve session_key)
 - drivers (for the number -> driver map)
 - stints

Notes from the API's real behaviour:
  - No bulk download: everything is fetched per session_key.
  - Responses are json arrays (not wrapped like Jolpica's MRData),
    pagination machinery is unnecessary: one request returns the full list.
  - Free, no auth required for historical data (2023-present (not-live data)).
"""
from __future__ import annotations

from typing import Any

from backend.src.f1data.clients.base import BaseClient

OPENF1_BASE = "https://api.openf1.org/v1"


class OpenF1Client(BaseClient):
    def __init__(self, **kwargs: Any) -> None:
        super().__init__(base_url=OPENF1_BASE, **kwargs)

    def get_json_list(self, path: str, params: dict | None = None) -> list[dict]:
        result = self.get_json(path, params)
        if isinstance(result, list):
            return result
        # Corner case where the API wraps the response
        return result.get("data", []) if isinstance(result, dict) else []

    def get_sessions(
            self, *,
            year: int | None = None,
            country_name: str | None = None,
            session_name: str | None = None
    ) -> list[dict]:
        """
        Sessions (Race/Qualifying/...) filtered by any combination of year, country, session name.
        Used to resolve a (year, round/country) to a session_key.
        """
        params = {
            k: v for k, v in {
                "year": year, "country_name": country_name, "session_name": session_name,
            }.items() if v is not None
        }
        return self.get_json_list("/sessions", params)

    def get_drivers(self, session_key: int) -> list[dict]:
        """
        Drivers in a session. Each has driver_number plus name_acronym ('VER') to map with Jolpica's driver code."""
        return self.get_json_list("/drivers", {"session_key": session_key})

    def get_stints(self, session_key: int) -> list[dict]:
        """
        Tyre stints for a session: compound, lap_start, lap_end, stint_number, tyre_age_at_start, driver_number.
        """
        return self.get_json_list("/stints", {"session_key": session_key})
