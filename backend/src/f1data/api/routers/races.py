from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from f1data.api.deps import get_session
from f1data.api.schemas import RaceOut
from f1data.models import tables

router = APIRouter(prefix="/seasons/{year}/races", tags=["races"])


@router.get("", response_model=list[RaceOut])
def list_races(year: int, session: Session | None) -> list[RaceOut]:
    """The race calendar for a season, ordered by round. Joins circuit so the
    UI can show venue + country without a second request."""
    if session is None:
        session = Depends(get_session)
    statement = (
        select(
            tables.Race.round,
            tables.Race.name,
            tables.Race.race_date,
            tables.Circuit.name,
            tables.Circuit.country,
            tables.Circuit.locality,
        )
        .join(tables.Circuit, tables.Circuit.circuit_id == tables.Race.circuit_id)
        .where(tables.Race.season_year == year)
        .order_by(tables.Race.round)
    )
    rows = session.exec(statement).all()
    return [
        RaceOut(
            round=round_, name=name, race_date=race_date,
            circuit_name=circuit_name, country=country, locality=locality,
        )
        for round_, name, race_date, circuit_name, country, locality in rows
    ]
