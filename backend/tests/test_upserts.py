"""
Tests for the SQLModel upsert layer.
Use in-memory SQLite (no Postgres needed)
"""
from __future__ import annotations

import pytest
import sqlalchemy.dialects.postgresql
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlmodel import Session, SQLModel, create_engine, func, select

import f1data.load.upserts as upserts
from f1data.models import tables


@pytest.fixture
def engine():
    """Fresh in-memory SQLite DB"""
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    return engine


@pytest.fixture(autouse=True)
def _use_sqlite_dialect(monkeypatch):
    """Monkeypatch the postgres insert for the sqlite one (same ON CONFLICT API)."""
    monkeypatch.setattr(sqlalchemy.dialects.postgresql, "insert", sqlite_insert)


def _count(session: Session, model) -> int:
    return session.exec(select(func.count()).select_from(model)).one()


def test_upsert_driver_returns_id_and_is_idempotent(engine):
    row = {
        "driver_ref": "max_verstappen", "code": "VER", "permanent_no": 1,
        "given_name": "Max", "family_name": "Verstappen",
        "dob": "1997-09-30", "nationality": None,
    }
    with Session(engine) as session:
        first_id = upserts.upsert_driver(session, row)
        # second call with a changed field: must UPDATE, not duplicate
        second_id = upserts.upsert_driver(session, {**row, "permanent_no": 33})
        session.commit()
        assert first_id == second_id
        assert _count(session, tables.Driver) == 1
        driver = session.get(tables.Driver, first_id)
        assert driver.permanent_no == 33  # updated in place


def test_upsert_constructor_idempotent(engine):
    row = {"constructor_ref": "red_bull", "name": "Red Bull", "nationality": "Austrian"}
    with Session(engine) as session:
        a = upserts.upsert_constructor(session, row)
        b = upserts.upsert_constructor(session, row)
        session.commit()
        assert a == b
        assert _count(session, tables.Constructor) == 1


def test_upsert_circuit_maps_prefixed_keys(engine):
    row = {
        "circuit_ref": "red_bull_ring", "circuit_name": "Red Bull Ring",
        "circuit_locality": "Spielberg", "circuit_country": "Austria",
        "circuit_lat": 47.2197, "circuit_lng": 14.7647,
    }
    with Session(engine) as session:
        cid = upserts.upsert_circuit(session, row)
        session.commit()
        circuit = session.get(tables.Circuit, cid)
        assert circuit.name == "Red Bull Ring"
        assert circuit.country == "Austria"
        assert circuit.lat == 47.2197


def test_upsert_status_keyed_on_label(engine):
    with Session(engine) as session:
        a = upserts.upsert_status(session, {"label": "Finished", "is_dnf": False, "is_dsq": False})
        b = upserts.upsert_status(session, {"label": "Finished", "is_dnf": False, "is_dsq": False})
        session.commit()
        assert a == b
        assert _count(session, tables.Status) == 1


def test_upsert_season_idempotent(engine):
    with Session(engine) as session:
        upserts.upsert_season(session, 2024)
        upserts.upsert_season(session, 2024)
        session.commit()
        assert _count(session, tables.Season) == 1


def test_upsert_race_natural_key(engine):
    with Session(engine) as session:
        upserts.upsert_season(session, 2024)
        cid = upserts.upsert_circuit(
            session, {"circuit_ref": "monza", "circuit_name": "Monza"}
        )
        row = {
            "season_year": 2024, "round": 1, "name": "Italian GP",
            "circuit_id": cid, "race_date": "2024-09-01", "race_time": None
        }
        a = upserts.upsert_race(session, row)
        b = upserts.upsert_race(session, {**row, "name": "Italian Grand Prix"})
        session.commit()
        assert a == b
        assert _count(session, tables.Race) == 1
        assert session.get(tables.Race, a).name == "Italian Grand Prix"


def test_upsert_session_natural_key(engine):
    with Session(engine) as session:
        upserts.upsert_season(session, 2024)
        cid = upserts.upsert_circuit(
            session, {"circuit_ref": "monza", "circuit_name": "Monza"}
        )
        rid = upserts.upsert_race(
            session,
            {
                "season_year": 2024, "round": 1, "name": "Italian GP", "circuit_id": cid,
                "race_date": None, "race_time": None
            }
        )
        s_race = upserts.upsert_session(session, rid, "race")
        s_race_again = upserts.upsert_session(session, rid, "race")
        s_quali = upserts.upsert_session(session, rid, "qualifying")
        session.commit()
        assert s_race == s_race_again
        assert s_quali != s_race
        assert _count(session, tables.Session) == 2


def _seed_dimensions(session):
    upserts.upsert_season(session, 2024)
    cid = upserts.upsert_circuit(
        session, {"circuit_ref": "monza", "circuit_name": "Monza"}
    )
    rid = upserts.upsert_race(
        session,
        {
            "season_year": 2024, "round": 1, "name": "Italian GP",
            "circuit_id": cid, "race_date": None, "race_time": None
        }
    )
    sid = upserts.upsert_session(session, rid, "race")
    did = upserts.upsert_driver(session, {"driver_ref": "ver", "given_name": "Max", "family_name": "Verstappen"})
    coid = upserts.upsert_constructor(session, {"constructor_ref": "rb", "name": "Red Bull"})
    stid = upserts.upsert_status(session, {"label": "Finished", "is_dnf": False, "is_dsq": False})
    return sid, did, coid, stid


def test_upsert_result_fk_chain_and_idempotent(engine):
    with Session(engine) as session:
        sid, did, coid, stid = _seed_dimensions(session)
        row = {
            "position": 1, "position_text": "1", "grid": 1, "laps": 53, "points": 25.0,
            "fl_rank": 1, "fl_lap": 50, "fl_time_ms": 82145, "fl_speed_kph": 240.0,
        }
        rid1 = upserts.upsert_result(
            session, row, session_id=sid, driver_id=did, constructor_id=coid, status_id=stid
        )
        rid2 = upserts.upsert_result(
            session, {**row, "position": 2}, session_id=sid, driver_id=did, constructor_id=coid, status_id=stid
        )
        session.commit()
        assert rid1 == rid2
        assert _count(session, tables.Result) == 1
        stored = session.get(tables.Result, rid1)
        assert stored.position == 2  # updated in place
        assert stored.fl_time_ms == 82145


def test_upsert_qualifying_optional_segments(engine):
    with Session(engine) as session:
        sid, did, coid, _ = _seed_dimensions(session)
        # Q1-knockout, Q2/Q3 None
        row = {"position": 20, "q1_time_ms": 91520, "q2_time_ms": None, "q3_time_ms": None}
        qid = upserts.upsert_qualifying(session, row, session_id=sid, driver_id=did, constructor_id=coid)
        session.commit()
        stored = session.get(tables.QualifyingResult, qid)
        assert stored.q1_time_ms == 91520
        assert stored.q2_time_ms is None and stored.q3_time_ms is None


def test_upsert_driver_number_idempotent(engine):
    with Session(engine) as session:
        upserts.upsert_season(session, 2024)
        did = upserts.upsert_driver(session, {"driver_ref": "ver", "given_name": "Max", "family_name": "Verstappen"})
        row = {"season_year": 2024, "driver_number": 1, "driver_id": did}
        upserts.upsert_driver_number(session, row)
        upserts.upsert_driver_number(session, row)
        session.commit()
        assert _count(session, tables.DriverNumberMap) == 1


def test_upsert_stint_composite_key(engine):
    with Session(engine) as session:
        sid, did, _, _ = _seed_dimensions(session)
        s1 = {
            "session_id": sid, "driver_id": did, "stint_number": 1,
            "compound": "MEDIUM", "lap_start": 1, "lap_end": 30, "tyre_age_at_start": 0
        }
        s2 = {
            **s1, "stint_number": 2, "compound": "HARD",
            "lap_start": 31, "lap_end": 53
        }
        upserts.upsert_stint(session, s1)
        upserts.upsert_stint(session, s2)
        upserts.upsert_stint(session, s1)
        session.commit()
        assert _count(session, tables.Stint) == 2


def test_set_session_openf1_key(engine):
    with Session(engine) as session:
        sid, _, _, _ = _seed_dimensions(session)
        upserts.set_session_openf1_key(session, sid, 9165)
        session.commit()
        assert session.get(tables.Session, sid).openf1_session_key == 9165
