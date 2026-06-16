import re
from typing import Any


def to_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def to_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


_LAP_RE = re.compile(r"^(?:(\d+):)?(\d{1,2})\.(\d{1,3})$")


def parse_lap_time_ms(text: str | None) -> int | None:
    """
    Parse "m:ss.fff" or "ss.fff" into integer milliseconds.

    FastestLap.Time is formatted text, but the schema stores durations as integer ms.
    Returns None on missing/unparseable input rather than raising.

    >>> parse_lap_time_ms('1:06.200')
    66200
    >>> parse_lap_time_ms('58.372')
    58372
    >>> parse_lap_time_ms(None)
    """
    if not text:
        return None
    match = _LAP_RE.match(text.strip())
    if not match:
        return None
    minutes = int(match.group(1)) if match.group(1) else 0
    seconds = int(match.group(2))
    # Pad fractional part to exactly milliseconds (3 digits).
    frac = (match.group(3) + "000")[:3]
    millis = int(frac)
    return (minutes * 60 + seconds) * 1000 + millis
