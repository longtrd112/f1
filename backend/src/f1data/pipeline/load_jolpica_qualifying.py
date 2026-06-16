from __future__ import annotations
import logging

import psycopg

import f1data.transform as tf
from f1data.load import upserts

__all__ = ["load_jolpica_qualifying_payload"]


def load_jolpica_qualifying_payload(
    cursor: psycopg.Cursor, jolpica_response: dict
) -> dict:
    logging.info(f"Loading Jolpica response")
    meta_by_round = {
        (m["season_year"], m["round"]): m
        for m in tf.get_race_meta_from_response(jolpica_response)
    }
    rows = tf.get_qualifying_from_response(jolpica_response)

    race_session_cache: dict[tuple[int, int], int] = {}
    n_quali = 0
    for r in rows:
        key = (r["season_year"], r["round"])
        if key not in race_session_cache:
            meta = meta_by_round[key]
            upserts.upsert_season(cursor, meta["season_year"])
            circuit_id = upserts.upsert_circuit(cursor, meta)
            race_id = upserts.upsert_race(
                cursor, {**meta, "circuit_id": circuit_id})
            # the key difference from results: session_type='qualifying'
            session_id = upserts.upsert_session(cursor, race_id, "qualifying")
            race_session_cache[key] = session_id
        session_id = race_session_cache[key]

        driver_id = upserts.upsert_driver(cursor, r["_driver"])
        constructor_id = upserts.upsert_constructor(cursor, r["_constructor"])

        upserts.upsert_qualifying(cursor, {
            **r,
            "session_id": session_id,
            "driver_id": driver_id,
            "constructor_id": constructor_id,
        })
        n_quali += 1

    return {"races": len(race_session_cache), "qualifying_results": n_quali}
