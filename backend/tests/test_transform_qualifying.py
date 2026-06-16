"""Tests for transform/qualifying.py — Q1/Q2/Q3 parsing and optional segments."""
from __future__ import annotations

import json
from pathlib import Path

from f1data.transform.jolpica_qualifying import get_qualifying_from_response

FIXTURE = Path(__file__).parent / "fixtures" / "jolpica_qualifying_2024_1.json"


def _load() -> dict:
    return json.loads(FIXTURE.read_text())


def test_row_count_and_pole() -> None:
    rows = get_qualifying_from_response(_load())
    assert len(rows) == 3
    pole = rows[0]
    assert pole["driver_ref"] == "max_verstappen"
    assert pole["position"] == 1
    assert pole["q1_time_ms"] == 89999
    assert pole["q2_time_ms"] == 89374
    assert pole["q3_time_ms"] == 89179


def test_q1_knockout_has_no_q2_q3() -> None:
    rows = get_qualifying_from_response(_load())
    mag = rows[2]
    assert mag["driver_ref"] == "kevin_magnussen"
    assert mag["q1_time_ms"] == 91520
    assert mag["q2_time_ms"] is None
    assert mag["q3_time_ms"] is None


def test_carries_dimension_detail() -> None:
    rows = get_qualifying_from_response(_load())
    assert rows[0]["_constructor"]["constructor_ref"] == "red_bull"
    assert rows[1]["_driver"]["code"] == "LEC"
