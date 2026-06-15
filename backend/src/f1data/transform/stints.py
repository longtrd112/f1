"""
OpenF1 stint json -> rows for the `stint` table.

Resolves driver_number -> driver_id via transform.identity.
Rows whose number can't be resolved are skipped
and counted, never errored — partial data beats a failed ingest.

Known upstream quirk (openf1 issue #89): a stint's lap_end can equal the next
stint's lap_start, double-counting a lap.
-> Store the raw values: any de-overlap is a presentation concern, not an ingestion one.
"""
from __future__ import annotations

import backend.src.f1data.transform.utils as utils


def stints_from_response(
    raw: list[dict],
    session_id: int,
    number_to_driver_id: dict[int, int],
) -> tuple[list[dict], int]:
    """Transform OpenF1 /stints rows into stint-table rows.

    Args:
        raw: list of OpenF1 stint dicts.
        session_id: our resolved session surrogate id (all rows belong to it).
        number_to_driver_id: {driver_number: driver_id} for the season.

    Returns:
        (rows, n_unresolved) — rows ready for upsert, plus a count of stints
        dropped because their driver_number had no mapping.
    """
    rows: list[dict] = []
    unresolved = 0
    for s in raw:
        number = utils.to_int(s.get("driver_number"))
        driver_id = number_to_driver_id.get(number) if number is not None else None
        if driver_id is None:
            unresolved += 1
            continue
        rows.append({
            "session_id": session_id,
            "driver_id": driver_id,
            "stint_number": utils.to_int(s.get("stint_number")),
            "compound": s.get("compound"),
            "lap_start": utils.to_int(s.get("lap_start")),
            "lap_end": utils.to_int(s.get("lap_end")),
            "tyre_age_at_start": utils.to_int(s.get("tyre_age_at_start")),
        })
    return rows, unresolved
