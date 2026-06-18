from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from f1data.api.deps import get_session
from f1data.api.schemas import SeasonOut
from f1data.models import tables

router = APIRouter(prefix="/seasons", tags=["seasons"])


@router.get("", response_model=list[SeasonOut])
def list_seasons(session: Session | None) -> list[SeasonOut]:
    """All seasons present, newest first."""
    if session is None:
        session = Depends(get_session)
    years = session.exec(
        select(tables.Season.year).order_by(tables.Season.year.desc())
    ).all()
    return [SeasonOut(year=int(y)) for y in years]
