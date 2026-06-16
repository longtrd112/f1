"""
Load one Jolpica race-results payload into the DB.
Order: transform -> dimension upserts -> structure upserts -> fact upserts,
resolving natural keys to surrogate FKs along the way.
Runs inside one caller-owned transaction (race loads all-or-nothing).
"""
from __future__ import annotations

import logging

import psycopg

from f1data.load import upserts
from f1data.transform.results import race_meta_from_response, results_from_response
from f1data.transform.status import classify_status


def load_results_payload(
    cursor: psycopg.Cursor, jolpica_response: dict, session_type: str = "race"
) -> dict:
    """Load every race in a payload. Returns {races, results} counts."""
    logging.info(f"Loading Jolpica response, {session_type=}")
    meta_by_round = {
        (m["season_year"], m["round"]): m
        for m in race_meta_from_response(jolpica_response)
    }
    rows = results_from_response(jolpica_response)

    # Cache surrogate ids within this payload to avoid redundant upserts.
    status_cache: dict[str, int] = {}
    race_session_cache: dict[tuple[int, int], int] = {}

    n_results = 0
    for row in rows:
        key = (row["season_year"], row["round"])

        if key not in race_session_cache:
            meta = meta_by_round[key]
            upserts.upsert_season(cursor, meta["season_year"])
            circuit_id = upserts.upsert_circuit(cursor, meta)
            race_id = upserts.upsert_race(
                cursor, {**meta, "circuit_id": circuit_id}
            )
            session_id = upserts.upsert_session(cursor, race_id, session_type)
            race_session_cache[key] = session_id
        session_id = race_session_cache[key]

        driver_id = upserts.upsert_driver(cursor, row["_driver"])
        constructor_id = upserts.upsert_constructor(
            cursor, row["_constructor"]
        )

        label = row["status_label"]
        if label not in status_cache:
            status_cache[label] = upserts.upsert_status(
                cursor, classify_status(label)
            )
        status_id = status_cache[label]

        upserts.upsert_result(cursor, {
            **row,
            "session_id": session_id,
            "driver_id": driver_id,
            "constructor_id": constructor_id,
            "status_id": status_id,
        })
        n_results += 1

    return {"races": len(race_session_cache), "results": n_results}
