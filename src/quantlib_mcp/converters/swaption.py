"""Swaption converters.

The dictionaries are copied verbatim from ``quantlib_xloil/swaption.py`` in the
QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys; UNKNOWN sentinel keys are
kept but excluded from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_SETTLEMENT_TYPE = {
    "CASH": ql.Settlement.Cash,
    "PHYSICAL": ql.Settlement.Physical,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_SETTLEMENT_METHOD = {
    "CASH": ql.Settlement.Cash,
    "COLLATERALIZEDCASHPRICE": ql.Settlement.CollateralizedCashPrice,
    "PARYIELDCURVE": ql.Settlement.ParYieldCurve,
    "PHYSICALCLEARED": ql.Settlement.PhysicalCleared,
    "PHYSICALOTC": ql.Settlement.PhysicalOTC,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_SWAPTION_PRICE_TYPE = {
    "FORWARD": ql.Swaption.Forward,
    "SPOT": ql.Swaption.Spot,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_CASH_ANNUITY_MODEL = {
    "DISCOUNTCURVE": ql.BlackSwaptionEngine.DiscountCurve,
    "SWAPRATE": ql.BlackSwaptionEngine.SwapRate,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qSettlementType(s: str) -> int:
    return enum_value(s, QL_SETTLEMENT_TYPE, type_name="settlement type")


def _qSettlementMethod(s: str) -> int:
    return enum_value(s, QL_SETTLEMENT_METHOD, type_name="settlement method")


def _qSwaptionPriceType(s: str) -> int:
    return enum_value(s, QL_SWAPTION_PRICE_TYPE, type_name="swaption price type")


def _qCashAnnuityModel(s: str) -> int:
    return enum_value(s, QL_CASH_ANNUITY_MODEL, type_name="cash annuity model")


def qSettlementType(s: str) -> int:
    """Convert a settlement type string (e.g. 'CASH') to a ql.Settlement enum."""
    return _qSettlementType(s)


def qSettlementMethod(s: str) -> int:
    """Convert a settlement method string (e.g. 'PHYSICALOTC') to a ql.Settlement enum."""
    return _qSettlementMethod(s)


def qSwaptionPriceType(s: str) -> int:
    """Convert a swaption price type string (e.g. 'SPOT') to a ql.Swaption enum."""
    return _qSwaptionPriceType(s)


def qCashAnnuityModel(s: str) -> int:
    """Convert a cash annuity model string (e.g. 'SWAPRATE') to a ql.BlackSwaptionEngine enum."""
    return _qCashAnnuityModel(s)
