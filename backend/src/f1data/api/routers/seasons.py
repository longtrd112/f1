"""Seasons: the list of years we have data for."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from f1data.api.deps import get_session
from f1data.api.schemas import SeasonOut
from f1data.models import tables

router = APIRouter(prefix="/seasons", tags=["seasons"])


@router.get("", response_model=list[SeasonOut])
def list_seasons(session: Session = Depends(get_session)) -> list[SeasonOut]:
    """All seasons present, newest first."""
    years = session.exec(
        select(tables.Season.year).order_by(tables.Season.year.desc())
    ).all()
    return [SeasonOut(year=int(y)) for y in years]
