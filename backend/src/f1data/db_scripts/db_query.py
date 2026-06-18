"""
Run read-only SQL against the database and print results as a table.

Two modes:
  - One-off:     python -m f1data.db_scripts.db_query "SELECT * FROM season"
  - Interactive: python -m f1data.db_scripts.db_query
                 (type SQL command, press Enter to run, 'quit' or Ctrl-D to exit)
"""
from __future__ import annotations

import os
import sys

from dotenv import load_dotenv
from sqlalchemy import text

from f1data.db import get_engine


def _print_table(columns: list[str], rows: list[tuple]) -> None:
    """Print rows as an aligned text table with a header."""
    if not columns:
        print("(no columns returned)")
        return
    str_rows = [["NULL" if v is None else str(v) for v in row] for row in rows]
    widths = [len(c) for c in columns]  # max of header and any cell in that column
    for row in str_rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    def fmt(cells: list[str]) -> str:
        return " | ".join(cell.ljust(widths[i]) for i, cell in enumerate(cells))

    print(fmt(columns))
    print("-+-".join("-" * w for w in widths))
    for row in str_rows:
        print(fmt(row))
    print(f"\n({len(rows)} row{'s' if len(rows) != 1 else ''})")


def run_query(engine, sql: str) -> None:
    """Execute one SQL statement and print results. Rolled back regardless."""
    sql = sql.strip().rstrip(";")
    if not sql:
        return
    # A new connection per query, the transaction is rolled back at block exit, so nothing is ever persisted.
    with engine.connect() as connection:
        result = connection.execute(text(sql))
        if result.returns_rows:
            _print_table(list(result.keys()), result.fetchall())
        else:
            print(f"(statement executed, {result.rowcount} rows affected - ROLLED BACK, nothing persisted)")
        connection.rollback()


def _interactive(engine) -> None:
    print("Read-only SQL console. Type a query and press Enter. 'quit' or Ctrl-D to exit.")
    while True:
        try:
            sql = input("sql> ").strip()
        except EOFError:
            print()
            break
        if sql.lower() in ("quit", "exit", "\\q"):
            break
        if not sql:
            continue
        try:
            run_query(engine, sql)
        except Exception as error:
            print(f"Error: {error}")


def main() -> int:
    load_dotenv()
    engine = get_engine(os.environ["DATABASE_URL"])
    try:
        if len(sys.argv) > 1:
            # everything after the script name is the query (allows unquoted-ish use)
            run_query(engine, " ".join(sys.argv[1:]))
        else:
            _interactive(engine)
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())
