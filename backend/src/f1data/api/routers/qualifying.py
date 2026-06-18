from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from f1data.api.deps import get_session
from f1data.api.schemas import QualifyingOut
from f1data.models import tables

router = APIRouter(prefix="/seasons/{year}/races/{rnd}/qualifying", tags=["qualifying"])


@router.get("", response_model=list[QualifyingOut])
def list_qualifying(
    year: int, rnd: int, session: Session | None
) -> list[QualifyingOut]:
    """Qualifying order, joined to driver/constructor. Ordered by position."""
    if session is None:
        session = Depends(get_session)
    statement = (
        select(
            tables.QualifyingResult.position,
            tables.Driver.code,
            tables.Driver.given_name,
            tables.Driver.family_name,
            tables.Constructor.name,
            tables.QualifyingResult.q1_time_ms,
            tables.QualifyingResult.q2_time_ms,
            tables.QualifyingResult.q3_time_ms,
        )
        .join(tables.Session, tables.Session.session_id == tables.QualifyingResult.session_id)
        .join(tables.Race, tables.Race.race_id == tables.Session.race_id)
        .join(tables.Driver, tables.Driver.driver_id == tables.QualifyingResult.driver_id)
        .join(tables.Constructor, tables.Constructor.constructor_id == tables.QualifyingResult.constructor_id)
        .where(
            tables.Race.season_year == year,
            tables.Race.round == rnd,
            tables.Session.session_type == "qualifying",
        )
        .order_by(
            tables.QualifyingResult.position.is_(None),
            tables.QualifyingResult.position,
        )
    )
    rows = session.exec(statement).all()
    return [
        QualifyingOut(
            position=position,
            driver_code=code,
            driver_name=f"{given} {family}",
            constructor_name=constructor,
            q1_time_ms=q1,
            q2_time_ms=q2,
            q3_time_ms=q3,
        )
        for position, code, given, family, constructor, q1, q2, q3 in rows
    ]
