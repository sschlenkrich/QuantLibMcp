"""Tests for the converter layer and the tool boundary.

Exercises the two design principles:
- coarse, stateless tools with ISO/JSON values at the boundary,
- self-describing errors that enumerate the valid options.
"""

import pytest
import QuantLib as ql

from quantlib_mcp.converters import calendars as CAL
from quantlib_mcp.converters import dates as D
from quantlib_mcp.converters import daycounters as DC


# --- ISO dates at the boundary -------------------------------------------


def test_iso_date_parse_and_roundtrip():
    d = D.qDate("2026-12-27")
    assert isinstance(d, ql.Date)
    assert (d.year(), d.month(), d.dayOfMonth()) == (2026, 12, 27)
    assert D.xDate(d) == "2026-12-27"


def test_invalid_date_raises_valueerror():
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        D.qDate("27.12.2026")


def test_invalid_calendar_date_raises_valueerror():
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        D.qDate("2026-13-01")


# --- periods ---------------------------------------------------------------


def test_period_parsing():
    p = D.qPeriod("3M")
    assert p.length() == 3
    assert p.units() == ql.Months


def test_invalid_period_raises_helpful_error():
    with pytest.raises(ValueError) as excinfo:
        D.qPeriod("3X")
    msg = str(excinfo.value)
    # the error lists accepted notation examples
    assert "3M" in msg and "1Y" in msg and "90D" in msg


# --- day counters ----------------------------------------------------------


def test_daycounter_aliasing():
    for alias in ("ACT/360", "ACTUAL360", "ACTUAL/360"):
        assert DC.qDayCounter(alias).name() == "Actual/360"


def test_thirty360_year_fraction_is_exactly_one():
    dc = DC.qDayCounter("30/360")
    yf = dc.yearFraction(D.qDate("2026-01-31"), D.qDate("2027-01-31"))
    assert yf == 1.0


def test_daycounter_error_lists_valid_values():
    with pytest.raises(ValueError) as excinfo:
        DC.qDayCounter("ACT/252")
    assert "ACTUAL36525" in str(excinfo.value)


# --- calendars -------------------------------------------------------------


def test_calendar_error_lists_valid_values():
    with pytest.raises(ValueError) as excinfo:
        CAL.qCalendar("TAARGET")
    assert "TARGET" in str(excinfo.value)


def test_calendar_aliasing():
    # In QuantLib >= 1.44 no Germany market is named plain "Germany" anymore
    # (default market: "Frankfurt stock exchange"); the aliasing property —
    # both spellings resolve to the same calendar — is what matters here.
    germany = CAL.qCalendar("GERMANY")
    frankfurt = CAL.qCalendar("FRANKFURT STOCK EXCHANGE")
    assert germany.name() == frankfurt.name()
    assert germany.name() == ql.Germany().name()


def test_is_business_day_target():
    cal = CAL.qCalendar("TARGET")
    assert not cal.isBusinessDay(D.qDate("2026-12-27"))  # Sunday
    assert cal.isBusinessDay(D.qDate("2026-12-28"))  # Monday
