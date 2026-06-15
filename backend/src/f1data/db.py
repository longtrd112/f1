"""Database connection helper. A thin wrapper over psycopg 3 — not an ORM.

Owns connection creation and gives callers a transaction context. The loaders
take a cursor and write SQL directly (where the learning is); this module just
manages the connection lifecycle so a whole ingest commits or rolls back as one.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import psycopg


def connect(database_url: str) -> psycopg.Connection:
    """Open a connection. autocommit=False so we control transactions."""
    return psycopg.connect(database_url, autocommit=False)


@contextmanager
def transaction(conn: psycopg.Connection) -> Iterator[psycopg.Cursor]:
    """Yield a cursor inside a transaction: commit on success, rollback on error.

    Usage:
        with transaction(conn) as cur:
            load_results_payload(cur, raw)
    """
    cur = conn.cursor()
    try:
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
