"""
Jolpica race-results JSON -> schema-shaped row dicts.

Reference: https://github.com/jolpica/jolpica-f1
Each Result has number, position, positionText, points, Driver, Constructor,
    grid, laps, status, Time, FastestLap.
NOte: Time and FastestLap are ABSENT for retirements -> treat as optional.
"""
from __future__ import annotations

import logging
import re

import f1data.transform.utils as utils

__all__ = ["get_race_meta_from_response", "get_race_results_from_response"]

_LAP_RE = re.compile(r"^(?:(\d+):)?(\d{1,2})\.(\d{1,3})$")


def parse_lap_time_ms(text: str | None) -> int | None:
    """
    Parse "m:ss.fff" or "ss.fff" into integer milliseconds.

    FastestLap.Time is formatted text, but the schema stores durations as integer ms.
    Returns None on missing/unparseable input rather than raising.

    >>> parse_lap_time_ms('1:06.200')
    66200
    >>> parse_lap_time_ms('58.372')
    58372
    >>> parse_lap_time_ms(None)
    """
    if not text:
        return None
    match = _LAP_RE.match(text.strip())
    if not match:
        return None
    minutes = int(match.group(1)) if match.group(1) else 0
    seconds = int(match.group(2))
    # Pad fractional part to exactly milliseconds (3 digits).
    frac = (match.group(3) + "000")[:3]
    millis = int(frac)
    return (minutes * 60 + seconds) * 1000 + millis


def get_race_meta_from_response(jolpica_response: dict) -> list[dict]:
    """One dict per race: season, round, name, date, and flattened circuit."""
    logging.info("Extracting race metadata")
    races = jolpica_response.get("MRData", {}).get(
        "RaceTable", {}).get("Races", [])
    out: list[dict] = []
    for race in races:
        circuit = race.get("Circuit", {})
        location = circuit.get("Location", {})
        out.append({
            "season_year": utils.to_int(race.get("season")),
            "round": utils.to_int(race.get("round")),
            "name": race.get("raceName"),
            "race_date": race.get("date") or None,
            "race_time": race.get("time") or None,
            "circuit_ref": circuit.get("circuitId"),
            "circuit_name": circuit.get("circuitName"),
            "circuit_locality": location.get("locality"),
            "circuit_country": location.get("country"),
            "circuit_lat": utils.to_float(location.get("lat")),
            "circuit_lng": utils.to_float(location.get("long")),
        })
    return out


def get_race_results_from_response(jolpica_response: dict) -> list[dict]:
    """
    Flatten every Result across every race into row dicts.

    Each row carries natural keys (season_year, round, driver_ref, constructor_ref, status_label),
    surrogate ids are assigned at load time.
    """
    races = jolpica_response.get("MRData", {}).get(
        "RaceTable", {}).get("Races", [])
    rows: list[dict] = []
    logging.info(f"Extracting {len(races)} races")
    for race in races:
        season = utils.to_int(race.get("season"))
        rnd = utils.to_int(race.get("round"))
        results = race.get("Results", [])
        logging.info(f"> Season {season}, Round {rnd}: {len(results)} results")
        for result in results:
            driver = result.get("Driver", {})
            constructor = result.get("Constructor", {})
            fastest_lap = result.get("FastestLap")  # absent on DNFs
            fastest_lap_time = (
                (fastest_lap or {}).get("Time", {}).get(
                    "time") if fastest_lap else None
            )
            fastest_lap_speed = (
                (fastest_lap or {}).get("AverageSpeed", {}).get(
                    "speed") if fastest_lap else None
            )
            rows.append({
                "season_year": season,
                "round": rnd,
                "driver_ref": driver.get("driverId"),
                "constructor_ref": constructor.get("constructorId"),
                "status_label": result.get("status"),
                "position": utils.to_int(result.get("position")),
                "position_text": result.get("positionText"),
                "grid": utils.to_int(result.get("grid")),
                "laps": utils.to_int(result.get("laps")),
                "points": utils.to_float(result.get("points")),
                "fl_rank": utils.to_int((fastest_lap or {}).get("rank")) if fastest_lap else None,
                "fl_lap": utils.to_int((fastest_lap or {}).get("lap")) if fastest_lap else None,
                "fl_time_ms": parse_lap_time_ms(fastest_lap_time),
                "fl_speed_kph": utils.to_float(fastest_lap_speed),
                "_driver": {
                    "driver_ref": driver.get("driverId"),
                    "code": driver.get("code"),
                    "permanent_no": utils.to_int(driver.get("permanentNumber")),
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
