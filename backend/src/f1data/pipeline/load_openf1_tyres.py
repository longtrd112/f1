"""
Load and ingest OpenF1 tyre data for one already-loaded-from-Jolpica session.
  1. look up our race + session_id by (season_year, round, session_type)
  2. resolve the OpenF1 session_key by matching race_date + session name
  3. fetch OpenF1 /drivers and /stints for that session_key
  4. load via load_stints_for_session (builds identity map + upserts stints)

Works for any session type we store (race, qualifying, ...).
Skips pre-2023 seasons or when no matching OpenF1 session_key is found.
"""
from __future__ import annotations

import logging

from sqlmodel import Session, select

import f1data.transform as tf
from f1data.clients.openf1 import OpenF1Client
from f1data.models import tables
from f1data.pipeline.load_openf1_stints import load_openf1_stints_for_session

__all__ = ["ingest_tyres_for_session", "ingest_tyres_for_season"]

# Map DB `session_type` to OpenF1's `session_name`
OPENF1_SESSION_NAME: dict[str, str] = {
    "race": "Race",
    "qualifying": "Qualifying",
    "sprint": "Sprint",
    "sprint_qualifying": "Sprint Qualifying",
    "fp1": "Practice 1",
    "fp2": "Practice 2",
    "fp3": "Practice 3",
}


def ingest_tyres_for_session(
    session: Session,
    client: OpenF1Client,
    season_year: int,
    rnd: int,
    session_type: str,
) -> dict:
    """
    Ingest tyre stints for one session of a race.
    `session_type` is our stored value ('race', 'qualifying', ...);
    it is mapped to the OpenF1 session name for resolution.
    Returns a status dict: either {'skipped': reason} or load counts.
    """
    logging.info(f"Ingesting tyres for Season {season_year} Round {rnd} ({session_type})")

    if not tf.has_openf1_data(season_year):
        return {"skipped": f"OpenF1 has no data before 2023 (got {season_year})"}

    openf1_session_name = OPENF1_SESSION_NAME.get(session_type)
    if openf1_session_name is None:
        return {"skipped": f"No OpenF1 session-name mapping for '{session_type}'"}

    race = _lookup_session(session, season_year, rnd, session_type)
    if race is None:
        return {
            "skipped": f"{session_type} Season {season_year} Round {rnd} not loaded yet; "
                       f"ingest the Jolpica session first."
        }

    # race_date may be a schema date object, normalise to ISO string
    race_date = race["race_date"]
    race_date_str = race_date.isoformat() if hasattr(
        race_date, "isoformat") else str(race_date)

    sessions = client.get_sessions(
        year=season_year, session_name=openf1_session_name
    )
    session_key = tf.get_resolved_session_key(
        race_date_str, sessions, session_name=openf1_session_name
    )
    if session_key is None:
        return {"skipped": f"Not found OpenF1 {openf1_session_name} in {race_date_str}"}

    drivers = client.get_drivers(session_key)
    stints = client.get_stints(session_key)

    stats = load_openf1_stints_for_session(
        session,
        season_year=season_year,
        jolpica_session_id=race["session_id"],
        openf1_session_key=session_key,
        openf1_drivers=drivers,
        openf1_stints=stints,
    )
    stats["session_key"] = session_key
    return stats


def ingest_tyres_for_season(
    session: Session,
    client: OpenF1Client,
    season_year: int,
    session_type,
) -> dict:
    logging.info(f"Ingesting tyres for Season {season_year} ({session_type})")
    rounds = get_upserted_rounds_in_season(
        session, season_year=season_year, session_type=session_type
    )
    if not rounds:
        err_msg = f"Not found any {session_type} sessions for {season_year} in db"
        logging.error(err_msg)
        return {"skipped": err_msg}

    season_stats = {}
    for rnd in rounds:
        stats = ingest_tyres_for_session(session, client, season_year, rnd, session_type)
        if (skipped_reason := stats.get("skipped")) is not None:
            season_stats.setdefault("skipped", {})[
                f"Round {rnd}"] = skipped_reason
        else:
            for k, v in stats.items():
                if k != "session_key":
                    season_stats[k] = season_stats.get(k, 0) + v
    return season_stats


def _lookup_session(
    session: Session, season_year: int, rnd: int, session_type: str
) -> dict | None:
    statement = (
        select(tables.Race.race_id, tables.Race.race_date, tables.Session.session_id)
        .join(tables.Session, tables.Session.race_id == tables.Race.race_id)
        .where(
            tables.Session.session_type == session_type,
            tables.Race.season_year == season_year,
            tables.Race.round == rnd,
        )
    )
    row = session.exec(statement).first()
    if row is None:
        logging.warning(f"Not found {session_type} Season {season_year} Round {rnd} in db")
        return None
    race_id, race_date, session_id = row
    return {"race_id": race_id, "race_date": race_date, "session_id": session_id}


def get_upserted_rounds_in_season(
    session: Session, season_year: int, session_type: str
) -> list[int]:
    """Get list of upserted Jolpica rounds in a season for a session type."""
    statement = (
        select(tables.Race.round)
        .join(tables.Session, tables.Session.race_id == tables.Race.race_id)
        .where(
            tables.Session.session_type == session_type,
            tables.Race.season_year == season_year,
        )
        .order_by(tables.Race.round)
    )
    return list(session.exec(statement).all())
