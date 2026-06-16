from __future__ import annotations

import collections.abc as ca
import contextlib
import logging

from sqlalchemy import Engine
from sqlmodel import Session, SQLModel, create_engine

# Importing the tables module registers every table on SQLModel.metadata,
# which init_schema() relies on. Kept as an explicit import for that effect.
from f1data.models import tables as _tables  # noqa: F401


def get_engine(database_url: str, *, echo: bool = False) -> Engine:
    logging.info("Creating engine")
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(database_url, echo=echo)


def init_schema(engine: Engine):
    """Create all tables that haven't been created yet."""
    logging.info("Creating tables from SQLModel metadata")
    SQLModel.metadata.create_all(engine)
    logging.info("Successfully created tables from SQLModel")


@contextlib.contextmanager
def transaction(engine: Engine) -> ca.Iterator[Session]:
    session = Session(engine)
    try:
        yield session
        session.commit()
    except Exception:
        logging.info("Error happened, rolling back...")
        session.rollback()
        raise
    finally:
        session.close()
