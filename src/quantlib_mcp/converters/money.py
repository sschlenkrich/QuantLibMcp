"""Money converters.

``QL_MONEY_CONVERSION_TYPE`` maps conversion-type strings to ``ql.Money``
enums. Invalid values raise a ValueError listing all valid keys.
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
