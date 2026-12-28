"""Money converters.

``QL_MONEY_CONVERSION_TYPE`` is copied verbatim from ``quantlib_xloil/money.py``
in the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys.
"""

import QuantLib as ql

from .utilities import enum_value

QL_MONEY_CONVERSION_TYPE = {
    "AUTOMATED_CONVERSION": ql.Money.AutomatedConversion,
    "BASE_CURRENCY_CONVERSION": ql.Money.BaseCurrencyConversion,
    "NO_CONVERSION": ql.Money.NoConversion,
}


def _qMoneyConversionType(conversion_type: str) -> int:
    return enum_value(conversion_type, QL_MONEY_CONVERSION_TYPE, type_name="money conversion type")


def qMoneyConversionType(conversion_type: str) -> int:
    """Convert a money conversion type string (e.g. 'NO_CONVERSION') to a ql.Money enum."""
    return _qMoneyConversionType(conversion_type)
