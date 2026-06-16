"""
Classify a status label into {label, is_dnf, is_dsq}.

- "Finished" and "+N Lap(s)" -> ok, not a DNF.
- "Disqualified" -> DSQ (also not a DNF).
- Everything else (Engine, Accident, Retired, Withdrew, etc.) -> DNF.
"""
from __future__ import annotations

import re

__all__ = ["classify_status"]

_PLUS_LAPS = re.compile(r"^\+\d+\s+Lap", re.IGNORECASE)


def classify_status(label: str) -> dict:
    norm = (label or "").strip()
    low = norm.lower()

    is_dsq = low == "disqualified"
    classified = low == "finished" or bool(_PLUS_LAPS.match(norm))
    is_dnf = not classified and not is_dsq

    return {"label": norm, "is_dnf": is_dnf, "is_dsq": is_dsq}
