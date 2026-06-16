from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import psycopg
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def connect(database_url: str) -> psycopg.Connection:
    if database_url.startswith('sqlite'):
        engine = create_engine(database_url)
        return engine.connect()
    return psycopg.connect(database_url, autocommit=False)


@contextmanager
def transaction(conn: psycopg.Connection) -> Iterator[psycopg.Cursor]:
    cur = conn.cursor()
    try:
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
