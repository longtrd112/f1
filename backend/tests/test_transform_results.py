"""Tests for transform/results.py — pure, fast, no network or DB.

These are the highest-value tests: they pin down the millisecond parsing and the
row shape against a saved Jolpica fixture.
"""
from __future__ import annotations

import pytest


@pytest.mark.skip(reason="implemented in the transform step")
def test_parse_lap_time_ms() -> None:
    # from f1data.transform.results import parse_lap_time_ms
    # assert parse_lap_time_ms("1:42.997") == 102997
    ...
