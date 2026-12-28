"""Exchange rate converters.

``QL_EXCHANGE_RATE_TYPE`` is copied verbatim from ``quantlib_xloil/exchangerates.py``
in the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys.
"""

import QuantLib as ql

from .utilities import enum_value

QL_EXCHANGE_RATE_TYPE = {
    "DIRECT": ql.ExchangeRate.Direct,
    "DERIVED": ql.ExchangeRate.Derived,
}


def _qExchangeRateType(s: str) -> int:
    return enum_value(s, QL_EXCHANGE_RATE_TYPE, type_name="exchange rate type")


def qExchangeRateType(s: str) -> int:
    """Convert an exchange rate type string (e.g. 'DIRECT') to a ql.ExchangeRate enum."""
    return _qExchangeRateType(s)
