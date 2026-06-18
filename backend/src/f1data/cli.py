"""
Interactive CLI to ingest races data.
All input is validated and re-prompted on bad entries.
"""
from __future__ import annotations

import logging
import sys

import f1data.clients as cl
import f1data.pipeline as pl
from f1data._cli_prompts import prompt_choice, prompt_int, prompt_yes_no
from f1data.config import Config
from f1data.db import get_engine, transaction

# Ingestion types offered in the menu, in display order.
INGEST_RACE = "Main Race"
INGEST_QUALIFYING = "Qualifying"
INGEST_SPRINT = "Sprint"
INGEST_OPTIONS = [INGEST_RACE, INGEST_QUALIFYING, INGEST_SPRINT]
INGEST_OPTION_TO_SESSION_TYPE = {
    INGEST_RACE: "race",
    INGEST_QUALIFYING: "qualifying",
    INGEST_SPRINT: "sprint",
}


def _ingest_results(season: int, rnd: int) -> None:
    logging.info("Ingesting one round result")
    cfg = Config.from_env()
    engine = get_engine(cfg.database_url)
    try:
        with cl.JolpicaClient(backoff_base=cfg.backoff_base) as jc:
            raw = jc.get_results(season, rnd)
        with transaction(engine) as session:
            stats = pl.load_jolpica_results_payload(session, raw)
        logging.info(f"Ingested Season {season}, Round {rnd}: {stats}")
    finally:
        engine.dispose()


def _ingest_qualifying(season: int, rnd: int) -> None:
    logging.info("Ingesting one round qualifying result")
    cfg = Config.from_env()
    engine = get_engine(cfg.database_url)
    try:
        with cl.JolpicaClient(backoff_base=cfg.backoff_base) as jc:
            raw = jc.get_qualifying(season, rnd)
        with transaction(engine) as session:
            stats = pl.load_jolpica_qualifying_payload(session, raw)
        logging.info(f"Ingested Qualifying Season {season}, Round {rnd}: {stats}")
    finally:
        engine.dispose()


def _ingest_season(season: int) -> None:
    logging.info("Ingesting a season's result")
    cfg = Config.from_env()
    engine = get_engine(cfg.database_url)
    try:
        with cl.JolpicaClient(backoff_base=cfg.backoff_base) as jc:
            total = {"races": 0, "results": 0}
            for page in jc.get_season_results(season):
                with transaction(engine) as session:
                    stats = pl.load_jolpica_results_payload(session, page)
                total["races"] += stats["races"]
                total["results"] += stats["results"]
            logging.info(f"Ingested Season {season}: {total}")
    finally:
        engine.dispose()


def _ingest_season_qualifying(season: int) -> None:
    logging.info("Ingesting a season's qualifying")
    cfg = Config.from_env()
    engine = get_engine(cfg.database_url)
    try:
        with cl.JolpicaClient(backoff_base=cfg.backoff_base) as jc:
            total = {"races": 0, "qualifying_results": 0}
            for page in jc.get_season_qualifying(season):
                with transaction(engine) as session:
                    stats = pl.load_jolpica_qualifying_payload(session, page)
                total["races"] += stats["races"]
                total["qualifying_results"] += stats["qualifying_results"]
            logging.info(f"Ingested Season {season} qualifying: {total}")
    finally:
        engine.dispose()


def _ingest_sprint(season: int, rnd: int) -> None:
    logging.info("Ingesting one round sprint result")
    cfg = Config.from_env()
    engine = get_engine(cfg.database_url)
    try:
        with cl.JolpicaClient(backoff_base=cfg.backoff_base) as jc:
            raw = jc.get_sprint(season, rnd)
        with transaction(engine) as session:
            stats = pl.load_jolpica_sprint_payload(session, raw)
        logging.info(f"Ingested Sprint Season {season}, Round {rnd}: {stats}")
    finally:
        engine.dispose()


def _ingest_season_sprint(season: int) -> None:
    logging.info("Ingesting a season's sprint results")
    cfg = Config.from_env()
    engine = get_engine(cfg.database_url)
    try:
        with cl.JolpicaClient(backoff_base=cfg.backoff_base) as jc:
            total = {"races": 0, "results": 0}
            for page in jc.get_season_sprint(season):
                with transaction(engine) as session:
                    stats = pl.load_jolpica_sprint_payload(session, page)
                total["races"] += stats["races"]
                total["results"] += stats["results"]
            logging.info(f"Ingested Season {season} sprint: {total}")
    finally:
        engine.dispose()


def _ingest_tyres(season: int, rnd: int | None, session_type: str) -> None:
    logging.info(f"Ingesting tyre stints of Season {season} Round {rnd} ({session_type})")
    cfg = Config.from_env()
    engine = get_engine(cfg.database_url)
    try:
        with cl.OpenF1Client(backoff_base=cfg.backoff_base) as oc:
            with transaction(engine) as session:
                if rnd is None:
                    stats = pl.ingest_tyres_for_season(session, oc, season, session_type)
                    logging.info(f"[Tyres/{session_type}] Season {season}: {stats}")
                else:
                    stats = pl.ingest_tyres_for_session(session, oc, season, rnd, session_type)
                    logging.info(f"[Tyres/{session_type}] Season {season} Round {rnd}: {stats}")
    finally:
        engine.dispose()


def main() -> int:
    choice = prompt_choice("What would you like to ingest?", INGEST_OPTIONS)
    session_option = INGEST_OPTIONS[choice]

    season = prompt_int("Year", is_optional=False, min_value=1950, max_value=2100)
    rnd = prompt_int(
        "Round (leave empty for all rounds in the season)",
        is_optional=True,  # None to fetch all rounds in season
        min_value=1,
    )
    if rnd is None:
        if not prompt_yes_no(
            f"Ingest ALL rounds in {season} for '{session_option}'?", default=False
        ):
            print("Retry with 'Round' number. Exiting...")
            return 0
    is_ingest_results = prompt_yes_no(f"Ingest results for '{session_option}'?", default=False)
    is_ingest_tyres = prompt_yes_no(f"Ingest stints (tyres, 2023+) for '{session_option}'?", default=False)
    if not (is_ingest_results or is_ingest_tyres):
        print("Provide at least one option. Exiting...")
        return 0

    if is_ingest_results:
        if session_option == INGEST_RACE:
            if rnd is None:
                _ingest_season(season)
            else:
                _ingest_results(season, rnd)
        elif session_option == INGEST_QUALIFYING:
            if rnd is None:
                _ingest_season_qualifying(season)
            else:
                _ingest_qualifying(season, rnd)
        elif session_option == INGEST_SPRINT:
            if rnd is None:
                _ingest_season_sprint(season)
            else:
                _ingest_sprint(season, rnd)
        else:
            raise NotImplementedError(session_option)
    if is_ingest_tyres:
        _ingest_tyres(season, rnd, INGEST_OPTION_TO_SESSION_TYPE[session_option])
    return 0


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    sys.exit(main())
