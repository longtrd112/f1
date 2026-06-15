"""Command-line entry point for ingestion.

Usage:
    uv run python -m f1data.cli ingest-results 2021 9      # one round
    uv run python -m f1data.cli ingest-season 2024         # whole season

Reads DATABASE_URL from the environment (see config.py / .env).
"""
from __future__ import annotations

import argparse
import sys

from backend.src.f1data.clients.jolpica import JolpicaClient
from backend.src.f1data.config import Config
from backend.src.f1data.db import connect, transaction
from backend.src.f1data.pipeline.load_results import load_results_payload


def _ingest_results(season: int, rnd: int) -> None:
    cfg = Config.from_env()
    conn = connect(cfg.database_url)
    try:
        with JolpicaClient(backoff_base=cfg.backoff_base) as jc:
            raw = jc.get_results(season, rnd)
        with transaction(conn) as cur:
            stats = load_results_payload(cur, raw)
        print(f"ingested {season} round {rnd}: {stats}")
    finally:
        conn.close()


def _ingest_season(season: int) -> None:
    cfg = Config.from_env()
    conn = connect(cfg.database_url)
    try:
        with JolpicaClient(backoff_base=cfg.backoff_base) as jc:
            total = {"races": 0, "results": 0}
            for page in jc.get_season_results(season):
                with transaction(conn) as cur:
                    stats = load_results_payload(cur, page)
                total["races"] += stats["races"]
                total["results"] += stats["results"]
            print(f"ingested season {season}: {total}")
    finally:
        conn.close()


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
    sys.exit(main())
