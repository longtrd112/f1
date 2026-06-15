"""Jolpica result JSON -> rows for the `result` table.

Includes time parsing: '1:42.997' -> 102997 (integer milliseconds), because the
schema stores all durations as INT ms.
"""
from __future__ import annotations
# def parse_lap_time_ms(text: str) -> int | None: ...
# def results_from_race(raw: dict) -> list[dict]: ...
