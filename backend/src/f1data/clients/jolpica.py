"""Jolpica client. Base URL: https://api.jolpi.ca/ergast/f1/

Fetches: seasons, races (calendar), results, qualifying, pitstops, status,
standings. Returns the raw MRData JSON dicts; transform/ shapes them into rows.
"""
from __future__ import annotations
# class JolpicaClient(BaseClient): get_results(season, round) -> dict, etc.
