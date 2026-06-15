"""
Classification rules:
  - 'Finished' and '+N Lap(s)' are NOT DNFs — the driver was classified.
  - 'Disqualified' is a DSQ (and also not a finish).
  - Everything else (mechanical: 'Engine', 'Gearbox'; incident: 'Accident',
    'Collision'; 'Retired'; 'Withdrew'; etc.) is a DNF.
"""
from __future__ import annotations

import re

_PLUS_LAPS = re.compile(r"^\+\d+\s+Lap", re.IGNORECASE)


def classify_status(label: str) -> dict:
    """label -> {'label', 'is_dnf', 'is_dsq'}."""
    norm = (label or "").strip()
    low = norm.lower()

    is_dsq = low == "disqualified"
    # A driver is "classified" (not a DNF) if they Finished or finished +N laps.
    classified = low == "finished" or bool(_PLUS_LAPS.match(norm))
    is_dnf = not classified and not is_dsq

    return {"label": norm, "is_dnf": is_dnf, "is_dsq": is_dsq}
