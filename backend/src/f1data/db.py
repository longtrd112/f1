from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Iterator

import psycopg


def connect(database_url: str) -> psycopg.Connection:
    logging.info("Connecting to db")
    return psycopg.connect(database_url, autocommit=False)


@contextmanager
def transaction(connection: psycopg.Connection) -> Iterator[psycopg.Cursor]:
    cursor = connection.cursor()
    try:
        yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
