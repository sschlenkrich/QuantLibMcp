"""Futures converters (perpetual futures).

The dictionaries are copied verbatim from ``quantlib_xloil/futures.py`` in the
QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys; UNKNOWN sentinel keys are
kept but excluded from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_PERPETUAL_FUTURES_PAYOFF_TYPE = {
    "INVERSE": ql.PerpetualFutures.Inverse,
    "LINEAR": ql.PerpetualFutures.Linear,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_PERPETUAL_FUTURES_FUNDING_TYPE = {
    "FUNDINGWITHCURRENTSPOT": ql.PerpetualFutures.FundingWithCurrentSpot,
    "FUNDINGWITHPREVIOUSSPOT": ql.PerpetualFutures.FundingWithPreviousSpot,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_DISCOUNTING_PERPETUAL_FUTURES_ENGINE_INTERPOLATION_TYPE = {
    "CUBICSPLINE": ql.DiscountingPerpetualFuturesEngine.CubicSpline,
    "LINEAR": ql.DiscountingPerpetualFuturesEngine.Linear,
    "PIECEWISECONSTANT": ql.DiscountingPerpetualFuturesEngine.PiecewiseConstant,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qPerpetualFuturesPayoffType(payoff_type: str) -> int:
    return enum_value(payoff_type, QL_PERPETUAL_FUTURES_PAYOFF_TYPE, type_name="perpetual futures payoff type")


def _qPerpetualFuturesFundingType(funding_type: str) -> int:
    return enum_value(funding_type, QL_PERPETUAL_FUTURES_FUNDING_TYPE, type_name="perpetual futures funding type")


def _qDiscountingPerpetualFuturesEngineInterpolationType(interp_type: str) -> int:
    return enum_value(
        interp_type,
        QL_DISCOUNTING_PERPETUAL_FUTURES_ENGINE_INTERPOLATION_TYPE,
        type_name="discounting perpetual futures engine interpolation type",
    )


def qPerpetualFuturesPayoffType(payoff_type: str) -> int:
    """Convert a payoff type string (e.g. 'LINEAR') to a ql.PerpetualFutures enum."""
    return _qPerpetualFuturesPayoffType(payoff_type)


def qPerpetualFuturesFundingType(funding_type: str) -> int:
    """Convert a funding type string (e.g. 'FUNDINGWITHCURRENTSPOT') to a ql.PerpetualFutures enum."""
    return _qPerpetualFuturesFundingType(funding_type)


def qDiscountingPerpetualFuturesEngineInterpolationType(interp_type: str) -> int:
    """Convert an interpolation type string (e.g. 'LINEAR') to a ql.DiscountingPerpetualFuturesEngine enum."""
    return _qDiscountingPerpetualFuturesEngineInterpolationType(interp_type)
