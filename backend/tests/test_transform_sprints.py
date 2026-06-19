from __future__ import annotations

import json
from pathlib import Path


from f1data.transform.jolpica_results import (
    get_race_meta_from_response,
    get_sprint_results_from_response,
)


FIXTURE = Path(__file__).parent / "fixtures" / "jolpica_sprint_2024_5.json"


def _sprint_payload() -> dict:
    return json.loads(FIXTURE.read_text())


def test_sprint_row_count_and_winner():
    rows = get_sprint_results_from_response(_sprint_payload())
    assert len(rows) == 2
    winner = rows[0]
    assert winner["position"] == 1
    assert winner["points"] == 8.0
    assert winner["status_label"] == "Finished"
    assert winner["fl_time_ms"] == 91123  # 1:31.123 parsed to ms
    assert winner["_driver"]["driver_ref"] == "max_verstappen"
    assert winner["_constructor"]["constructor_ref"] == "red_bull"


def test_sprint_dnf_has_no_fastest_lap():
    rows = get_sprint_results_from_response(_sprint_payload())
    dnf = rows[1]
    assert dnf["position_text"] == "R"
    assert dnf["status_label"] == "Collision"
    assert dnf["fl_time_ms"] is None
    assert dnf["fl_rank"] is None


def test_sprint_meta_shares_race_meta():
    # the race-meta extractor works on a sprint payload too (same Races nesting)
    meta = get_race_meta_from_response(_sprint_payload())
    assert len(meta) == 1
    assert meta[0]["round"] == 5
    assert meta[0]["circuit_ref"] == "miami"
    assert meta[0]["name"] == "Miami Grand Prix"


def test_sprint_reads_sprint_key_not_results():
    # a payload with Results but no SprintResults must yield nothing for sprint
    payload = _sprint_payload()
    payload["MRData"]["RaceTable"]["Races"][0]["Results"] = (
        payload["MRData"]["RaceTable"]["Races"][0].pop("SprintResults")
    )
    rows = get_sprint_results_from_response(payload)
    assert rows == []
