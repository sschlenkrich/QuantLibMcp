"""Credit converters.

``QL_PROTECTION_SIDE`` maps protection-side strings to ``ql.Protection``
enums. Invalid values raise a ValueError listing all valid keys; the UNKNOWN
sentinel key is kept in the dictionary but excluded from lookup.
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
