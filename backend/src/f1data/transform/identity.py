"""Driver identity reconciliation: OpenF1 driver_number <-> our driver_id.

Builds rows for `driver_number_map` per season by matching OpenF1's /drivers
full_name against driver.given_name + family_name.
"""
from __future__ import annotations
# def map_numbers(openf1_drivers: list[dict], known: dict[str,int]) -> list[dict]: ...
