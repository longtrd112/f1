"""OpenF1 client. Base URL: https://api.openf1.org/v1/

Fetches: sessions, drivers (for the number->driver map), stints, pit,
race_control, weather. Optional auth raises rate limits.
"""
from __future__ import annotations
# class OpenF1Client(BaseClient): get_stints(session_key) -> list[dict], etc.
