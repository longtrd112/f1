"""
Driver identity reconciliation: OpenF1 driver_number <-> Jolpica driver_id.
The join key: OpenF1's `name_acronym` ('VER') equals Jolpica's driver `code` ('VER')
and only fall back to (first + last name) when a code is missing.
"""
from __future__ import annotations


def build_number_map(
    season_year: int,
    openf1_drivers: list[dict],
    jolpica_drivers: list[dict],
) -> list[dict]:
    """Produce driver_number_map rows for a season.

    Args:
        season_year: the season these number assignments belong to.
        openf1_drivers: rows from OpenF1 /drivers (need driver_number, name_acronym, first_name, last_name).
        jolpica_drivers: our driver dimension rows already loaded from Jolpica
            (need driver_id, code, given_name, family_name).

    Returns:
        list of unique {'season_year', 'driver_number', 'driver_id'},
            only for OpenF1 drivers matched Jolpica data.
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
            key = (_norm(driver.get("first_name")), _norm(driver.get("last_name")))
            driver_id = jolpica_driver_name_to_id.get(key)  # fallback to first + last name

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
