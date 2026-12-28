"""Credit converters.

``QL_PROTECTION_SIDE`` is copied verbatim from ``quantlib_xloil/credit.py`` in
the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys; the UNKNOWN sentinel key is
kept but excluded from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_PROTECTION_SIDE = {
    "BUY": ql.Protection.Buyer,
    "BUYER": ql.Protection.Buyer,
    "SELL": ql.Protection.Seller,
    "SELLER": ql.Protection.Seller,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qProtectionSide(s: str) -> int:
    return enum_value(s, QL_PROTECTION_SIDE, type_name="protection side")


def qProtectionSide(s: str) -> int:
    """Convert a protection side string (e.g. 'BUYER') to a ql.Protection enum."""
    return _qProtectionSide(s)
