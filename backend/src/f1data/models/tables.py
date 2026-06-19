from __future__ import annotations

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel

__all__ = [
    "Driver",
    "Constructor",
    "Circuit",
    "Status",
    "Season",
    "Race",
    "Session",
    "DriverNumberMap",
    "ConstructorColour",
    "Result",
    "QualifyingResult",
    "PitStop",
    "Stint",
    "RaceEvent",
    "IngestLog",
]


class Driver(SQLModel, table=True):
    __tablename__ = "driver"

    driver_id: int | None = Field(default=None, primary_key=True)
    driver_ref: str = Field(unique=True, index=True)  # e.g. hamilton
    code: str | None = None  # e.g. VER, HAM, nullable for early years
    permanent_no: int | None = None  # e.g. 44 for HAM
    given_name: str
    family_name: str
    dob: str | None = None
    nationality: str | None = None


class Constructor(SQLModel, table=True):
    __tablename__ = "constructor"

    constructor_id: int | None = Field(default=None, primary_key=True)
    constructor_ref: str = Field(unique=True, index=True)  # e.g, ferrari, red_bull
    name: str
    nationality: str | None = None


class Circuit(SQLModel, table=True):
    __tablename__ = "circuit"

    circuit_id: int | None = Field(default=None, primary_key=True)
    circuit_ref: str = Field(unique=True, index=True)  # e.g monza, spa
    name: str
    locality: str | None = None
    country: str | None = None
    lat: float | None = None
    lng: float | None = None


class Status(SQLModel, table=True):
    __tablename__ = "status"

    status_id: int | None = Field(default=None, primary_key=True)  # surrogate id as Jolpica's statusId is unstable
    label: str = Field(unique=True, index=True)  # e.g. Finished, Accident, etc.
    is_dnf: bool = False
    is_dsq: bool = False


class Season(SQLModel, table=True):
    __tablename__ = "season"

    year: int = Field(primary_key=True)
    url: str | None = None  # e.g. wiki url if exists


class Race(SQLModel, table=True):
    __tablename__ = "race"
    __table_args__ = (
        UniqueConstraint("season_year", "round", name="uq_race_season_round"),
    )

    race_id: int | None = Field(default=None, primary_key=True)
    season_year: int = Field(foreign_key="season.year")
    round: int
    name: str  # e.g. "Italian Grand Prix"
    circuit_id: int = Field(foreign_key="circuit.circuit_id")
    race_date: str | None = None
    race_time: str | None = None
    openf1_meeting_key: int | None = None


class Session(SQLModel, table=True):
    # Jolpica has separated main race, sprint, qualifying, etc. endpoints,
    # where OpenF1 models each session with a session_key.
    __tablename__ = "session"
    __table_args__ = (
        UniqueConstraint("race_id", "session_type", name="uq_session_race_type"),
    )

    session_id: int | None = Field(default=None, primary_key=True)
    race_id: int = Field(foreign_key="race.race_id", ondelete="CASCADE")
    session_type: str  # e.g. race, qualifying
    openf1_session_key: int | None = None


class DriverNumberMap(SQLModel, table=True):
    # Driver number is the only reliable key we can use to map Jolpica and OpenF1 drivers.
    __tablename__ = "driver_number_map"

    season_year: int = Field(foreign_key="season.year", primary_key=True)
    driver_number: int = Field(primary_key=True)  # from OpenF1
    driver_id: int = Field(foreign_key="driver.driver_id")  # created from Jolpica


class ConstructorColour(SQLModel, table=True):
    # Team colour is per-constructor PER SEASON (liveries change year to year),
    # sourced from OpenF1's team_colour. Mirrors the driver_number_map pattern.
    __tablename__ = "constructor_colour"

    season_year: int = Field(foreign_key="season.year", primary_key=True)
    constructor_id: int = Field(foreign_key="constructor.constructor_id", primary_key=True)
    colour: str  # hex without '#', e.g. '3671C6' (OpenF1 format)
    team_name: str | None = None  # OpenF1's team_name, for reference


class Result(SQLModel, table=True):  # main race
    __tablename__ = "result"
    __table_args__ = (
        UniqueConstraint("session_id", "driver_id", name="uq_result_session_driver"),
    )

    result_id: int | None = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="session.session_id", ondelete="CASCADE")
    driver_id: int = Field(foreign_key="driver.driver_id")
    constructor_id: int = Field(foreign_key="constructor.constructor_id")
    position: int | None = None
    position_text: str | None = None  # e.g. 'R', 'D', 'W'
    grid: int | None = None  # starting pos
    laps: int | None = None
    points: float | None = None
    status_id: int = Field(foreign_key="status.status_id")
    fl_rank: int | None = None
    fl_lap: int | None = None
    fl_time_ms: int | None = None
    fl_speed_kph: float | None = None


class QualifyingResult(SQLModel, table=True):
    __tablename__ = "qualifying_result"
    __table_args__ = (
        UniqueConstraint("session_id", "driver_id", name="uq_quali_session_driver"),
    )

    qualifying_id: int | None = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="session.session_id", ondelete="CASCADE")
    driver_id: int = Field(foreign_key="driver.driver_id")
    constructor_id: int = Field(foreign_key="constructor.constructor_id")
    position: int | None = None
    q1_time_ms: int | None = None
    q2_time_ms: int | None = None
    q3_time_ms: int | None = None


class PitStop(SQLModel, table=True):
    __tablename__ = "pit_stop"

    session_id: int = Field(foreign_key="session.session_id", ondelete="CASCADE", primary_key=True)
    driver_id: int = Field(foreign_key="driver.driver_id", primary_key=True)
    stop_number: int = Field(primary_key=True)
    lap: int | None = None
    duration_ms: int | None = None


class Stint(SQLModel, table=True):
    __tablename__ = "stint"

    session_id: int = Field(foreign_key="session.session_id", ondelete="CASCADE", primary_key=True)
    driver_id: int = Field(foreign_key="driver.driver_id", primary_key=True)
    stint_number: int = Field(primary_key=True)
    compound: str | None = None
    lap_start: int | None = None
    lap_end: int | None = None
    tyre_age_at_start: int | None = None


class RaceEvent(SQLModel, table=True):  # Flags, safety cars, incidents, etc.
    __tablename__ = "race_event"
    __table_args__ = (
        UniqueConstraint("session_id", "event_time", "message", name="uq_event_dedup"),
    )

    event_id: int | None = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="session.session_id", ondelete="CASCADE")
    lap: int | None = None
    category: str | None = None  # e.g. "Flag", "SafetyCar", "Drs", "Other"
    flag: str | None = None  # e.g. "YELLOW", "RED", "GREEN", None
    scope: str | None = None
    message: str
    event_time: str | None = None


class IngestLog(SQLModel, table=True):
    __tablename__ = "ingest_log"

    session_id: int = Field(foreign_key="session.session_id", ondelete="CASCADE", primary_key=True)
    source: str = Field(primary_key=True)
    dataset: str = Field(primary_key=True)
    status: str
    rows_loaded: int | None = None
