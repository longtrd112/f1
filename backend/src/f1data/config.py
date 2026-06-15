"""Central configuration. All environment access happens HERE, nowhere else.

Reading env vars in one place (rather than scattered os.getenv calls) means the
rest of the code takes plain arguments and stays testable.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    database_url: str
    openf1_username: str | None
    openf1_password: str | None
    backoff_base: float

    @classmethod
    def from_env(cls) -> "Config":
        url = os.environ.get("DATABASE_URL")
        if not url:
            raise RuntimeError("DATABASE_URL is not set (see .env.example)")
        return cls(
            database_url=url,
            openf1_username=os.environ.get("OPENF1_USERNAME") or None,
            openf1_password=os.environ.get("OPENF1_PASSWORD") or None,
            backoff_base=float(os.environ.get("F1_BACKOFF_BASE", "1.0")),
        )
