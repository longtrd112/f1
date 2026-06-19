"""
Idempotent upserts via SQLAlchemy's PostgreSQL ON CONFLICT.
Order (FK dependencies):
    - circuit, driver, constructor, status
    - season, race, session
    - results, stints, etc.
"""
from __future__ import annotations

import collections.abc as ca

from sqlalchemy.dialects.postgresql import insert
from sqlmodel import Session

from f1data.models import tables

__all__ = [
    "upsert_driver",
    "upsert_constructor",
    "upsert_circuit",
    "upsert_status",
    "upsert_season",
    "upsert_race",
    "upsert_session",
    "upsert_result",
    "upsert_qualifying",
    "upsert_driver_number",
    "upsert_stint",
    "set_session_openf1_key"
]


def _upsert_returning(
    session: Session,
    table: type,
    values: dict,
    conflict_keys: ca.Sequence[str],
    update_keys: ca.Sequence[str],
    returning_key: str,
) -> int:
    """Generic INSERT ... ON CONFLICT DO UPDATE ... RETURNING <surrogate id>."""
    statement = insert(table).values(**values)
    statement = statement.on_conflict_do_update(
        index_elements=list(conflict_keys),
        set_={key: getattr(statement.excluded, key) for key in update_keys},
    ).returning(getattr(table, returning_key))
    return session.exec(statement).scalar_one()


def _upsert_no_returning(
    session: Session,
    table: type,
    values: dict,
    conflict_keys: ca.Sequence[str],
    update_keys: ca.Sequence[str],
) -> None:
    statement = insert(table).values(**values)
    if update_keys:
        statement = statement.on_conflict_do_update(
            index_elements=list(conflict_keys),
            set_={key: getattr(statement.excluded, key) for key in update_keys},
        )
    else:
        statement = statement.on_conflict_do_nothing(index_elements=list(conflict_keys))
    session.exec(statement)


def upsert_driver(session: Session, jolpica_row: dict) -> int:
    return _upsert_returning(
        session, tables.Driver,
        values={
            "driver_ref": jolpica_row["driver_ref"],
            "code": jolpica_row.get("code"),
            "permanent_no": jolpica_row.get("permanent_no"),
            "given_name": jolpica_row["given_name"],
            "family_name": jolpica_row["family_name"],
            "dob": jolpica_row.get("dob"),
            "nationality": jolpica_row.get("nationality"),
        },
        conflict_keys=["driver_ref"],
        update_keys=["code", "permanent_no", "given_name", "family_name", "dob", "nationality"],
        returning_key="driver_id",
    )


def upsert_constructor(session: Session, jolpica_row: dict) -> int:
    return _upsert_returning(
        session, tables.Constructor,
        values={
            "constructor_ref": jolpica_row["constructor_ref"],
            "name": jolpica_row["name"],
            "nationality": jolpica_row.get("nationality"),
        },
        conflict_keys=["constructor_ref"],
        update_keys=["name", "nationality"],
        returning_key="constructor_id",
    )


def upsert_circuit(session: Session, jolpica_row: dict) -> int:
    return _upsert_returning(
        session, tables.Circuit,
        values={
            "circuit_ref": jolpica_row["circuit_ref"],
            "name": jolpica_row["circuit_name"],
            "locality": jolpica_row.get("circuit_locality"),
            "country": jolpica_row.get("circuit_country"),
            "lat": jolpica_row.get("circuit_lat"),
            "lng": jolpica_row.get("circuit_lng"),
        },
        conflict_keys=["circuit_ref"],
        update_keys=["name", "locality", "country", "lat", "lng"],
        returning_key="circuit_id",
    )


def upsert_status(session: Session, jolpica_row: dict) -> int:
    return _upsert_returning(
        session, tables.Status, jolpica_row,
        conflict_keys=["label"],
        update_keys=["is_dnf", "is_dsq"],
        returning_key="status_id",
    )


def upsert_season(session: Session, year: int):
    _upsert_no_returning(
        session, tables.Season,
        values={"year": year},
        conflict_keys=["year"], update_keys=[],
    )


def upsert_race(session: Session, row: dict) -> int:
    return _upsert_returning(
        session, tables.Race,
        values={
            "season_year": row["season_year"],
            "round": row["round"],
            "name": row["name"],
            "circuit_id": row["circuit_id"],
            "race_date": row.get("race_date"),
            "race_time": row.get("race_time"),
        },
        conflict_keys=["season_year", "round"],
        update_keys=["name", "circuit_id", "race_date", "race_time"],
        returning_key="race_id",
    )


def upsert_session(session: Session, race_id: int, session_type: str) -> int:
    # Race session in a Grand Prix weekend, not sqlmodel.Session
    return _upsert_returning(
        session, tables.Session,
        values={"race_id": race_id, "session_type": session_type},
        conflict_keys=["race_id", "session_type"],
        update_keys=["race_id"],
        returning_key="session_id",
    )


def upsert_result(
    session: Session, jolpica_row: dict, *,
    session_id: int, driver_id: int, constructor_id: int, status_id: int
) -> int:
    return _upsert_returning(
        session, tables.Result,
        values={
            "session_id": session_id,
            "driver_id": driver_id,
            "constructor_id": constructor_id,
            "status_id": status_id,
            **{
                key: jolpica_row.get(key) for key in (
                    "position", "position_text", "grid", "laps", "points",
                    "fl_rank", "fl_lap", "fl_time_ms", "fl_speed_kph",
                )
            },
        },
        conflict_keys=["session_id", "driver_id"],
        update_keys=[
            "constructor_id", "position", "position_text", "grid",
            "laps", "points", "status_id", "fl_rank", "fl_lap",
            "fl_time_ms", "fl_speed_kph"
        ],
        returning_key="result_id",
    )


def upsert_qualifying(
    session: Session, jolpica_row: dict, *,
    session_id: int, driver_id: int, constructor_id: int
) -> int:
    return _upsert_returning(
        session, tables.QualifyingResult,
        values={
            "session_id": session_id,
            "driver_id": driver_id,
            "constructor_id": constructor_id,
            **{
                key: jolpica_row.get(key) for key in (
                    "position", "q1_time_ms", "q2_time_ms", "q3_time_ms"
                )
            }
        },
        conflict_keys=["session_id", "driver_id"],
        update_keys=["constructor_id", "position", "q1_time_ms", "q2_time_ms", "q3_time_ms"],
        returning_key="qualifying_id",
    )


def upsert_driver_number(session: Session, driver_number_map: dict):
    _upsert_no_returning(
        session, tables.DriverNumberMap, driver_number_map,
        conflict_keys=["season_year", "driver_number"],
        update_keys=["driver_id"],
    )


def upsert_constructor_colour(session: Session, constructor_colour: dict):
    _upsert_no_returning(
        session, tables.ConstructorColour, constructor_colour,
        conflict_keys=["season_year", "constructor_id"],
        update_keys=["colour", "team_name"],
    )


def upsert_stint(session: Session, openf1_row: dict):
    _upsert_no_returning(
        session, tables.Stint, openf1_row,
        conflict_keys=["session_id", "driver_id", "stint_number"],
        update_keys=["compound", "lap_start", "lap_end", "tyre_age_at_start"],
    )


def set_session_openf1_key(session: Session, session_id: int, openf1_session_key: int):
    row = session.get(tables.Session, session_id)
    if row is not None:
        row.openf1_session_key = openf1_session_key
        session.add(row)
