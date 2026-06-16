from __future__ import annotations

import json
from pathlib import Path

import pytest

from f1data.transform.jolpica_results import (
    get_race_meta_from_response,
    get_race_results_from_response,
)
from f1data.transform.utils import parse_lap_time_ms

FIXTURE = Path(__file__).parent / "fixtures" / "jolpica_results_2021_9.json"


@pytest.fixture(scope="session")
def sample_result():
    return json.loads(FIXTURE.read_text())


# --- time parser -----------------------------------------------------------

def test_parse_minutes_seconds_millis() -> None:
    assert parse_lap_time_ms("1:06.200") == 66200


def test_parse_seconds_only() -> None:
    assert parse_lap_time_ms("58.372") == 58372


def test_parse_pads_short_fraction() -> None:
    assert parse_lap_time_ms("1:06.2") == 66200   # ".2" -> 200 ms


def test_parse_none_and_garbage() -> None:
    assert parse_lap_time_ms(None) is None
    assert parse_lap_time_ms("") is None
    assert parse_lap_time_ms("+17.973") is None   # gap, not a lap time
    assert parse_lap_time_ms("DNF") is None


# --- race meta -------------------------------------------------------------

def test_race_meta(sample_result) -> None:
    races = get_race_meta_from_response(sample_result)
    assert len(races) == 1
    r = races[0]
    assert r["season_year"] == 2021
    assert r["round"] == 9
    assert r["name"] == "Austrian Grand Prix"
    assert r["circuit_ref"] == "red_bull_ring"
    assert r["circuit_country"] == "Austria"
    assert abs(r["circuit_lat"] - 47.2197) < 1e-6


# --- results ---------------------------------------------------------------

def test_results_count_and_winner(sample_result) -> None:
    rows = get_race_results_from_response(sample_result)
    assert len(rows) == 3
    win = rows[0]
    assert win["driver_ref"] == "max_verstappen"
    assert win["position"] == 1
    assert win["points"] == 26.0
    assert win["status_label"] == "Finished"
    assert win["fl_rank"] == 1
    assert win["fl_time_ms"] == 66200          # parsed from "1:06.200"
    assert win["_constructor"]["constructor_ref"] == "red_bull"


def test_dnf_row_has_no_optional_fields(sample_result) -> None:
    rows = get_race_results_from_response(sample_result)
    dnf = rows[2]                               # Ricciardo, Accident
    assert dnf["driver_ref"] == "ricciardo"
    assert dnf["position_text"] == "R"
    assert dnf["status_label"] == "Accident"
    assert dnf["laps"] == 0
    # no FastestLap / Time in source -> all None, no crash
    assert dnf["fl_rank"] is None
    assert dnf["fl_time_ms"] is None
    assert dnf["fl_speed_kph"] is None
