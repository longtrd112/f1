"""
Resolve a Jolpica race to an OpenF1 session.
  - Jolpica identifies a race by (season_year, round) and contains race_date.
  - OpenF1 identifies a session by session_key and contains
    date_start + year + country_name + session_name.
-> Match date as the most reliable join key between responses.
Note: OpenF1 only has data from 2023 onward; earlier races have no session_key.
"""
from __future__ import annotations
from datetime import datetime

import logging

__all__ = ["has_openf1_data", "get_resolved_session_key"]

OPENF1_FIRST_YEAR = 2023


def has_openf1_data(season_year: int) -> bool:
    """Skip pre-2023 seasons (no data exists)."""
    return season_year >= OPENF1_FIRST_YEAR


def parse_date(s: str | None) -> str | None:
    """Extract the 'YYYY-MM-DD' day from a date string."""
    if not s:
        return None
    for fmt in ["%Y-%m-%d", "%Y%m%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S%z"]:
        try:
            dt = datetime.strptime(s, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    logging.error(f"Cannot parse to any datetime formats: {s}")
    return None


def get_resolved_session_key(
    race_date: str | None,
    openf1_sessions: list[dict],
    *,
    session_name: str = "Race",
) -> int | None:
    """
    Return OpenF1 session_key matching a race by date.
    """
    target_day = parse_date(race_date)
    if target_day is None:
        return None

    # There can be multiple sessions in one day, e.g. FP1, FP2
    # -> use session_name to filter
    candidates = [
        s for s in openf1_sessions
        if s.get("session_name") == session_name
        and parse_date(s.get("date_start")) == target_day
    ]
    if len(candidates) == 1:
        return candidates[0].get("session_key")
    logging.warning(f"Not found unique session {session_name} in {race_date=}")
    return None
