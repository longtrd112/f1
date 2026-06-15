"""
Orchestrate loading OpenF1 tyre stints for one session into the DB.

Sequence per session:
  1. Ensure the season's driver_number_map exists (build from OpenF1 /drivers
     matched to our Jolpica-loaded driver dimension), upsert it.
  2. transform stints, resolving driver_number -> driver_id via that map.
  3. upsert stints; backfill the openf1_session_key onto the session row.

Assumes the Jolpica results for the season are already loaded (so drivers and
the session row exist). Runs inside a caller-owned transaction.
"""
from __future__ import annotations

from typing import Any

from backend.src.f1data.load import upserts
from backend.src.f1data.transform.identity import build_number_map
from backend.src.f1data.transform.stints import stints_from_response


def _fetch_known_drivers(cur: Any) -> list[dict]:
    cur.execute("SELECT driver_id, code, given_name, family_name FROM driver")
    return [
        {"driver_id": r[0], "code": r[1], "given_name": r[2], "family_name": r[3]}
        for r in cur.fetchall()
    ]


def _fetch_number_map(cur: Any, season_year: int) -> dict[int, int]:
    cur.execute(
        "SELECT driver_number, driver_id FROM driver_number_map WHERE season_year = %s",
        (season_year,),
    )
    return {r[0]: r[1] for r in cur.fetchall()}


def load_stints_for_session(
    cur: Any,
    *,
    season_year: int,
    session_id: int,
    openf1_session_key: int,
    openf1_drivers: list[dict],
    openf1_stints: list[dict],
) -> dict:
    """Load one session's stints. Returns counts for logging."""
    # 1. identity map for the season
    known = _fetch_known_drivers(cur)
    map_rows = build_number_map(season_year, openf1_drivers, known)
    for row in map_rows:
        upserts.upsert_driver_number(cur, row)

    number_to_driver = _fetch_number_map(cur, season_year)

    # 2. transform + 3. load stints
    rows, unresolved = stints_from_response(
        openf1_stints, session_id, number_to_driver
    )
    for row in rows:
        upserts.upsert_stint(cur, row)

    upserts.set_session_openf1_key(cur, session_id, openf1_session_key)

    return {
        "mapped_drivers": len(map_rows),
        "stints": len(rows),
        "unresolved_stints": unresolved,
    }
