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

import psycopg

import f1data.transform as tf
from f1data.load import upserts

__all__ = ["load_openf1_stints_for_session"]


def load_openf1_stints_for_session(
    cursor: psycopg.Cursor,
    *,
    season_year: int,
    jolpica_session_id: int,
    openf1_session_key: int,
    openf1_drivers: list[dict],
    openf1_stints: list[dict],
) -> dict:
    """Returns {mapped_drivers, stints, unresolved_stints} counts."""
    jolpica_drivers = _fetch_known_jolpica_drivers(cursor)
    map_rows = tf.build_driver_number_map(
        season_year, openf1_drivers, jolpica_drivers
    )
    for row in map_rows:
        upserts.upsert_driver_number(cursor, row)

    driver_number_to_id = _fetch_driver_number_to_id(cursor, season_year)

    rows, unresolved = tf.get_stints_from_response(
        openf1_stints, jolpica_session_id, driver_number_to_id
    )
    for row in rows:
        upserts.upsert_stint(cursor, row)

    upserts.set_session_openf1_key(
        cursor, jolpica_session_id, openf1_session_key)

    return {
        "mapped_drivers": len(map_rows),
        "stints": len(rows),
        "unresolved_stints": unresolved,
    }


def _fetch_known_jolpica_drivers(cursor: psycopg.Cursor) -> list[dict]:
    # Driver data loaded from Jolpica
    logging.info("> Fetching 'driver'")
    cursor.execute(
        "SELECT driver_id, code, given_name, family_name FROM driver"
    )
    return [
        {"driver_id": r[0], "code": r[1],
            "given_name": r[2], "family_name": r[3]}
        for r in cursor.fetchall()
    ]


def _fetch_driver_number_to_id(cursor: psycopg.Cursor, season_year: int) -> dict[int, int]:
    logging.info("> Fetching 'driver_number_map'")
    cursor.execute(
        "SELECT driver_number, driver_id FROM driver_number_map WHERE season_year = %s",
        (season_year,),
    )
    return {r[0]: r[1] for r in cursor.fetchall()}
