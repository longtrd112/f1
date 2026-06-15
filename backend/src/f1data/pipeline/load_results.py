"""
Orchestrate loading one Jolpica race-results payload into the DB.
Sequences: transform -> dimension upserts -> structure upserts -> fact upserts,
resolving natural keys to surrogate FKs along the way.
Runs inside one transaction owned by the caller (so a race loads all-or-nothing).
"""
from __future__ import annotations

from typing import Any

from backend.src.f1data.load import upserts
from backend.src.f1data.transform.results import race_meta_from_response, results_from_response
from backend.src.f1data.transform.status import classify_status


def load_results_payload(cur: Any, raw: dict, session_type: str = "race") -> dict:
    """Load every race in a result payload. Returns counts for logging."""
    meta_by_round = {
        (m["season_year"], m["round"]): m
        for m in race_meta_from_response(raw)
    }
    rows = results_from_response(raw)

    # Cache surrogate ids within this payload to avoid redundant upserts.
    status_cache: dict[str, int] = {}
    race_session_cache: dict[tuple[int, int], int] = {}

    n_results = 0
    for row in rows:
        key = (row["season_year"], row["round"])

        # --- structure: season -> race -> session (once per race) ---
        if key not in race_session_cache:
            meta = meta_by_round[key]
            upserts.upsert_season(cur, meta["season_year"])
            circuit_id = upserts.upsert_circuit(cur, meta)
            race_id = upserts.upsert_race(cur, {**meta, "circuit_id": circuit_id})
            session_id = upserts.upsert_session(cur, race_id, session_type)
            race_session_cache[key] = session_id
        session_id = race_session_cache[key]

        driver_id = upserts.upsert_driver(cur, row["_driver"])
        constructor_id = upserts.upsert_constructor(cur, row["_constructor"])

        label = row["status_label"]
        if label not in status_cache:
            status_cache[label] = upserts.upsert_status(cur, classify_status(label))
        status_id = status_cache[label]

        upserts.upsert_result(cur, {
            **row,
            "session_id": session_id,
            "driver_id": driver_id,
            "constructor_id": constructor_id,
            "status_id": status_id,
        })
        n_results += 1

    return {"races": len(race_session_cache), "results": n_results}
