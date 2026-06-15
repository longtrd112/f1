"""Command-line entry point.

Usage (once implemented):
    uv run python -m f1data.cli ingest-season 2024
    uv run python -m f1data.cli ingest-session 2024 16 race
"""
from __future__ import annotations


def main(argv: list[str] | None = None) -> int:
    raise NotImplementedError("CLI wired up in the pipeline step")


if __name__ == "__main__":
    raise SystemExit(main())
