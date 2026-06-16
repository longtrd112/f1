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

from sqlmodel import Session, select

import f1data.transform as tf
from f1data.clients.openf1 import OpenF1Client
from f1data.models import tables
from f1data.pipeline.load_openf1_stints import load_openf1_stints_for_session

__all__ = ["ingest_tyres_for_race", "ingest_tyres_for_season"]


def ingest_tyres_for_race(
    session: Session,
    client: OpenF1Client,
    season_year: int,
    rnd: int,
) -> dict:
    """Returns a status dict: either {'skipped': reason} or load counts."""
    logging.info(f"Ingesting tyres for Season {season_year} Round {rnd}")

    if not tf.has_openf1_data(season_year):
        return {"skipped": f"OpenF1 has no data before 2023 (got {season_year})"}

    race = _lookup_race(session, season_year, rnd)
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
    session_key = tf.get_resolved_session_key(
        race_date_str, sessions, session_name="Race"
    )
    if session_key is None:
        return {"skipped": f"Not found OpenF1 Race in {race_date_str}"}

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
) -> dict:
    logging.info(f"Ingesting tyres for Season {season_year}")
    rounds = get_upserted_rounds_in_season(session, season_year=season_year)
    if not rounds:
        err_msg = f"Not found any races for {season_year} in db"
        logging.error(err_msg)
        return {"skipped": err_msg}

    season_stats = {}
    for rnd in rounds:
        rnd_stats = ingest_tyres_for_race(session, client, season_year, rnd)
        if (skipped_reason := rnd_stats.get("skipped")) is not None:
            season_stats.setdefault("skipped", {})[
                f"Round {rnd}"] = skipped_reason
        else:
            for k, v in rnd_stats.items():
                if k != "session_key":
                    season_stats[k] = season_stats.get(k, 0) + v
    return season_stats


def _lookup_race(session: Session, season_year: int, rnd: int) -> dict | None:
    statement = (
        select(tables.Race.race_id, tables.Race.race_date, tables.Session.session_id)
        .join(tables.Session, tables.Session.race_id == tables.Race.race_id)
        .where(
            tables.Session.session_type == "race",
            tables.Race.season_year == season_year,
            tables.Race.round == rnd,
        )
    )
    row = session.exec(statement).first()
    if row is None:
        logging.warning(
            f"Not found Race Season {season_year} Round {rnd} in db"
        )
        return None
    race_id, race_date, session_id = row
    return {"race_id": race_id, "race_date": race_date, "session_id": session_id}


def get_upserted_rounds_in_season(session: Session, season_year: int) -> list[int]:
    """Get list of upserted Jolpica race rounds in a season"""
    statement = (
        select(tables.Race.round)
        .join(tables.Session, tables.Session.race_id == tables.Race.race_id)
        .where(
            tables.Session.session_type == "race",
            tables.Race.season_year == season_year,
        )
        .order_by(tables.Race.round)
    )
    return list(session.exec(statement).all())
