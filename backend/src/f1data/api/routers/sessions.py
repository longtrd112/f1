from __future__ import annotations

from fastapi import APIRouter
from sqlmodel import select

from f1data.api.deps import SessionDep
from f1data.api.schemas import SessionOut
from f1data.models import tables

router = APIRouter(prefix="/seasons/{year}/races/{rnd}/sessions", tags=["sessions"])

# Display labels + a stable ordering for known session types.
# Anything not listed still appears, after these, using a title-cased fallback label.
SESSION_LABELS: dict[str, str] = {
    "race": "Main Race",
    "qualifying": "Qualifying",
    "sprint": "Sprint",
    "sprint_qualifying": "Sprint Qualifying",
    "fp1": "Practice 1",
    "fp2": "Practice 2",
    "fp3": "Practice 3",
}
# Display order for the session tabs (requested):
# Main Race, Qualifying, Sprint, Sprint Qualifying, Practice 3, 2, 1.
SESSION_ORDER = [
    "race",
    "qualifying",
    "sprint",
    "sprint_qualifying",
    "fp3",
    "fp2",
    "fp1",
]


@router.get("", response_model=list[SessionOut])
def list_sessions(year: int, rnd: int, session: SessionDep) -> list[SessionOut]:
    """The session types ingested for this race (race, qualifying, ...)."""
    statement = (
        select(tables.Session.session_type)
        .join(tables.Race, tables.Race.race_id == tables.Session.race_id)
        .where(tables.Race.season_year == year, tables.Race.round == rnd)
    )
    types = set(session.exec(statement).all())

    return [
        SessionOut(
            session_type=t,
            label=SESSION_LABELS.get(t, t.replace("_", " ").title()),
        )
        for t in sorted(types, key=_sort_key)
    ]


def _sort_key(t: str) -> int:
    return SESSION_ORDER.index(t) if t in SESSION_ORDER else len(SESSION_ORDER)
