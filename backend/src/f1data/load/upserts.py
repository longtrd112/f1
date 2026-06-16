"""
Load order matters (FK dependencies):
    dimensions first  -> circuit, driver, constructor, status
    structure next    -> season, race, session
    facts last        -> result   (references all of the above)
"""
from __future__ import annotations

import psycopg


def upsert_circuit(cursor: psycopg.Cursor, row: dict) -> int:
    cursor.execute(
        """
        INSERT INTO circuit (circuit_ref, name, locality, country, lat, lng)
        VALUES (%(circuit_ref)s, %(circuit_name)s, %(circuit_locality)s,
                %(circuit_country)s, %(circuit_lat)s, %(circuit_lng)s)
        ON CONFLICT (circuit_ref) DO UPDATE SET
            name = EXCLUDED.name, locality = EXCLUDED.locality,
            country = EXCLUDED.country, lat = EXCLUDED.lat, lng = EXCLUDED.lng
        RETURNING circuit_id
        """,
        row,
    )
    return cursor.fetchone()[0]


def upsert_driver(cursor: psycopg.Cursor, row: dict) -> int:
    cursor.execute(
        """
        INSERT INTO driver (driver_ref, code, permanent_no, given_name, family_name,
            dob, nationality)
        VALUES (%(driver_ref)s, %(code)s, %(permanent_no)s, %(given_name)s, %(family_name)s,
            %(dob)s, %(nationality)s)
        ON CONFLICT (driver_ref) DO UPDATE SET
            code = EXCLUDED.code, permanent_no = EXCLUDED.permanent_no,
            given_name = EXCLUDED.given_name, family_name = EXCLUDED.family_name,
            dob = EXCLUDED.dob, nationality = EXCLUDED.nationality
        RETURNING driver_id
        """,
        row,
    )
    return cursor.fetchone()[0]


def upsert_constructor(cursor: psycopg.Cursor, row: dict) -> int:
    cursor.execute(
        """
        INSERT INTO constructor (constructor_ref, name, nationality)
        VALUES (%(constructor_ref)s, %(name)s, %(nationality)s)
        ON CONFLICT (constructor_ref) DO UPDATE SET
            name = EXCLUDED.name, nationality = EXCLUDED.nationality
        RETURNING constructor_id
        """,
        row,
    )
    return cursor.fetchone()[0]


def upsert_status(cursor: psycopg.Cursor, row: dict) -> int:
    # Natural key: label
    cursor.execute(
        """
        INSERT INTO status (label, is_dnf, is_dsq)
        VALUES (%(label)s, %(is_dnf)s, %(is_dsq)s)
        ON CONFLICT (label) DO UPDATE SET
            is_dnf = EXCLUDED.is_dnf, is_dsq = EXCLUDED.is_dsq
        RETURNING status_id
        """,
        row,
    )
    return cursor.fetchone()[0]


def upsert_season(cursor: psycopg.Cursor, year: int) -> int:
    cursor.execute(
        "INSERT INTO season (year) VALUES (%s) "
        "ON CONFLICT (year) DO NOTHING RETURNING year",
        (year,),
    )
    # ON CONFLICT DO NOTHING returns no row when it already exists, so fall back.
    got = cursor.fetchone()
    return got[0] if got else year


def upsert_race(cursor: psycopg.Cursor, row: dict) -> int:
    # Natural key: (season_year, round)
    cursor.execute(
        """
        INSERT INTO race (season_year, round, name, circuit_id, race_date, race_time)
        VALUES (%(season_year)s, %(round)s, %(name)s, %(circuit_id)s, %(race_date)s, %(race_time)s)
        ON CONFLICT (season_year, round) DO UPDATE SET
            name = EXCLUDED.name, circuit_id = EXCLUDED.circuit_id,
            race_date = EXCLUDED.race_date, race_time = EXCLUDED.race_time
        RETURNING race_id
        """,
        row,
    )
    return cursor.fetchone()[0]


def upsert_session(cursor: psycopg.Cursor, race_id: int, session_type: str) -> int:
    # Natural key: (race_id, session_type)
    cursor.execute(
        """
        INSERT INTO session (race_id, session_type)
        VALUES (%s, %s)
        ON CONFLICT (race_id, session_type) DO UPDATE SET
            race_id = EXCLUDED.race_id
        RETURNING session_id
        """,
        (race_id, session_type),
    )
    return cursor.fetchone()[0]


def upsert_result(cursor: psycopg.Cursor, row: dict) -> int:
    # Natural key: (session_id, driver_id)
    cursor.execute(
        """
        INSERT INTO result (
            session_id, driver_id, constructor_id, position, position_text,
            grid, laps, points, status_id, fl_rank, fl_lap, fl_time_ms, fl_speed_kph)
        VALUES (
            %(session_id)s, %(driver_id)s, %(constructor_id)s, %(position)s,
            %(position_text)s, %(grid)s, %(laps)s, %(points)s, %(status_id)s,
            %(fl_rank)s, %(fl_lap)s, %(fl_time_ms)s, %(fl_speed_kph)s)
        ON CONFLICT (session_id, driver_id) DO UPDATE SET
            constructor_id = EXCLUDED.constructor_id,
            position = EXCLUDED.position, position_text = EXCLUDED.position_text,
            grid = EXCLUDED.grid, laps = EXCLUDED.laps, points = EXCLUDED.points,
            status_id = EXCLUDED.status_id, fl_rank = EXCLUDED.fl_rank,
            fl_lap = EXCLUDED.fl_lap, fl_time_ms = EXCLUDED.fl_time_ms,
            fl_speed_kph = EXCLUDED.fl_speed_kph
        RETURNING result_id
        """,
        row,
    )
    return cursor.fetchone()[0]


def upsert_driver_number(cursor: psycopg.Cursor, row: dict) -> None:
    # Natural key: (season_year, driver_number)
    cursor.execute(
        """
        INSERT INTO driver_number_map (season_year, driver_number, driver_id)
        VALUES (%(season_year)s, %(driver_number)s, %(driver_id)s)
        ON CONFLICT (season_year, driver_number) DO UPDATE SET
            driver_id = EXCLUDED.driver_id
        """,
        row,
    )


def upsert_stint(cursor: psycopg.Cursor, row: dict) -> None:
    # Natural key: (session_id, driver_id, stint_number)
    cursor.execute(
        """
        INSERT INTO stint (session_id, driver_id, stint_number, compound,
                           lap_start, lap_end, tyre_age_at_start)
        VALUES (%(session_id)s, %(driver_id)s, %(stint_number)s, %(compound)s,
                %(lap_start)s, %(lap_end)s, %(tyre_age_at_start)s)
        ON CONFLICT (session_id, driver_id, stint_number) DO UPDATE SET
            compound = EXCLUDED.compound, lap_start = EXCLUDED.lap_start,
            lap_end = EXCLUDED.lap_end,
            tyre_age_at_start = EXCLUDED.tyre_age_at_start
        """,
        row,
    )


def set_session_openf1_key(
    cursor: psycopg.Cursor, session_id: int, openf1_session_key: int
) -> None:
    cursor.execute(
        "UPDATE session SET openf1_session_key = %s WHERE session_id = %s",
        (openf1_session_key, session_id),
    )


def upsert_qualifying(cursor: psycopg.Cursor, row: dict) -> int:
    """qualifying_result. Natural key: (session_id, driver_id). Expects
    session_id, driver_id, constructor_id already resolved into the row."""
    cursor.execute(
        """
        INSERT INTO qualifying_result (
            session_id, driver_id, constructor_id, position,
            q1_time_ms, q2_time_ms, q3_time_ms)
        VALUES (
            %(session_id)s, %(driver_id)s, %(constructor_id)s, %(position)s,
            %(q1_time_ms)s, %(q2_time_ms)s, %(q3_time_ms)s)
        ON CONFLICT (session_id, driver_id) DO UPDATE SET
            constructor_id = EXCLUDED.constructor_id,
            position = EXCLUDED.position,
            q1_time_ms = EXCLUDED.q1_time_ms, q2_time_ms = EXCLUDED.q2_time_ms,
            q3_time_ms = EXCLUDED.q3_time_ms
        RETURNING qualifying_id
        """,
        row,
    )
    return cursor.fetchone()[0]
