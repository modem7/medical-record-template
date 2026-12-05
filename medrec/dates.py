"""Partial dates: YYYY, YYYY-MM or YYYY-MM-DD."""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date, datetime

# ASCII digits only: \d also matches other scripts' digits.
_PATTERN = re.compile(r"^([0-9]{4})(?:-([0-9]{2})(?:-([0-9]{2}))?)?$")


@dataclass(frozen=True)
class PartialDate:
    """A date that covers every day from `earliest` to `latest`."""

    text: str
    earliest: date
    latest: date


def parse_date(value: str | int | date) -> PartialDate:
    """Parse a partial date. Raises ValueError if it is not one."""
    if isinstance(value, datetime):
        raise ValueError(f"not a date: {value!r} (times are not allowed)")
    if isinstance(value, date):
        return PartialDate(value.isoformat(), value, value)
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError(f"not a date: {value!r}")
    text = str(value).strip()
    m = _PATTERN.match(text)
    if not m:
        raise ValueError(f"not a date: {text!r} (use YYYY, YYYY-MM or YYYY-MM-DD)")
    year, month, day = m.groups()
    y = int(year)
    try:
        if month is None:
            return PartialDate(text, date(y, 1, 1), date(y, 12, 31))
        mo = int(month)
        if day is None:
            last = calendar.monthrange(y, mo)[1] if 1 <= mo <= 12 else 0
            return PartialDate(text, date(y, mo, 1), date(y, mo, last))
        d = date(y, mo, int(day))
        return PartialDate(text, d, d)
    except ValueError:
        raise ValueError(f"not a date: {text!r}") from None


def on_or_after(value: PartialDate, since: PartialDate) -> bool:
    """True if any day `value` covers could be on or after the start of `since`."""
    return value.latest >= since.earliest


def certainly_before(a: PartialDate, b: PartialDate) -> bool:
    """True only if every day `a` covers is before every day `b` covers."""
    return a.latest < b.earliest
