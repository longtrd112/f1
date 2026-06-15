"""INSERT ... ON CONFLICT upserts, one per table.

Idempotency lives here: each upsert targets the table's natural-key UNIQUE
constraint so re-running the pipeline updates in place instead of duplicating.
"""
from __future__ import annotations
# def upsert_races(conn, rows): ... ON CONFLICT (season_year, round) DO UPDATE
# def upsert_results(conn, rows): ... ON CONFLICT (session_id, driver_id) DO UPDATE
