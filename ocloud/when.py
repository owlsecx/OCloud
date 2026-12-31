from __future__ import annotations

import datetime
import re

_UTC   = datetime.timezone.utc
_COCOA = 978307200                              # 2001-01-01, where Apple starts to count

def _stamp(seconds: float) -> str:
    try:
        return (datetime.datetime(1970, 1, 1, tzinfo=_UTC) + datetime.timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (OverflowError, ValueError):
        return ""

def to_iso(value) -> str:
    """Any time in an export in one form that can be sorted: UTC with a Z, or
    without a Z where only the clock of the device is known. "" if unknown."""
    text = str(value if value is not None else "").strip()
    if re.fullmatch(r"\d+(\.\d+)?", text):
        n = float(text)
        for limit, unit in ((1e17, 1e9), (1e14, 1e6), (1e11, 1e3)):
            if n >= limit:
                return _stamp(n / unit)
        return _stamp(n) if n else ""
    m = re.match(r"(\d{4})[:-](\d\d)[:-](\d\d)(?:[T ](\d\d):(\d\d)(?::(\d\d))?(?:\.\d+)?\s*(Z|[+-]\d\d:?\d\d)?)?", text)
    if not m:
        return ""
    y, mo, d, h, mi, s = (int(x or 0) for x in m.groups()[:6])
    try:
        t = datetime.datetime(y, mo, d, h, mi, s)
    except ValueError:
        return ""
    zone = m.group(7)
    if not zone:
        return t.strftime("%Y-%m-%dT%H:%M:%S")
    if zone != "Z":
        shift = datetime.timedelta(hours=int(zone[1:3]), minutes=int(zone[-2:]))
        t = t - shift if zone[0] == "+" else t + shift
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def from_apple(value) -> str:
    """Seconds (or nanoseconds) since 2001 as Apple's databases keep them."""
    try:
        n = float(value)
    except (TypeError, ValueError):
        return to_iso(value)
    if not n:
        return ""
    return _stamp((n / 1e9 if abs(n) > 1e11 else n) + _COCOA)
