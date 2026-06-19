"""Jolpica qualifying JSON -> rows for the `qualifying_result` table.

Pure functions. Same nesting as race results
(MRData.RaceTable.Races[i].QualifyingResults[i]) but a different row shape:
position + Q1/Q2/Q3 segment times, no grid/laps/points/status.

Reuses parse_lap_time_ms from transform.results — the Q1/Q2/Q3 strings are the
same 'mm:ss.sss' format as a fastest-lap time. Each segment is optional: a
driver eliminated in Q1 has no Q2/Q3, and occasionally no time at all.
"""
from __future__ import annotations

import logging

import f1data.transform.utils as utils

__all__ = ["get_qualifying_from_response"]


def get_qualifying_from_response(jolpica_response: dict) -> list[dict]:
    """One dict per qualifying: season, round, name, date, and flattened circuit."""
    races = jolpica_response.get("MRData", {}).get(
        "RaceTable", {}).get("Races", [])
    logging.info(f"Extracting {len(races)} Qualifyings")
    rows: list[dict] = []
    for race in races:
        season = utils.to_int(race.get("season"))
        rnd = utils.to_int(race.get("round"))
        for result in race.get("QualifyingResults", []):
            driver = result.get("Driver", {})
            constructor = result.get("Constructor", {})
            rows.append({
                "season_year": season,
                "round": rnd,
                "driver_ref": driver.get("driverId"),
                "constructor_ref": constructor.get("constructorId"),
                "position": utils.to_int(result.get("position")),
                "q1_time_ms": utils.parse_lap_time_ms(result.get("Q1")),
                "q2_time_ms": utils.parse_lap_time_ms(result.get("Q2")),
                "q3_time_ms": utils.parse_lap_time_ms(result.get("Q3")),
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
