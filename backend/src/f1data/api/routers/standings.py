"""
Championship standings progression - cumulative points across a season.
WDC points for a round = race points + sprint points.

Only rounds with ingested results appear (partial seasons plot what exists),
teammate_order is assigned by a driver's first-appearance order within their constructor.
"""
from __future__ import annotations

import collections as cl

from fastapi import APIRouter
from sqlmodel import Session, select

from f1data.api.deps import SessionDep
from f1data.api.schemas import (
    ConstructorStandingLine,
    ConstructorStandingPoint,
    ConstructorStandingsOut,
    DriverStandingLine,
    DriverStandingPoint,
    DriverStandingsOut,
)
from f1data.models import tables

router = APIRouter(prefix="/seasons/{year}/standings", tags=["standings"])

# Session types whose points count toward the championship.
POINTS_SESSION_TYPES = ("race", "sprint")


@router.get("/drivers", response_model=DriverStandingsOut)
def driver_standings(year: int, session: SessionDep) -> DriverStandingsOut:
    rows = _fetch_points_rows(session, year)
    colours = _fetch_constructor_colours(session, year)
    return _build_driver_standings(rows, colours)


@router.get("/constructors", response_model=ConstructorStandingsOut)
def constructor_standings(year: int, session: SessionDep) -> ConstructorStandingsOut:
    rows = _fetch_points_rows(session, year)
    colours = _fetch_constructor_colours(session, year)
    return _build_constructor_standings(rows, colours)


def _fetch_points_rows(session: Session, year: int) -> list[dict]:
    """One row per (driver, round, session) with points + identity, for the
    season. Race and sprint sessions only."""
    statement = (
        select(
            tables.Race.round,
            tables.Driver.driver_id,
            tables.Driver.code,
            tables.Driver.given_name,
            tables.Driver.family_name,
            tables.Constructor.constructor_ref,
            tables.Constructor.name,
            tables.Result.points,
        )
        .join(tables.Session, tables.Session.session_id == tables.Result.session_id)
        .join(tables.Race, tables.Race.race_id == tables.Session.race_id)
        .join(tables.Driver, tables.Driver.driver_id == tables.Result.driver_id)
        .join(tables.Constructor, tables.Constructor.constructor_id == tables.Result.constructor_id)
        .where(
            tables.Race.season_year == year,
            tables.Session.session_type.in_(POINTS_SESSION_TYPES),
        )
        .order_by(tables.Race.round)
    )
    return [
        {
            "round": rnd,
            "driver_id": driver_id,
            "code": code,
            "driver_name": f"{given} {family}",
            "constructor_ref": constructor_ref,
            "constructor_name": constructor_name,
            "points": points or 0.0,
        }
        for (rnd, driver_id, code, given, family, constructor_ref, constructor_name, points) in session.exec(statement)
    ]


def _fetch_constructor_colours(session: Session, year: int) -> dict[str, str]:
    """constructor_ref -> colour (hex, no #) for the season, if ingested."""
    statement = (
        select(tables.Constructor.constructor_ref, tables.ConstructorColour.colour)
        .join(
            tables.ConstructorColour,
            tables.ConstructorColour.constructor_id
            == tables.Constructor.constructor_id,
        )
        .where(tables.ConstructorColour.season_year == year)
    )
    return {ref: colour for ref, colour in session.exec(statement)}


def _build_driver_standings(rows: list[dict], colours: dict[str, str] | None = None) -> DriverStandingsOut:
    colours = colours or {}
    rounds = sorted({r["round"] for r in rows})

    # points[driver_id][round] = points scored that round (race + sprint summed)
    driver_to_round_pts: dict[int, dict[int, float]] = cl.defaultdict(lambda: cl.defaultdict(float))
    # identity + first-appearance bookkeeping
    driver_info: dict[int, dict] = {}
    constructor_drivers: dict[str, list[int]] = cl.defaultdict(list)

    for row in rows:
        driver_id = row["driver_id"]
        driver_to_round_pts[driver_id][row["round"]] += row["points"]
        if driver_id not in driver_info:
            driver_info[driver_id] = {
                "code": row["code"],
                "driver_name": row["driver_name"],
                "constructor_ref": row["constructor_ref"],
                "constructor_name": row["constructor_name"],
            }
            constructor_drivers[row["constructor_ref"]].append(driver_id)

    # teammate_order: order of first appearance within the constructor
    teammate_order: dict[int, int] = {}
    for _ref, drivers in constructor_drivers.items():
        for order, driver_id in enumerate(drivers):
            teammate_order[driver_id] = order

    lines: list[DriverStandingLine] = []
    for driver_id, info in driver_info.items():
        running = 0.0
        series: list[DriverStandingPoint] = []
        for rnd in rounds:
            running += driver_to_round_pts[driver_id].get(rnd, 0.0)
            series.append(DriverStandingPoint(round=rnd, cumulative_points=running))

        lines.append(DriverStandingLine(
            driver_code=info["code"],
            driver_name=info["driver_name"],
            constructor_ref=info["constructor_ref"],
            constructor_name=info["constructor_name"],
            colour=colours.get(info["constructor_ref"]),
            teammate_order=teammate_order[driver_id],
            points=series,
            total=running,
        ))

    # sort lines by final total, highest first (championship order)
    lines.sort(key=lambda line: line.total, reverse=True)
    return DriverStandingsOut(rounds=rounds, lines=lines)


def _build_constructor_standings(rows: list[dict], colours: dict[str, str] | None = None) -> ConstructorStandingsOut:
    """Sum all drivers' points per constructor per round, then accumulate."""
    colours = colours or {}
    rounds = sorted({r["round"] for r in rows})

    constructor_to_round_pts: dict[str, dict[int, float]] = cl.defaultdict(lambda: cl.defaultdict(float))
    constructor_name: dict[str, str] = {}
    for row in rows:
        constructor_ref = row["constructor_ref"]
        constructor_to_round_pts[constructor_ref][row["round"]] += row["points"]
        constructor_name.setdefault(constructor_ref, row["constructor_name"])

    lines: list[ConstructorStandingLine] = []
    for ref, name in constructor_name.items():
        running = 0.0
        series: list[ConstructorStandingPoint] = []
        for rnd in rounds:
            running += constructor_to_round_pts[ref].get(rnd, 0.0)
            series.append(ConstructorStandingPoint(round=rnd, cumulative_points=running))

        lines.append(ConstructorStandingLine(
            constructor_ref=ref,
            constructor_name=name,
            colour=colours.get(ref),
            points=series,
            total=running,
        ))

    lines.sort(key=lambda line: line.total, reverse=True)
    return ConstructorStandingsOut(rounds=rounds, lines=lines)
