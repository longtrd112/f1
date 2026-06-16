from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    database_url: str
    openf1_username: str | None
    openf1_password: str | None
    backoff_base: float

    @classmethod
    def from_env(cls) -> "Config":
        load_dotenv()
        url = os.environ.get("DATABASE_URL")
        if not url:
            raise RuntimeError("DATABASE_URL is not set (see .env.example)")
        return cls(
            database_url=url,
            openf1_username=os.environ.get("OPENF1_USERNAME"),
            openf1_password=os.environ.get("OPENF1_PASSWORD"),
            backoff_base=float(os.environ.get("F1_BACKOFF_BASE", "1.0")),
        )
