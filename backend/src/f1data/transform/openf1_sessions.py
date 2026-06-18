"""
Resolve a Jolpica race to an OpenF1 session.
  - Jolpica identifies a race by (season_year, round) and contains race_date.
  - OpenF1 identifies a session by session_key and contains
    date_start + year + country_name + session_name.
-> Match date as the most reliable join key between responses.

Note: we only store the race_date (Sunday), while non-race sessions happen on other days of the same weekend.
So we match the OpenF1 session whose date_start falls within a few days of the race date, which uniquely picks
the right weekend (the year+session_name filter already narrows to one per round).

Note: OpenF1 only has data from 2023 onward; earlier races have no session_key.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

__all__ = ["has_openf1_data", "get_resolved_session_key"]

OPENF1_FIRST_YEAR = 2023
WEEKEND_WINDOW_DAYS = timedelta(days=4)


def has_openf1_data(season_year: int) -> bool:
    """Skip pre-2023 seasons (no data exists)."""
    return season_year >= OPENF1_FIRST_YEAR


def parse_date(s: str | None) -> datetime | None:
    """Parse a date string to a date-only datetime (time stripped)."""
    if not s:
        return None
    for fmt in ["%Y-%m-%d", "%Y%m%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S%z"]:
        try:
            dt = datetime.strptime(s, fmt)
            return datetime(dt.year, dt.month, dt.day)  # drop other fields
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
    Return OpenF1 session_key for the given session_name on the same race weekend as race_date.
    Matches within +/- WEEKEND_WINDOW_DAYS so that non-race sessions (held on other days of the weekend)
    resolved correctly.
    """
    target_day = parse_date(race_date)
    if target_day is None:
        return None

    matches = [
        s for s in openf1_sessions
        if s.get("session_name") == session_name
        and (start := parse_date(s.get("date_start"))) is not None
        and abs(start - target_day) <= WEEKEND_WINDOW_DAYS
    ]
    if len(matches) == 1:
        return matches[0].get("session_key")
    if len(matches) == 0:
        logging.error(f"No OpenF1 {session_name} session near {race_date}")
    else:
        logging.error(
            f"Found {len(matches)} {session_name} sessions near {race_date}, cannot resolve uniquely"
        )
    return None
