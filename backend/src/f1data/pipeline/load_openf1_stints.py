"""
Load OpenF1 tyre stints for one session into the DB.

Steps:
  1. Build/upsert the season's driver_number_map
     (OpenF1 /drivers matched Jolpica-loaded driver dimension).
  2. Transform stints, resolving driver_number -> driver_id.
  3. Upsert stints; backfill openf1_session_key onto the session row.

Assumes Jolpica results for the season are already loaded.
Runs inside a caller-owned transaction.
"""
from __future__ import annotations

import logging

from sqlmodel import Session, select

import f1data.transform as tf
from f1data.load import upserts
from f1data.models import tables

__all__ = ["load_openf1_stints_for_session"]


def load_openf1_stints_for_session(
    session: Session,
    *,
    season_year: int,
    jolpica_session_id: int,
    openf1_session_key: int,
    openf1_drivers: list[dict],
    openf1_stints: list[dict],
) -> dict:
    """Returns {mapped_drivers, stints, unresolved_stints} counts."""
    jolpica_drivers = _fetch_known_jolpica_drivers(session)
    map_rows = tf.build_driver_number_map(
        season_year, openf1_drivers, jolpica_drivers
    )
    for row in map_rows:
        upserts.upsert_driver_number(session, row)

    driver_number_to_id = _fetch_driver_number_to_id(session, season_year)

    rows, unresolved = tf.get_stints_from_response(
        openf1_stints, jolpica_session_id, driver_number_to_id
    )
    for row in rows:
        upserts.upsert_stint(session, row)

    # capture per-season team colours from the same OpenF1 drivers payload
    driver_id_to_constructor_id = _fetch_driver_constructor_map(
        session, season_year
    )
    colour_rows = tf.build_constructor_colours(
        season_year, openf1_drivers, driver_number_to_id,
        driver_id_to_constructor_id,
    )
    for colour_row in colour_rows:
        upserts.upsert_constructor_colour(session, colour_row)

    upserts.set_session_openf1_key(session, jolpica_session_id, openf1_session_key)

    return {
        "mapped_drivers": len(map_rows),
        "stints": len(rows),
        "unresolved_stints": unresolved,
        "constructor_colours": len(colour_rows),
    }


def _fetch_known_jolpica_drivers(session: Session) -> list[dict]:
    # Driver data loaded from Jolpica. Use the ORM select over the Driver table.
    logging.info("> Fetching 'driver'")
    drivers = session.exec(select(tables.Driver)).all()
    return [
        {
            "driver_id": d.driver_id, "code": d.code,
            "given_name": d.given_name, "family_name": d.family_name
        }
        for d in drivers
    ]


def _fetch_driver_number_to_id(session: Session, season_year: int) -> dict[int, int]:
    logging.info("> Fetching 'driver_number_map'")
    statement = select(
        tables.DriverNumberMap.driver_number, tables.DriverNumberMap.driver_id
    ).where(tables.DriverNumberMap.season_year == season_year)
    return {number: driver_id for number, driver_id in session.exec(statement).all()}


def _fetch_driver_constructor_map(
    session: Session, season_year: int
) -> dict[int, int]:
    """
    driver_id -> constructor_id for a season, from race results.
    A driver maps to the constructor they raced for. If a driver changed teams mid-season (rare),
    the last result row wins; colour is cosmetic so this is acceptable.
    """
    statement = (
        select(tables.Result.driver_id, tables.Result.constructor_id)
        .join(tables.Session, tables.Session.session_id == tables.Result.session_id)
        .join(tables.Race, tables.Race.race_id == tables.Session.race_id)
        .where(
            tables.Race.season_year == season_year,
            tables.Session.session_type == "race",
        )
    )
    return {
        driver_id: constructor_id
        for driver_id, constructor_id in session.exec(statement)
    }
