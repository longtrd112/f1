"""
Driver identity reconciliation: OpenF1 driver_number <-> Jolpica driver_id.

Primary join: OpenF1 `name_acronym` == Jolpica `code` (e.g. 'VER').
Fallback: (first_name, last_name) match when the code is missing.
"""
from __future__ import annotations

__all__ = ["build_driver_number_map", "build_constructor_colours"]


def build_driver_number_map(
    season_year: int,
    openf1_drivers: list[dict],
    jolpica_drivers: list[dict],
) -> list[dict]:
    """
    Produce unique {season_year, driver_number, driver_id} rows.
    Only includes OpenF1 drivers that match a Jolpica driver.
    """
    jolpica_driver_code_to_id: dict[str, int] = {}
    jolpica_driver_name_to_id: dict[tuple[str, str], int] = {}
    for driver in jolpica_drivers:
        if (code := driver.get("code")) is not None:  # e.g. VER, HAM
            jolpica_driver_code_to_id[_norm(code)] = driver["driver_id"]
        jolpica_driver_name_to_id[
            (_norm(driver.get("given_name")), _norm(driver.get("family_name")))
        ] = driver["driver_id"]

    seen: set[int] = set()
    rows: list[dict] = []
    for driver in openf1_drivers:
        number = driver.get("driver_number")
        if number is None or number in seen:
            continue

        openf1_driver_code = _norm(driver.get("name_acronym"))  # e.g. VER, HAM
        if openf1_driver_code and openf1_driver_code in jolpica_driver_code_to_id:
            driver_id = jolpica_driver_code_to_id[openf1_driver_code]
        else:
            # fallback to first + last name
            key = (
                _norm(driver.get("first_name")),
                _norm(driver.get("last_name"))
            )
            driver_id = jolpica_driver_name_to_id.get(key)

        if driver_id is not None:
            rows.append({
                "season_year": season_year,
                "driver_number": int(number),
                "driver_id": driver_id,
            })
            seen.add(number)

    return rows


def _norm(s: str | None) -> str:
    return (s or "").strip().lower()


def build_constructor_colours(
    season_year: int,
    openf1_drivers: list[dict],
    driver_number_to_id: dict[int, int],
    driver_id_to_constructor_id: dict[int, int],
) -> list[dict]:
    """
    Produce unique {season_year, constructor_id, colour, team_name} rows.

    OpenF1 reports team_colour per driver (per session), we resolve it to a constructor THROUGH the driver:
    driver_number -> driver_id (existing map) -> constructor_id (from the season's results).
    Drivers who can't resolve or with no colour are skipped.
    """
    seen: set[int] = set()
    rows: list[dict] = []
    for driver in openf1_drivers:
        number = driver.get("driver_number")
        colour = driver.get("team_colour")
        if number is None or not colour:
            continue
        driver_id = driver_number_to_id.get(int(number))
        if driver_id is None:
            continue
        constructor_id = driver_id_to_constructor_id.get(driver_id)
        if constructor_id is None or constructor_id in seen:
            continue
        rows.append({
            "season_year": season_year,
            "constructor_id": constructor_id,
            "colour": str(colour).lstrip("#").upper(),
            "team_name": driver.get("team_name"),
        })
        seen.add(constructor_id)
    return rows
