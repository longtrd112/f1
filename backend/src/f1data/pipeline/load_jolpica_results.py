"""
Load one Jolpica race-results payload into the DB.
Order: transform -> dimension upserts -> structure upserts -> fact upserts,
resolving natural keys to surrogate FKs along the way.
Runs inside one caller-owned transaction (race loads all-or-nothing).
"""
from __future__ import annotations

import logging

from sqlmodel import Session

import f1data.transform as tf
from f1data.load import upserts

__all__ = ["load_jolpica_results_payload"]


def load_jolpica_results_payload(
    session: Session, jolpica_response: dict, session_type: str = "race"
) -> dict:
    """Load every race in a payload. Returns {races, results} counts."""
    logging.info(f"Loading Jolpica response, {session_type=}")
    meta_by_round = {
        (m["season_year"], m["round"]): m
        for m in tf.get_race_meta_from_response(jolpica_response)
    }
    rows = tf.get_race_results_from_response(jolpica_response)

    # Cache surrogate ids within this payload to avoid redundant upserts.
    status_cache: dict[str, int] = {}
    race_session_cache: dict[tuple[int, int], int] = {}

    n_results = 0
    for row in rows:
        key = (row["season_year"], row["round"])

        if key not in race_session_cache:
            meta = meta_by_round[key]
            upserts.upsert_season(session, meta["season_year"])
            circuit_id = upserts.upsert_circuit(session, meta)
            race_id = upserts.upsert_race(
                session, {**meta, "circuit_id": circuit_id}
            )
            session_id = upserts.upsert_session(session, race_id, session_type)
            race_session_cache[key] = session_id
        session_id = race_session_cache[key]

        driver_id = upserts.upsert_driver(session, row["_driver"])
        constructor_id = upserts.upsert_constructor(
            session, row["_constructor"]
        )

        label = row["status_label"]
        if label not in status_cache:
            status_cache[label] = upserts.upsert_status(
                session, tf.classify_status(label)
            )
        status_id = status_cache[label]

        upserts.upsert_result(
            session, row,
            session_id=session_id, driver_id=driver_id, constructor_id=constructor_id, status_id=status_id
        )
        n_results += 1

    return {"races": len(race_session_cache), "results": n_results}
