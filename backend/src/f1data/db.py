from __future__ import annotations

import collections.abc as ca
import contextlib
import logging

import psycopg


def connect(database_url: str) -> psycopg.Connection:
    logging.info("Connecting to db")
    return psycopg.connect(database_url, autocommit=False)


@contextlib.contextmanager
def transaction(connection: psycopg.Connection) -> ca.Iterator[psycopg.Cursor]:
    cursor = connection.cursor()
    try:
        yield cursor
        connection.commit()
    except Exception:
        logging.info("Error happened, rolling back...")
        connection.rollback()
        raise
    finally:
        cursor.close()
