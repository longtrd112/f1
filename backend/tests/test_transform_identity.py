"""Tests for transform/identity.py — the OpenF1<->our-driver reconciliation."""
from __future__ import annotations

from f1data.transform.identity import build_driver_number_map

KNOWN = [
    {"driver_id": 1, "code": "VER", "given_name": "Max", "family_name": "Verstappen"},
    {"driver_id": 2, "code": "BOT", "given_name": "Valtteri", "family_name": "Bottas"},
    {"driver_id": 3, "code": None, "given_name": "Daniel", "family_name": "Ricciardo"},
]


def test_matches_on_code() -> None:
    openf1 = [{
        "driver_number": 33, "name_acronym": "VER",
        "first_name": "Max", "last_name": "Verstappen"
    }]
    rows = build_driver_number_map(2021, openf1, KNOWN)
    assert rows == [{"season_year": 2021, "driver_number": 33, "driver_id": 1}]


def test_falls_back_to_name_when_code_missing() -> None:
    # our Ricciardo has no code; OpenF1 driver must match on first+last name
    openf1 = [{
        "driver_number": 3, "name_acronym": "",
        "first_name": "Daniel", "last_name": "Ricciardo"
    }]
    rows = build_driver_number_map(2021, openf1, KNOWN)
    assert rows == [{"season_year": 2021, "driver_number": 3, "driver_id": 3}]


def test_unmatchable_driver_is_skipped() -> None:
    openf1 = [{
        "driver_number": 99, "name_acronym": "XXX",
        "first_name": "Nobody", "last_name": "Unknown"
    }]
    assert build_driver_number_map(2021, openf1, KNOWN) == []


def test_deduplicates_repeated_numbers() -> None:
    openf1 = [
        {
            "driver_number": 33, "name_acronym": "VER",
            "first_name": "Max", "last_name": "Verstappen"
        },
        {
            "driver_number": 33, "name_acronym": "VER",
            "first_name": "Max", "last_name": "Verstappen"
        }
    ]
    rows = build_driver_number_map(2021, openf1, KNOWN)
    assert len(rows) == 1
