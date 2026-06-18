"""
Shared API dependencies.

`get_session` is a FastAPI yield-dependency: it opens one SQLModel Session per
request and guarantees cleanup after the response is sent. The engine is built
once at import from the app config and reused across requests.
"""
from __future__ import annotations

import collections.abc as ca
from typing import Annotated

from fastapi import Depends
from sqlmodel import Session

from f1data.config import Config
from f1data.db import get_engine

_engine = get_engine(Config.from_env().database_url)


def get_session() -> ca.Iterator[Session]:
    with Session(_engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
