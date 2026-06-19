"""
End-to-end API tests via FastAPI's TestClient against in-memory SQLite.
- Build a fresh in-memory SQLite DB and create all tables.
- Seed a known dataset (one race with race + qualifying + sprint sessions,
results, qualifying segments, and tyre stints).
- Override the app's get_session dependency to use the test DB.
- Monkeypatch the postgres insert dialect for SQLite.

Each test then asserts an endpoint's shape, ordering, and join correctness.
"""
from __future__ import annotations

import pytest
import sqlalchemy.dialects.postgresql
from fastapi.testclient import TestClient
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlmodel import Session, SQLModel, create_engine
from sqlalchemy.pool import StaticPool

import f1data.load.upserts as upserts
from f1data.api.app import app
from f1data.api.deps import get_session
from f1data.models import tables  # noqa: F401 — registers tables on metadata


@pytest.fixture(autouse=True)
def _use_sqlite_dialect(monkeypatch):
    monkeypatch.setattr(sqlalchemy.dialects.postgresql, "insert", sqlite_insert)


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    _seed(engine)

    def _override():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = _override
    yield TestClient(app)
    app.dependency_overrides.clear()


def _seed(engine) -> None:
    """One 2024 race (round 1) with race + qualifying + sprint + stints."""
    with Session(engine) as s:
        upserts.upsert_season(s, 2024)
        circuit_id = upserts.upsert_circuit(s, {
            "circuit_ref": "monza", "circuit_name": "Monza",
            "circuit_locality": "Monza", "circuit_country": "Italy",
            "circuit_lat": 45.6, "circuit_lng": 9.2,
        })
        race_id = upserts.upsert_race(s, {
            "season_year": 2024, "round": 1, "name": "Italian GP",
            "circuit_id": circuit_id, "race_date": "2024-09-01",
            "race_time": None,
        })
        ver = upserts.upsert_driver(s, {
            "driver_ref": "verstappen", "code": "VER",
            "given_name": "Max", "family_name": "Verstappen"
        })
        nor = upserts.upsert_driver(s, {
            "driver_ref": "norris", "code": "NOR",
            "given_name": "Lando", "family_name": "Norris"
        })
        rb = upserts.upsert_constructor(
            s, {"constructor_ref": "rb", "name": "Red Bull"})
        mcl = upserts.upsert_constructor(
            s, {"constructor_ref": "mclaren", "name": "McLaren"})
        finished = upserts.upsert_status(
            s, {"label": "Finished", "is_dnf": False, "is_dsq": False})
        dnf = upserts.upsert_status(
            s, {"label": "Accident", "is_dnf": True, "is_dsq": False})

        # race session: NOR P1, VER DNF (null position)
        race_sid = upserts.upsert_session(s, race_id, "race")
        upserts.upsert_result(
            s,
            {
                "position": 1, "position_text": "1", "grid": 1, "laps": 53, "points": 25.0,
                "fl_rank": 1, "fl_lap": 50, "fl_time_ms": 82145, "fl_speed_kph": 240.0
            },
            session_id=race_sid, driver_id=nor, constructor_id=mcl, status_id=finished
        )
        upserts.upsert_result(
            s,
            {
                "position": None, "position_text": "R", "grid": 2, "laps": 40, "points": 0.0,
                "fl_rank": None, "fl_lap": None, "fl_time_ms": None, "fl_speed_kph": None
            },
            session_id=race_sid, driver_id=ver, constructor_id=rb, status_id=dnf
        )

        # qualifying session: VER pole, NOR P2 (NOR knocked out in Q2 -> no Q3)
        quali_sid = upserts.upsert_session(s, race_id, "qualifying")
        upserts.upsert_qualifying(
            s, {"position": 1, "q1_time_ms": 80000, "q2_time_ms": 79500, "q3_time_ms": 79000},
            session_id=quali_sid, driver_id=ver, constructor_id=rb
        )
        upserts.upsert_qualifying(
            s, {"position": 2, "q1_time_ms": 80200, "q2_time_ms": 79800, "q3_time_ms": None},
            session_id=quali_sid, driver_id=nor, constructor_id=mcl
        )

        # sprint session: VER P1
        sprint_sid = upserts.upsert_session(s, race_id, "sprint")
        upserts.upsert_result(
            s,
            {
                "position": 1, "position_text": "1", "grid": 1, "laps": 19, "points": 8.0,
                "fl_rank": 1, "fl_lap": 10, "fl_time_ms": 81000, "fl_speed_kph": 245.0
            },
            session_id=sprint_sid, driver_id=ver, constructor_id=rb, status_id=finished
        )

        # race tyre stints for NOR (medium then hard)
        upserts.upsert_stint(s, {
            "session_id": race_sid, "driver_id": nor, "stint_number": 1,
            "compound": "MEDIUM", "lap_start": 1, "lap_end": 30,
            "tyre_age_at_start": 0
        })
        upserts.upsert_stint(s, {
            "session_id": race_sid, "driver_id": nor, "stint_number": 2,
            "compound": "HARD", "lap_start": 30, "lap_end": 53,
            "tyre_age_at_start": 0
        })
        s.commit()


def test_list_seasons(client):
    r = client.get("/seasons")
    assert r.status_code == 200
    assert r.json() == [{"year": 2024}]


def test_list_races(client):
    r = client.get("/seasons/2024/races")
    assert r.status_code == 200
    races = r.json()
    assert len(races) == 1
    assert races[0]["name"] == "Italian GP"
    assert races[0]["circuit_name"] == "Monza"
    assert races[0]["country"] == "Italy"


def test_list_sessions_ordered(client):
    r = client.get("/seasons/2024/races/1/sessions")
    assert r.status_code == 200
    types = [s["session_type"] for s in r.json()]
    assert types == ["race", "qualifying", "sprint"]
    labels = {s["session_type"]: s["label"] for s in r.json()}
    assert labels["race"] == "Main Race"
    assert labels["sprint"] == "Sprint"


def test_race_results_order_and_dnf(client):
    r = client.get("/seasons/2024/races/1/results")
    assert r.status_code == 200
    rows = r.json()
    assert rows[0]["driver_code"] == "NOR"
    assert rows[0]["position"] == 1
    assert rows[0]["fastest_lap_ms"] == 82145
    assert rows[1]["driver_code"] == "VER"
    assert rows[1]["position"] is None
    assert rows[1]["status"] == "Accident"


def test_sprint_results(client):
    r = client.get("/seasons/2024/races/1/sprint")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 1
    assert rows[0]["driver_code"] == "VER"
    assert rows[0]["points"] == 8.0


def test_qualifying_segments(client):
    r = client.get("/seasons/2024/races/1/qualifying")
    assert r.status_code == 200
    rows = r.json()
    assert rows[0]["driver_code"] == "VER"  # pole
    assert rows[0]["q3_time_ms"] == 79000
    # NOR knocked out in Q2 -> no Q3
    assert rows[1]["driver_code"] == "NOR"
    assert rows[1]["q3_time_ms"] is None


def test_race_stints(client):
    r = client.get("/seasons/2024/races/1/stints")
    assert r.status_code == 200
    rows = r.json()
    assert [row["stint_number"] for row in rows] == [1, 2]
    assert rows[0]["compound"] == "MEDIUM"
    assert rows[0]["lap_start"] == 1 and rows[0]["lap_end"] == 30
    assert rows[1]["compound"] == "HARD"
    assert rows[0]["position"] == 1  # finishing-order field present


def test_empty_results_for_unknown_round(client):
    r = client.get("/seasons/2024/races/99/results")
    assert r.status_code == 200
    assert r.json() == []
