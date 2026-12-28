"""Credit default swap converters.

The dictionaries are copied verbatim from ``quantlib_xloil/creditdefaultswap.py``
in the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys; UNKNOWN sentinel keys are
kept but excluded from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_CREDIT_DEFAULT_SWAP_PRICING_MODEL = {
    "MIDPOINT": ql.CreditDefaultSwap.Midpoint,
    "ISDA": ql.CreditDefaultSwap.ISDA,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_ISDA_CDS_ENGINE_NUMERICAL_FIX = {
    "NO_FIX": ql.IsdaCdsEngine.NoFix,
    "TAYLOR": ql.IsdaCdsEngine.Taylor,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_ISDA_CDS_ENGINE_ACCRUAL_BIAS = {
    "HALF_DAY_BIAS": ql.IsdaCdsEngine.HalfDayBias,
    "NO_BIAS": ql.IsdaCdsEngine.NoBias,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_ISDA_CDS_ENGINE_FORWARDS_IN_COUPON_PERIOD = {
    "FLAT": ql.IsdaCdsEngine.Flat,
    "PIECEWISE": ql.IsdaCdsEngine.Piecewise,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qCreditDefaultSwapPricingModel(s: str) -> int:
    return enum_value(s, QL_CREDIT_DEFAULT_SWAP_PRICING_MODEL, type_name="CDS pricing model")


def _qIsdaCdsEngineNumericalFix(s: str) -> int:
    return enum_value(s, QL_ISDA_CDS_ENGINE_NUMERICAL_FIX, type_name="ISDA CDS engine numerical fix")


def _qIsdaCdsEngineAccrualBias(s: str) -> int:
    return enum_value(s, QL_ISDA_CDS_ENGINE_ACCRUAL_BIAS, type_name="ISDA CDS engine accrual bias")


def _qIsdaCdsEngineForwardsInCouponPeriod(s: str) -> int:
    return enum_value(
        s,
        QL_ISDA_CDS_ENGINE_FORWARDS_IN_COUPON_PERIOD,
        type_name="ISDA CDS engine forwards in coupon period",
    )


def qCreditDefaultSwapPricingModel(s: str) -> int:
    """Convert a CDS pricing model string (e.g. 'ISDA') to a ql.CreditDefaultSwap enum."""
    return _qCreditDefaultSwapPricingModel(s)


def qIsdaCdsEngineNumericalFix(s: str) -> int:
    """Convert a numerical fix string (e.g. 'TAYLOR') to a ql.IsdaCdsEngine enum."""
    return _qIsdaCdsEngineNumericalFix(s)


def qIsdaCdsEngineAccrualBias(s: str) -> int:
    """Convert an accrual bias string (e.g. 'HALF_DAY_BIAS') to a ql.IsdaCdsEngine enum."""
    return _qIsdaCdsEngineAccrualBias(s)


def qIsdaCdsEngineForwardsInCouponPeriod(s: str) -> int:
    """Convert a forwards-in-coupon-period string (e.g. 'FLAT') to a ql.IsdaCdsEngine enum."""
    return _qIsdaCdsEngineForwardsInCouponPeriod(s)
