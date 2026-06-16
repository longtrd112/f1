"""
Load and ingest OpenF1 tyre data for one already-loaded-from-Jolpica race.
  1. look up our race + session_id by (season_year, round)
  2. resolve the OpenF1 session_key by matching race_date
  3. fetch OpenF1 /drivers and /stints for that session_key
  4. load via load_stints_for_session (builds identity map + upserts stints)

Skips pre-2023 seasons or no `session_key` match is found.
"""
from __future__ import annotations

import logging

import psycopg

from f1data.clients.openf1 import OpenF1Client
from f1data.pipeline.load_stints import load_stints_for_session
from f1data.transform.sessions import has_openf1_data, resolve_session_key


def _lookup_race(cursor: psycopg.Cursor, season_year: int, rnd: int) -> dict | None:
    cursor.execute(
        """
        SELECT ra.race_id, ra.race_date, s.session_id
        FROM race ra
        JOIN session s ON s.race_id = ra.race_id AND s.session_type = 'race'
        WHERE ra.season_year = %s AND ra.round = %s
        """,
        (season_year, rnd),
    )
    row = cursor.fetchone()
    if row is None:
        logging.warning(
            f"Not found Race Season {season_year} Round {rnd} in db"
        )
        return None
    return {"race_id": row[0], "race_date": row[1], "session_id": row[2]}


def ingest_tyres_for_race(
    cursor: psycopg.Cursor,
    client: OpenF1Client,
    season_year: int,
    rnd: int,
) -> dict:
    """Returns a status dict: either {'skipped': reason} or load counts."""
    if not has_openf1_data(season_year):
        return {"skipped": f"OpenF1 has no data before 2023 (got {season_year})"}

    race = _lookup_race(cursor, season_year, rnd)
    if race is None:
        return {
            "skipped": f"Race Season {season_year} Round {rnd} not loaded yet, "
            "need to ingest Jolpica results first."
        }

    # race_date may be a schema date object, normalise to ISO string
    race_date = race["race_date"]
    race_date_str = race_date.isoformat() if hasattr(
        race_date, "isoformat") else str(race_date)

    sessions = client.get_sessions(year=season_year, session_name="Race")
    session_key = resolve_session_key(
        race_date_str, sessions, session_name="Race"
    )
    if session_key is None:
        return {"skipped": f"Not found OpenF1 Race in {race_date_str}"}

    drivers = client.get_drivers(session_key)
    stints = client.get_stints(session_key)

    stats = load_stints_for_session(
        cursor,
        season_year=season_year,
        session_id=race["session_id"],
        openf1_session_key=session_key,
        openf1_drivers=drivers,
        openf1_stints=stints,
    )
    stats["session_key"] = session_key
    return stats
