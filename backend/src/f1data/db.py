"""Database connection helper. A thin wrapper over psycopg — not an ORM.

Writing raw SQL is deliberate here: it's where the learning is, and the upserts
in load/ need precise ON CONFLICT control an ORM would hide.
"""
from __future__ import annotations

# Implemented alongside load/upserts.py:
#   def connect(database_url: str) -> psycopg.Connection: ...
#   a small helper to run a statement with params and return rows.
