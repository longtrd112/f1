"""
Ingestion CLI:
  - ingest-results: result of one race in a season
  - ingest-season: all season result
"""
from __future__ import annotations

import argparse
import logging
import sys

from f1data.clients.jolpica import JolpicaClient
from f1data.config import Config
from f1data.db import connect, transaction
from f1data.pipeline.load_results import load_results_payload


def _ingest_results(season: int, rnd: int) -> None:
    logging.info("Ingesting one round result")
    cfg = Config.from_env()
    connection = connect(cfg.database_url)
    try:
        with JolpicaClient(backoff_base=cfg.backoff_base) as jc:
            raw = jc.get_results(season, rnd)
        with transaction(connection) as cursor:
            stats = load_results_payload(cursor, raw)
        print(f"Ingested Season {season}, Round {rnd}: {stats}")
    finally:
        connection.close()


def _ingest_season(season: int) -> None:
    logging.info("Ingesting a season's result")
    cfg = Config.from_env()
    connection = connect(cfg.database_url)
    try:
        with JolpicaClient(backoff_base=cfg.backoff_base) as jc:
            total = {"races": 0, "results": 0}
            for page in jc.get_season_results(season):
                with transaction(connection) as cursor:
                    stats = load_results_payload(cursor, page)
                total["races"] += stats["races"]
                total["results"] += stats["results"]
            print(f"Ingested Season {season}: {total}")
    finally:
        connection.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="f1data")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("ingest-results", help="Ingest one round's results")
    p1.add_argument("season", type=int)
    p1.add_argument("round", type=int)

    p2 = sub.add_parser("ingest-season", help="Ingest one season's results")
    p2.add_argument("season", type=int)

    args = parser.parse_args(argv)
    if args.cmd == "ingest-results":
        _ingest_results(args.season, args.round)
    elif args.cmd == "ingest-season":
        _ingest_season(args.season)
    return 0


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    sys.exit(main())
