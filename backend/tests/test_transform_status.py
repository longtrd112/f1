"""Tests for transform/status.py — DNF/DSQ classification from labels."""
from __future__ import annotations

from backend.src.f1data.transform.status import classify_status


def test_finished_is_not_dnf():
    s = classify_status("Finished")
    assert s["is_dnf"] is False and s["is_dsq"] is False


def test_plus_laps_is_not_dnf():
    assert classify_status("+1 Lap")["is_dnf"] is False
    assert classify_status("+2 Laps")["is_dnf"] is False


def test_disqualified():
    s = classify_status("Disqualified")
    assert s["is_dsq"] is True and s["is_dnf"] is False


def test_mechanical_and_incident_are_dnf():
    for label in ("Engine", "Gearbox", "Accident", "Collision", "Retired", "Hydraulics"):
        assert classify_status(label)["is_dnf"] is True, label


def test_label_is_trimmed():
    assert classify_status("  Finished ")["label"] == "Finished"
