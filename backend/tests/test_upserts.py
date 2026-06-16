"""
Uses an in-memory SQLite database with a thin shim so the psycopg-style SQL
(%(name)s params, RETURNING) runs unmodified. Postgres is the production target;
SQLite here keeps the test fast and dependency-free.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

import pytest

from f1data.pipeline.load_jolpica_results import load_jolpica_results_payload

SCHEMA = Path(__file__).parents[1] / "db" / "schema.sql"
FIXTURE = Path(__file__).parent / "fixtures" / "jolpica_results_2021_9.json"


def _pg_to_sqlite(sql: str) -> str:
    sql = sql.replace("BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY",
                      "INTEGER PRIMARY KEY AUTOINCREMENT")
    sql = re.sub(r"\bBIGINT\b", "INTEGER", sql)
    sql = re.sub(r"\bDOUBLE PRECISION\b", "REAL", sql)
    sql = re.sub(r"\bNUMERIC\([0-9, ]+\)", "REAL", sql)
    sql = re.sub(r"\bTIMESTAMPTZ\b", "TEXT", sql)
    sql = sql.replace("DEFAULT now()", "DEFAULT CURRENT_TIMESTAMP")
    sql = re.sub(r"ALTER TABLE session ADD CONSTRAINT.*?;",
                 "", sql, flags=re.DOTALL)
    return sql


class _Cur:
    def __init__(self, raw: sqlite3.Cursor):
        self.raw = raw

    def execute(self, q: str, params=None):
        if params is None:
            self.raw.execute(q)
        elif isinstance(params, dict):
            q2 = re.sub(r"%\((\w+)\)s", r":\1", q)
            clean = {k: v for k, v in params.items() if not k.startswith("_")}
            self.raw.execute(q2, clean)
        else:
            self.raw.execute(q.replace("%s", "?"), params)

    def fetchone(self):
        return self.raw.fetchone()


@pytest.fixture
def db() -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys=ON")
    connection.executescript(_pg_to_sqlite(SCHEMA.read_text()))
    return connection


def _counts(connection: sqlite3.Connection) -> dict[str, int]:
    tables = ["race", "session", "result", "driver",
              "constructor", "status", "circuit", "season"]
    c = connection.cursor()
    return {t: c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}


def test_first_load_creates_rows(db: sqlite3.Connection):
    raw_response = json.loads(FIXTURE.read_text())
    result = load_jolpica_results_payload(_Cur(db.cursor()), raw_response)
    db.commit()
    assert result == {"races": 1, "results": 3}
    count = _counts(db)
    assert count["result"] == 3
    assert count["driver"] == 3
    assert count["status"] == 2  # Finished + Accident
    assert count["race"] == 1 and count["session"] == 1


def test_second_load_is_idempotent(db: sqlite3.Connection):
    raw_response = json.loads(FIXTURE.read_text())
    load_jolpica_results_payload(_Cur(db.cursor()), raw_response)
    db.commit()
    before = _counts(db)
    load_jolpica_results_payload(_Cur(db.cursor()), raw_response)
    db.commit()
    after = _counts(db)
    assert before == after  # nothing duplicated on re-run


def test_fk_resolution_and_dnf(db: sqlite3.Connection):
    raw_response = json.loads(FIXTURE.read_text())
    load_jolpica_results_payload(_Cur(db.cursor()), raw_response)
    db.commit()
    c = db.cursor()
    winner = c.execute("""
        SELECT d.family_name, s.label, r.fl_time_ms
        FROM result r JOIN driver d ON d.driver_id=r.driver_id
        JOIN status s ON s.status_id=r.status_id WHERE r.position=1
    """).fetchone()
    assert winner == ("Verstappen", "Finished", 66200)
    dnf = c.execute("""
        SELECT COUNT(*) FROM result r JOIN status s ON s.status_id=r.status_id
        WHERE s.is_dnf=1
    """).fetchone()[0]
    assert dnf == 1  # Ricciardo / Accident
