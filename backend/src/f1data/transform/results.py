"""
Jolpica race-results JSON -> schema-shaped row dicts.

Reference response shape: https://github.com/jolpica/jolpica-f1
  Results[j] has: number, position, positionText, points (always present),
  Driver, Constructor, grid, laps, status, Time{millis,time}, FastestLap{...}.
  Time and FastestLap are ABSENT for retirements — handle as optional.
"""
from __future__ import annotations

import re
from typing import Any

__all__ = ["race_meta_from_response", "results_from_response"]

# ---------------------------------------------------------------------------
# Time parsing
# ---------------------------------------------------------------------------
# Jolpica gives the race total as ready-made millis, but FastestLap.Time only
# has formatted text like "1:06.200" (m:ss.fff) or occasionally "58.372" (ss.fff).
# The schema stores every duration as integer milliseconds, so we parse it here.

_LAP_RE = re.compile(r"^(?:(\d+):)?(\d{1,2})\.(\d{1,3})$")


def parse_lap_time_ms(text: str | None) -> int | None:
    """
    Returns None rather than raising on unparseable input, because upstream
    data is occasionally missing or malformed and one bad row.
    >>> parse_lap_time_ms('1:06.200')
    66200
    >>> parse_lap_time_ms('58.372')
    58372
    >>> parse_lap_time_ms(None)
    """
    if not text:
        return None
    m = _LAP_RE.match(text.strip())
    if not m:
        return None
    minutes = int(m.group(1)) if m.group(1) else 0
    seconds = int(m.group(2))
    # pad/truncate fractional part to exactly milliseconds (3 digits)
    frac = (m.group(3) + "000")[:3]
    millis = int(frac)
    return (minutes * 60 + seconds) * 1000 + millis


def _to_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _to_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def race_meta_from_response(raw_response: dict) -> list[dict]:
    """
    Pull race-level rows (season, round, name, circuit, date) from a results response.
    One dict per race in the payload. Circuit is nested for the circuit upsert;
    the loader splits these as needed.
    """
    races = raw_response.get("MRData", {}).get("RaceTable", {}).get("Races", [])
    out: list[dict] = []
    for race in races:
        circuit = race.get("Circuit", {})
        location = circuit.get("Location", {})
        out.append({
            "season_year": _to_int(race.get("season")),
            "round": _to_int(race.get("round")),
            "name": race.get("raceName"),
            "race_date": race.get("date") or None,
            "race_time": race.get("time") or None,
            "circuit_ref": circuit.get("circuitId"),
            "circuit_name": circuit.get("circuitName"),
            "circuit_locality": location.get("locality"),
            "circuit_country": location.get("country"),
            "circuit_lat": _to_float(location.get("lat")),
            "circuit_lng": _to_float(location.get("long")),
        })
    return out


def results_from_response(raw_response: dict) -> list[dict]:
    """
    Flatten every Results[j] across every race into result-row dicts.

    Each row carries the natural keys (season_year, round, driver_ref,
    constructor_ref, status_label) the loader needs to resolve surrogate FKs;
    surrogate ids are assigned at load time, not here.
    """
    races = raw_response.get("MRData", {}).get("RaceTable", {}).get("Races", [])
    rows: list[dict] = []
    for race in races:
        season = _to_int(race.get("season"))
        rnd = _to_int(race.get("round"))
        for result in race.get("Results", []):
            driver = result.get("Driver", {})
            constructor = result.get("Constructor", {})
            fastest_lap = result.get("FastestLap")  # may be absent
            fastest_lap_time = (fastest_lap or {}).get(
                "Time", {}).get("time") if fastest_lap else None
            fatest_lap_speed = (fastest_lap or {}).get(
                "AverageSpeed", {}).get("speed") if fastest_lap else None
            rows.append({
                # identity / FK resolution keys
                "season_year": season,
                "round": rnd,
                "driver_ref": driver.get("driverId"),
                "constructor_ref": constructor.get("constructorId"),
                "status_label": result.get("status"),
                # result fields
                "position": _to_int(result.get("position")),
                "position_text": result.get("positionText"),
                "grid": _to_int(result.get("grid")),
                "laps": _to_int(result.get("laps")),
                "points": _to_float(result.get("points")),
                # fastest lap (all optional)
                "fl_rank": _to_int((fastest_lap or {}).get("rank")) if fastest_lap else None,
                "fl_lap": _to_int((fastest_lap or {}).get("lap")) if fastest_lap else None,
                "fl_time_ms": parse_lap_time_ms(fastest_lap_time),
                "fl_speed_kph": _to_float(fatest_lap_speed),
                # driver/constructor detail for their dimension upserts
                "_driver": {
                    "driver_ref": driver.get("driverId"),
                    "code": driver.get("code"),
                    "permanent_no": _to_int(driver.get("permanentNumber")),
                    "given_name": driver.get("givenName"),
                    "family_name": driver.get("familyName"),
                    "dob": driver.get("dateOfBirth") or None,
                    "nationality": driver.get("nationality"),
                },
                "_constructor": {
                    "constructor_ref": constructor.get("constructorId"),
                    "name": constructor.get("name"),
                    "nationality": constructor.get("nationality"),
                },
            })
    return rows
