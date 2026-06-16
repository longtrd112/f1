"""Tests for transform/stints.py — driver_number resolution + raw fidelity."""
from __future__ import annotations

from f1data.transform.openf1_stints import get_stints_from_response

RAW = [
    {"compound": "MEDIUM", "driver_number": 33, "lap_start": 1, "lap_end": 30,
     "stint_number": 1, "tyre_age_at_start": 0},
    {"compound": "HARD", "driver_number": 33, "lap_start": 31, "lap_end": 71,
     "stint_number": 2, "tyre_age_at_start": 0},
    {"compound": "MEDIUM", "driver_number": 99, "lap_start": 1, "lap_end": 5,
     "stint_number": 1, "tyre_age_at_start": 0},  # unmapped
]
MAP = {33: 1}  # only number 33 maps (to driver_id 1)


def test_resolves_and_counts_unresolved() -> None:
    rows, unresolved = get_stints_from_response(
        RAW, jolpica_session_id=10, driver_number_to_id=MAP)
    assert len(rows) == 2
    assert unresolved == 1
    assert all(r["session_id"] == 10 and r["driver_id"] == 1 for r in rows)


def test_preserves_raw_lap_values() -> None:
    rows, _ = get_stints_from_response(
        RAW, jolpica_session_id=10, driver_number_to_id=MAP)
    first = rows[0]
    assert first["compound"] == "MEDIUM"
    assert first["lap_start"] == 1 and first["lap_end"] == 30
    assert first["stint_number"] == 1
