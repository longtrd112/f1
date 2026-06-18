"""
Tyre stints for a session — drives the strategy chart.

Rows are ordered by finishing position, then by stint number. Stints come from OpenF1 (2023+ only),
returns an empty list for sessions without ingested tyre data.
The frontend distinguishes "no data yet" from "pre-2023" using the season year.
"""
from __future__ import annotations

from fastapi import APIRouter
from sqlmodel import Session, select

from f1data.api.deps import SessionDep
from f1data.api.schemas import StintOut
from f1data.models import tables

router = APIRouter(prefix="/seasons/{year}/races/{rnd}", tags=["stints"])


@router.get("/stints", response_model=list[StintOut])
def list_stints(year: int, rnd: int, session: SessionDep) -> list[StintOut]:
    """Race tyre stints."""
    return _stints(session, year, rnd, "race")


@router.get("/sprint-stints", response_model=list[StintOut])
def list_sprint_stints(
    year: int, rnd: int, session: SessionDep
) -> list[StintOut]:
    """Sprint tyre stints."""
    return _stints(session, year, rnd, "sprint")


def _stints(session: Session, year: int, rnd: int, session_type: str) -> list[StintOut]:
    statement = (
        select(
            tables.Driver.code,
            tables.Driver.given_name,
            tables.Driver.family_name,
            tables.Result.position,
            tables.Stint.stint_number,
            tables.Stint.compound,
            tables.Stint.lap_start,
            tables.Stint.lap_end,
        )
        .join(tables.Session, tables.Session.session_id == tables.Stint.session_id)
        .join(tables.Race, tables.Race.race_id == tables.Session.race_id)
        .join(tables.Driver, tables.Driver.driver_id == tables.Stint.driver_id)
        # left join: keep stints even if a matching result row is missing.
        # position is resolved within the SAME session as the stint.
        .join(
            tables.Result,
            (tables.Result.session_id == tables.Stint.session_id)
            & (tables.Result.driver_id == tables.Stint.driver_id),
            isouter=True,
        )
        .where(
            tables.Race.season_year == year,
            tables.Race.round == rnd,
            tables.Session.session_type == session_type,
        )
        .order_by(
            tables.Result.position.is_(None),
            tables.Result.position,
            tables.Stint.stint_number,
        )
    )
    rows = session.exec(statement).all()
    return [
        StintOut(
            driver_code=code,
            driver_name=f"{given} {family}",
            position=position,
            stint_number=stint_number,
            compound=compound,
            lap_start=lap_start,
            lap_end=lap_end,
        )
        for (code, given, family, position, stint_number, compound, lap_start, lap_end) in rows
    ]
