"""Volatility converters.

The dictionaries are copied verbatim from ``quantlib_xloil/volatilities.py``
in the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys; UNKNOWN sentinel keys are
kept but excluded from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_BLACK_VOL_TIME_EXTRAPOLATION = {
    "FLATVOLATILITY": ql.BlackVolTimeExtrapolation.FlatVolatility,
    "USEINTERPOLATOR": ql.BlackVolTimeExtrapolation.UseInterpolator,
    "LINEARVARIANCE": ql.BlackVolTimeExtrapolation.LinearVariance,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_VOLATILITY_TYPE = {
    "NORMAL": ql.Normal,
    "SHIFTEDLOGNORMAL": ql.ShiftedLognormal,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qBlackVolTimeExtrapolation(s: str) -> int:
    return enum_value(s, QL_BLACK_VOL_TIME_EXTRAPOLATION, type_name="Black vol time extrapolation")


def _qVolatilityType(s: str) -> int:
    return enum_value(s, QL_VOLATILITY_TYPE, type_name="volatility type")


def qBlackVolTimeExtrapolation(s: str) -> int:
    """Convert an extrapolation string (e.g. 'FLATVOLATILITY') to a ql.BlackVolTimeExtrapolation enum."""
    return _qBlackVolTimeExtrapolation(s)


def qVolatilityType(s: str) -> int:
    """Convert a volatility type string (e.g. 'NORMAL') to ql.Normal / ql.ShiftedLognormal."""
    return _qVolatilityType(s)
