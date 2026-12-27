"""Date, period and enum converters. ISO strings in, ISO strings out.

Adapted from ``quantlib_xloil/date.py`` in the QuantLibXlOil fork
(https://github.com/sschlenkrich/QuantLibXlOil). Changes vs. the fork:

- Excel serial numbers are replaced by ISO 8601 date strings ("YYYY-MM-DD");
  ``_qDate`` parses them and ``_xDate`` formats them,
- the ``xloil`` converter/returner/func decorators (the Excel layer) are not
  copied; the public wrappers are plain functions,
- ``QL_BUSINESSDAYCONVENTION`` was added (in the fork it lives in
  ``calendars.py`` and is imported by ``scheduler.py``),
- invalid periods raise a ValueError listing accepted notation examples.
"""

import re

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_WEEKDAY = {
    "MONDAY": ql.Monday,
    "TUESDAY": ql.Tuesday,
    "WEDNESDAY": ql.Wednesday,
    "THURSDAY": ql.Thursday,
    "FRIDAY": ql.Friday,
    "SATURDAY": ql.Saturday,
    "SUNDAY": ql.Sunday,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_FREQUENCY = {
    "ANNUAL": ql.Annual,
    "BIMONTHLY": ql.Bimonthly,
    "BIWEEKLY": ql.Biweekly,
    "DAILY": ql.Daily,
    "EVERYFOURTHMONTH": ql.EveryFourthMonth,
    "EVERYFOURTHWEEK": ql.EveryFourthWeek,
    "MONTHLY": ql.Monthly,
    "NOFREQUENCY": ql.NoFrequency,
    "ONCE": ql.Once,
    "OTHERFREQUENCY": ql.OtherFrequency,
    "QUARTERLY": ql.Quarterly,
    "SEMIANNUAL": ql.Semiannual,
    "WEEKLY": ql.Weekly,
}

QL_TIMEUNIT = {
    "DAYS": ql.Days,
    "HOURS": ql.Hours,
    "MICROSECONDS": ql.Microseconds,
    "MILLISECONDS": ql.Milliseconds,
    "MINUTES": ql.Minutes,
    "MONTHS": ql.Months,
    "SECONDS": ql.Seconds,
    "WEEKS": ql.Weeks,
    "YEARS": ql.Years,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_BUSINESSDAYCONVENTION = {
    "FOLLOWING": ql.Following,
    "MODIFIEDFOLLOWING": ql.ModifiedFollowing,
    "PRECEDING": ql.Preceding,
    "MODIFIEDPRECEDING": ql.ModifiedPreceding,
    "UNADJUSTED": ql.Unadjusted,
    "HALFMONTHMODIFIEDFOLLOWING": ql.HalfMonthModifiedFollowing,
    "NEAREST": ql.Nearest,
}

_ISO_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")

_DATE_HINT = "Expected ISO format 'YYYY-MM-DD', e.g. '2026-12-27'."
_PERIOD_HINT = "Accepted notation examples: '3M', '12M', '1Y', '6W', '90D'."


def _qDate(value) -> ql.Date:
    """Parse an ISO date string 'YYYY-MM-DD' into a ql.Date."""
    if isinstance(value, ql.Date):
        return value
    if isinstance(value, str):
        m = _ISO_DATE.match(value.strip())
        if m:
            year, month, day = (int(g) for g in m.groups())
            try:
                return ql.Date(day, month, year)
            except RuntimeError as e:
                raise ValueError(f"Invalid date {value!r}: {e} {_DATE_HINT}") from e
    raise ValueError(f"Invalid date {value!r}. {_DATE_HINT}")


def _xDate(date: ql.Date) -> str:
    """Format a ql.Date as an ISO date string 'YYYY-MM-DD'."""
    return f"{date.year():04d}-{date.month():02d}-{date.dayOfMonth():02d}"


def _qFrequency(s) -> int:
    return enum_value(s, QL_FREQUENCY, type_name="frequency")


def _qPeriod(s) -> ql.Period:
    if isinstance(s, ql.Period):  # handle default values
        return s
    if not isinstance(s, str):
        raise ValueError(f"Invalid period {s!r}. {_PERIOD_HINT}")
    try:
        return ql.Period(s.strip().upper())
    except RuntimeError as e:
        raise ValueError(f"Invalid period {s!r}: {e} {_PERIOD_HINT}") from e


def _qTimeUnit(s) -> int:
    return enum_value(s, QL_TIMEUNIT, type_name="time unit")


def _qWeekday(s) -> int:
    return enum_value(s, QL_WEEKDAY, type_name="weekday")


def _qBusinessDayConvention(s) -> int:
    return enum_value(s, QL_BUSINESSDAYCONVENTION, type_name="business day convention")


def qDate(value) -> ql.Date:
    """Convert an ISO date string 'YYYY-MM-DD' to a ql.Date."""
    return _qDate(value)


def qFrequency(s) -> int:
    """Convert a frequency string (e.g. 'ANNUAL') to a ql frequency enum."""
    return _qFrequency(s)


def qPeriod(s) -> ql.Period:
    """Convert a period string (e.g. '3M', '1Y') to a ql.Period."""
    return _qPeriod(s)


def qTimeUnit(s) -> int:
    """Convert a time unit string (e.g. 'DAYS') to a ql time unit enum."""
    return _qTimeUnit(s)


def qWeekday(s) -> int:
    """Convert a weekday string (e.g. 'MONDAY') to a ql weekday enum."""
    return _qWeekday(s)


def qBusinessDayConvention(s) -> int:
    """Convert a convention string (e.g. 'FOLLOWING') to a ql enum."""
    return _qBusinessDayConvention(s)


def xDate(date: ql.Date) -> str:
    """Convert a ql.Date to an ISO date string 'YYYY-MM-DD'."""
    return _xDate(date)
