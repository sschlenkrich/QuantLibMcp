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


# --- tool boundary (server functions are plain callables) -------------------


def test_tool_valid_values():
    from quantlib_mcp import server

    result = server.valid_values("day_counter")
    assert "ACT/360" in result["valid_values"]
    with pytest.raises(ValueError, match="Valid categories"):
        server.valid_values("nonsense")


def test_tool_year_fraction_error_lists_valid_values():
    from quantlib_mcp import server

    with pytest.raises(ValueError) as excinfo:
        server.year_fraction("2026-01-01", "2027-01-01", "ACT/252")
    assert "ACTUAL36525" in str(excinfo.value)


def test_tool_day_count_and_adjust_date():
    from quantlib_mcp import server

    assert server.day_count("2026-01-31", "2027-01-31", "ACT/360") == 365
    result = server.adjust_date("TARGET", "2026-12-27", "FOLLOWING")
    assert result == {"input_date": "2026-12-27", "adjusted_date": "2026-12-28"}


def test_tool_black_scholes_call_npv():
    from quantlib_mcp import server

    # Classic textbook example (r = 5%, cont. compounded): npv ~ 10.45.
    r5 = server.black_scholes_option("call", 100.0, 100.0, 0.2, 0.05, 1.0)
    assert r5["npv"] == pytest.approx(10.4506, rel=1e-2)
    assert r5["expiry"].startswith("20")
    # Note: with r = 3% the correct npv is ~ 9.41, not 10.45.
    r3 = server.black_scholes_option("call", 100.0, 100.0, 0.2, 0.03, 1.0)
    assert r3["npv"] == pytest.approx(9.4134, rel=1e-2)
