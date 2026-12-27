"""FastMCP server exposing QuantLib as coarse, stateless tools.

Design principles (visible throughout this module and the converters):

- Coarse, stateless tools. Plain JSON values in, plain JSON out. LLMs never
  hold QuantLib object references, and no tool depends on leftover process
  state; tools needing an evaluation date set it on every call.
- Self-describing errors. Every invalid enum string raises a ValueError that
  enumerates the valid options, so an LLM client can self-correct without
  human help.

Docstrings are the LLM-facing tool schema: they list example values for
every enum-like parameter.
"""

import QuantLib as ql
from mcp.server.fastmcp import FastMCP

from .converters import calendars as CAL
from .converters import dates as D
from .converters import daycounters as DC
from .converters.calendars import qCalendar
from .converters.dates import qBusinessDayConvention, qDate, qFrequency, qPeriod, xDate
from .converters.daycounters import qDayCounter, xDayCounter
from .converters.utilities import UNKNOWN_KEY, enum_value

mcp = FastMCP("quantlib")

QL_COMPOUNDING = {
    "SIMPLE": ql.Simple,
    "COMPOUNDED": ql.Compounded,
    "CONTINUOUS": ql.Continuous,
}

QL_OPTIONTYPE = {
    "CALL": ql.Option.Call,
    "PUT": ql.Option.Put,
}

_VALID_CATEGORIES = {
    "day_counter": DC.QL_DAYCOUNTER,
    "calendar": CAL.QL_CALENDAR,
    "frequency": D.QL_FREQUENCY,
    "business_day_convention": D.QL_BUSINESSDAYCONVENTION,
    "time_unit": D.QL_TIMEUNIT,
    "weekday": D.QL_WEEKDAY,
}


@mcp.tool()
def valid_values(category: str) -> dict:
    """List the accepted strings for an enum-like tool parameter.

    Use this to discover valid inputs before calling the other tools.
    Strings are case-insensitive; display names and shortcuts alias the
    same underlying value (e.g. 'ACT/360', 'ACTUAL360' and 'ACTUAL/360'
    are the same day counter).

    Args:
        category: One of: day_counter, calendar, frequency,
            business_day_convention, time_unit, weekday.

    Returns:
        Dictionary with 'category' and the sorted list of accepted strings
        under 'valid_values'.
    """
    key = category.strip().lower()
    if key not in _VALID_CATEGORIES:
        valid = ", ".join(sorted(_VALID_CATEGORIES))
        raise ValueError(
            f"Unknown category: {category!r}. Valid categories are: {valid}"
        )
    return {
        "category": key,
        "valid_values": sorted(k for k in _VALID_CATEGORIES[key] if k != UNKNOWN_KEY),
    }


@mcp.tool()
def day_count(start_date: str, end_date: str, day_counter: str) -> int:
    """Return the day count between two dates under a day-count convention.

    Args:
        start_date: ISO date 'YYYY-MM-DD', e.g. '2026-01-31'.
        end_date: ISO date 'YYYY-MM-DD', e.g. '2027-01-31'.
        day_counter: Day-count convention, e.g. 'ACT/360', 'ACT/365',
            '30/360', 'ACTUALACTUAL'. Call valid_values('day_counter')
            for the full list of accepted strings.

    Returns:
        The number of days between start_date and end_date as an integer.
    """
    dc = qDayCounter(day_counter)
    return int(dc.dayCount(qDate(start_date), qDate(end_date)))


@mcp.tool()
def year_fraction(
    start_date: str,
    end_date: str,
    day_counter: str,
    ref_start_date: str | None = None,
    ref_end_date: str | None = None,
) -> float:
    """Return the year fraction between two dates under a day-count convention.

    Args:
        start_date: ISO date 'YYYY-MM-DD', e.g. '2026-01-31'.
        end_date: ISO date 'YYYY-MM-DD', e.g. '2027-01-31'.
        day_counter: Day-count convention, e.g. 'ACT/360', 'ACT/365',
            '30/360', 'ACTUALACTUAL'. Call valid_values('day_counter')
            for the full list of accepted strings.
        ref_start_date: Optional reference start date (ISO 'YYYY-MM-DD')
            for Act/Act ISMA; pass null to omit.
        ref_end_date: Optional reference end date (ISO 'YYYY-MM-DD')
            for Act/Act ISMA; pass null to omit.

    Returns:
        The year fraction as a float.
    """
    dc = qDayCounter(day_counter)
    ref_start = qDate(ref_start_date) if ref_start_date else ql.Date()
    ref_end = qDate(ref_end_date) if ref_end_date else ql.Date()
    return float(
        dc.yearFraction(qDate(start_date), qDate(end_date), ref_start, ref_end)
    )


@mcp.tool()
def is_business_day(calendar: str, date: str) -> bool:
    """Check whether a date is a business day on a calendar.

    Args:
        calendar: Calendar name, e.g. 'TARGET', 'GERMANY', 'NYSE', 'UK'.
            Call valid_values('calendar') for the full list of accepted
            strings.
        date: ISO date 'YYYY-MM-DD', e.g. '2026-12-28'.

    Returns:
        True if the date is a business day on the calendar, False otherwise.
    """
    return bool(qCalendar(calendar).isBusinessDay(qDate(date)))


@mcp.tool()
def adjust_date(calendar: str, date: str, convention: str = "FOLLOWING") -> dict:
    """Adjust a date to a business day according to a convention.

    Args:
        calendar: Calendar name, e.g. 'TARGET', 'GERMANY', 'NYSE'.
            Call valid_values('calendar') for the full list.
        date: ISO date 'YYYY-MM-DD', e.g. '2026-12-27'.
        convention: Business-day convention: FOLLOWING (default),
            MODIFIEDFOLLOWING, PRECEDING, MODIFIEDPRECEDING, UNADJUSTED,
            HALFMONTHMODIFIEDFOLLOWING, NEAREST.

    Returns:
        Dictionary {'input_date', 'adjusted_date'} with ISO date strings.
    """
    cal = qCalendar(calendar)
    d = qDate(date)
    adjusted = cal.adjust(d, qBusinessDayConvention(convention))
    return {"input_date": xDate(d), "adjusted_date": xDate(adjusted)}


@mcp.tool()
def advance_date(
    calendar: str,
    date: str,
    period: str,
    convention: str = "FOLLOWING",
    end_of_month: bool = False,
) -> dict:
    """Advance a date by a period, then adjust to a business day.

    Args:
        calendar: Calendar name, e.g. 'TARGET', 'GERMANY', 'NYSE'.
            Call valid_values('calendar') for the full list.
        date: ISO date 'YYYY-MM-DD', e.g. '2026-12-27'.
        period: Period notation, e.g. '3M', '12M', '1Y', '6W', '90D'.
        convention: Business-day convention: FOLLOWING (default),
            MODIFIEDFOLLOWING, PRECEDING, MODIFIEDPRECEDING, UNADJUSTED,
            HALFMONTHMODIFIEDFOLLOWING, NEAREST.
        end_of_month: If true, result is the end of the month (default false).

    Returns:
        Dictionary {'input_date', 'period', 'result_date'}; dates are ISO
        strings and 'period' echoes the normalized period notation.
    """
    cal = qCalendar(calendar)
    d = qDate(date)
    p = qPeriod(period)
    result = cal.advance(d, p, qBusinessDayConvention(convention), end_of_month)
    return {"input_date": xDate(d), "period": str(p), "result_date": xDate(result)}


@mcp.tool()
def flat_curve_discount(
    rate: float,
    years: float,
    compounding: str = "COMPOUNDED",
    frequency: str = "ANNUAL",
    day_counter: str = "ACT/365",
) -> dict:
    """Return the discount factor of a flat interest rate for a year fraction.

    Builds ql.InterestRate(rate, day_counter, compounding, frequency) and
    evaluates its discount factor at the given year fraction.

    Args:
        rate: Interest rate as a decimal, e.g. 0.05 for 5%.
        years: Year fraction, e.g. 2.0.
        compounding: SIMPLE, COMPOUNDED (default) or CONTINUOUS.
        frequency: Compounding frequency: ANNUAL (default), SEMIANNUAL,
            QUARTERLY, MONTHLY, ... Call valid_values('frequency') for the
            full list.
        day_counter: Day-count convention, e.g. 'ACT/365' (default),
            'ACT/360', '30/360'. Call valid_values('day_counter') for the
            full list.

    Returns:
        Dictionary echoing the inputs plus 'discount_factor'.
    """
    comp = enum_value(compounding, QL_COMPOUNDING, type_name="compounding")
    freq = qFrequency(frequency)
    dc = qDayCounter(day_counter)
    ir = ql.InterestRate(float(rate), dc, comp, freq)
    return {
        "rate": float(rate),
        "years": float(years),
        "compounding": compounding.strip().upper(),
        "frequency": frequency.strip().upper(),
        "day_counter": xDayCounter(dc),
        "discount_factor": float(ir.discountFactor(float(years))),
    }


@mcp.tool()
def black_scholes_option(
    option_type: str,
    spot: float,
    strike: float,
    volatility: float,
    risk_free_rate: float,
    years: float,
) -> dict:
    """Price a European option in the Black-Scholes model (analytic engine).

    Uses a BlackScholesProcess with a flat continuously-compounded risk-free
    rate (Act/365) and BlackConstantVol on the NullCalendar (Act/365). The
    evaluation date is set to today on every call; expiry is today plus
    round(years * 365) days.

    Args:
        option_type: 'call' or 'put' (case-insensitive).
        spot: Current underlying price, e.g. 100.0.
        strike: Strike price, e.g. 100.0.
        volatility: Annualized volatility as a decimal, e.g. 0.2 for 20%.
        risk_free_rate: Continuously compounded annual risk-free rate as a
            decimal, e.g. 0.05 for 5%.
        years: Time to expiry in years, e.g. 1.0.

    Returns:
        Dictionary with the echoed inputs plus 'npv', 'delta', 'gamma',
        'theta', 'vega' and 'expiry' (ISO date string).
    """
    otype = enum_value(option_type, QL_OPTIONTYPE, type_name="option type")
    today = ql.Date.todaysDate()
    ql.Settings.instance().evaluationDate = today
    dc = ql.Actual365Fixed()
    expiry = today + int(round(float(years) * 365))
    spot_handle = ql.QuoteHandle(ql.SimpleQuote(float(spot)))
    curve = ql.FlatForward(
        today, ql.QuoteHandle(ql.SimpleQuote(float(risk_free_rate))), dc
    )
    rate_handle = ql.YieldTermStructureHandle(curve)
    vol = ql.BlackConstantVol(today, ql.NullCalendar(), float(volatility), dc)
    vol_handle = ql.BlackVolTermStructureHandle(vol)
    process = ql.BlackScholesProcess(spot_handle, rate_handle, vol_handle)
    payoff = ql.PlainVanillaPayoff(otype, float(strike))
    option = ql.VanillaOption(payoff, ql.EuropeanExercise(expiry))
    option.setPricingEngine(ql.AnalyticEuropeanEngine(process))
    return {
        "option_type": option_type.strip().upper(),
        "spot": float(spot),
        "strike": float(strike),
        "volatility": float(volatility),
        "risk_free_rate": float(risk_free_rate),
        "years": float(years),
        "npv": float(option.NPV()),
        "delta": float(option.delta()),
        "gamma": float(option.gamma()),
        "theta": float(option.theta()),
        "vega": float(option.vega()),
        "expiry": xDate(expiry),
    }


def main_stdio() -> None:
    """Run the MCP server over stdio (default transport)."""
    mcp.run()


def main_http() -> None:
    """Run the MCP server over the streamable-http transport."""
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main_stdio()
