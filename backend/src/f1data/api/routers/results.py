from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from f1data.api.deps import get_session
from f1data.api.schemas import ResultOut
from f1data.models import tables

router = APIRouter(prefix="/seasons/{year}/races/{rnd}/results", tags=["results"])


@router.get("", response_model=list[ResultOut])
def list_results(year: int, rnd: int, session: Session | None) -> list[ResultOut]:
    """Finishing order for a race, joined to driver/constructor/status.
    Ordered by finishing position, with unclassified (NULL position) last."""
    if session is None:
        session = Depends(get_session)
    statement = (
        select(
            tables.Result.position,
            tables.Result.position_text,
            tables.Driver.code,
            tables.Driver.given_name,
            tables.Driver.family_name,
            tables.Constructor.name,
            tables.Result.grid,
            tables.Result.laps,
            tables.Result.points,
            tables.Status.label,
            tables.Result.fl_time_ms,
        )
        .join(tables.Session, tables.Session.session_id == tables.Result.session_id)
        .join(tables.Race, tables.Race.race_id == tables.Session.race_id)
        .join(tables.Driver, tables.Driver.driver_id == tables.Result.driver_id)
        .join(tables.Constructor,
              tables.Constructor.constructor_id == tables.Result.constructor_id)
        .join(tables.Status, tables.Status.status_id == tables.Result.status_id)
        .where(
            tables.Race.season_year == year,
            tables.Race.round == rnd,
            tables.Session.session_type == "race",
        )
        .order_by(tables.Result.position.is_(None), tables.Result.position)
    )
    rows = session.exec(statement).all()
    return [
        ResultOut(
            position=position,
            position_text=position_text,
            driver_code=code,
            driver_name=f"{given} {family}",
            constructor_name=constructor,
            grid=grid,
            laps=laps,
            points=points,
            status=status,
            fastest_lap_ms=fl_ms,
        )
        for (
            position, position_text, code, given, family, constructor,
            grid, laps, points, status, fl_ms
        ) in rows
    ]
