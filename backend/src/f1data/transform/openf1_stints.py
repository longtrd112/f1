"""
OpenF1 stint json -> rows for the `stint` table.

Driver number is resolved to driver_id via transform.identity; rows with no
mapping are counted (`unresolved`) and skipped rather than erroring.

Known upstream quirk (openf1 issue #89): a stint's lap_end can equal the next
stint's lap_start, double-counting a lap.
We store the raw values; any de-overlap is a presentation concern.
"""
from __future__ import annotations

import logging

import f1data.transform.utils as utils

__all__ = ["get_stints_from_response"]


def get_stints_from_response(
    openf1_response: list[dict],
    jolpica_session_id: int,
    driver_number_to_id: dict[int, int],
) -> tuple[list[dict], int]:
    """Returns (rows, unresolved_count)."""
    logging.info("Extracting stints")
    rows: list[dict] = []
    unresolved = 0
    for stint in openf1_response:
        driver_number = utils.to_int(stint.get("driver_number"))
        driver_id = driver_number_to_id.get(
            driver_number) if driver_number is not None else None
        if driver_id is None:
            unresolved += 1
            continue
        rows.append({
            "session_id": jolpica_session_id,
            "driver_id": driver_id,
            "stint_number": utils.to_int(stint.get("stint_number")),
            "compound": stint.get("compound"),
            "lap_start": utils.to_int(stint.get("lap_start")),
            "lap_end": utils.to_int(stint.get("lap_end")),
            "tyre_age_at_start": utils.to_int(stint.get("tyre_age_at_start")),
        })
    return rows, unresolved
