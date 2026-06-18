"""Tests for transform/sessions.py — the Jolpica<->OpenF1 session resolver."""
from __future__ import annotations

from f1data.transform.openf1_sessions import (
    get_resolved_session_key,
    has_openf1_data,
)

SESSIONS = [
    {"session_key": 9100, "session_name": "Practice 1",
        "date_start": "2024-07-26T11:30:00+00:00"},
    {"session_key": 9105, "session_name": "Qualifying",
        "date_start": "2024-07-27T14:00:00+00:00"},
    {"session_key": 9110, "session_name": "Race",
        "date_start": "2024-07-28T13:00:00+00:00"},
]


def test_matches_race_by_date() -> None:
    assert get_resolved_session_key("2024-07-28", SESSIONS) == 9110


def test_no_match_wrong_date() -> None:
    assert get_resolved_session_key("2024-08-15", SESSIONS) is None


def test_no_match_missing_date() -> None:
    assert get_resolved_session_key(None, SESSIONS) is None


def test_picks_correct_session_name() -> None:
    # asking for Qualifying on its date returns the quali key, not the race
    assert get_resolved_session_key(
        "2024-07-27", SESSIONS, session_name="Qualifying") == 9105


def test_ambiguous_returns_none() -> None:
    dupes = [
        {"session_key": 1, "session_name": "Race",
            "date_start": "2024-07-28T13:00:00+00:00"},
        {"session_key": 2, "session_name": "Race",
            "date_start": "2024-07-28T16:00:00+00:00"},
    ]
    assert get_resolved_session_key("2024-07-28", dupes) is None


def test_openf1_year_guard() -> None:
    assert has_openf1_data(2022) is False
    assert has_openf1_data(2023) is True
    assert has_openf1_data(2024) is True
