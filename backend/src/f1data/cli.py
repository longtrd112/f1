"""
Ingestion CLI:
  - ingest-results: result of one race in a season
  - ingest-season: all season result
"""
from __future__ import annotations

import argparse
import logging
import sys

import f1data.clients as cl
import f1data.pipeline as pl
from f1data.config import Config
from f1data.db import get_engine, transaction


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


def _ingest_tyres(season: int, rnd: int | None) -> None:
    logging.info(f"Ingesting tyre stints of Season {season} Round {rnd}")
    cfg = Config.from_env()
    engine = get_engine(cfg.database_url)
    try:
        with cl.OpenF1Client(backoff_base=cfg.backoff_base) as oc:
            with transaction(engine) as session:
                if rnd is None:
                    stats = pl.ingest_tyres_for_season(session, oc, season)
                    logging.info(f"[Tyres] Season {season}: {stats}")
                else:
                    stats = pl.ingest_tyres_for_race(session, oc, season, rnd)
                    logging.info(
                        f"[Tyres] Season {season} Race {rnd}: {stats}"
                    )
    finally:
        engine.dispose()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="f1data")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("ingest-results", help="Ingest one round's results")
    p1.add_argument("season", type=int)
    p1.add_argument("round", type=int)

    p2 = sub.add_parser("ingest-season", help="Ingest one season's results")
    p2.add_argument("season", type=int)

    p3 = sub.add_parser(
        "ingest-tyres", help="ingest one round's tyre stints (2023+)"
    )
    p3.add_argument("season", type=int)
    p3.add_argument("round", type=int, nargs="?", default=None)

    p5 = sub.add_parser("ingest-qualifying")
    p5.add_argument("season", type=int)
    p5.add_argument("round", type=int)

    p6 = sub.add_parser("ingest-season-qualifying")
    p6.add_argument("season", type=int)

    args = parser.parse_args(argv)
    if args.cmd == "ingest-results":
        _ingest_results(args.season, args.round)
        _ingest_tyres(args.season, args.round)
    elif args.cmd == "ingest-season":
        _ingest_season(args.season)
        _ingest_tyres(args.season, rnd=None)
    elif args.cmd == "ingest-tyres":
        _ingest_tyres(args.season, args.round)
    elif args.cmd == "ingest-qualifying":
        _ingest_qualifying(args.season, args.round)
    elif args.cmd == "ingest-season-qualifying":
        _ingest_season_qualifying(args.season)
    return 0


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    sys.exit(main())
