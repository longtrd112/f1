"""
API response schemas — the JSON shapes returned to the frontend.

Deliberately separate from models/tables.py: the API contract should not be a
direct mirror of the database layout. These flatten joins (driver name +
constructor name onto a result row) and expose only what the UI needs, so the
DB can change without breaking the frontend, and vice versa.

Times are kept as integer milliseconds here (as stored); the frontend formats
them to mm:ss.fff for display.
"""
from __future__ import annotations

from pydantic import BaseModel


class SeasonOut(BaseModel):
    year: int


class RaceOut(BaseModel):
    round: int
    name: str
    race_date: str | None = None
    circuit_name: str
    country: str | None = None
    locality: str | None = None


class ResultOut(BaseModel):
    position: int | None
    position_text: str | None
    driver_code: str | None
    driver_name: str
    constructor_name: str
    grid: int | None
    laps: int | None
    points: float | None
    status: str
    fastest_lap_ms: int | None


class QualifyingOut(BaseModel):
    position: int | None
    driver_code: str | None
    driver_name: str
    constructor_name: str
    q1_time_ms: int | None
    q2_time_ms: int | None
    q3_time_ms: int | None


class SessionOut(BaseModel):
    session_type: str
    label: str  # display name: 'Main Race', 'Qualifying'


class StintOut(BaseModel):
    driver_code: str | None
    driver_name: str
    position: int | None  # finishing position, for row ordering
    stint_number: int
    compound: str | None
    lap_start: int | None
    lap_end: int | None


# Championship progression: one driver's cumulative points after each round.
class DriverStandingPoint(BaseModel):
    round: int
    cumulative_points: float


class DriverStandingLine(BaseModel):
    driver_code: str | None
    driver_name: str
    constructor_ref: str  # for the team-colour lookup
    constructor_name: str
    colour: str | None  # hex (no #) from OpenF1, None if not ingested
    teammate_order: int  # 0 = first driver in team (solid line), 1 = second (dashed), ...
    points: list[DriverStandingPoint]
    total: float


class DriverStandingsOut(BaseModel):
    rounds: list[int]  # the rounds present, in order (x-axis)
    lines: list[DriverStandingLine]


# Constructor championship progression: cumulative points per team.
class ConstructorStandingPoint(BaseModel):
    round: int
    cumulative_points: float


class ConstructorStandingLine(BaseModel):
    constructor_ref: str
    constructor_name: str
    colour: str | None
    points: list[ConstructorStandingPoint]
    total: float


class ConstructorStandingsOut(BaseModel):
    rounds: list[int]
    lines: list[ConstructorStandingLine]
