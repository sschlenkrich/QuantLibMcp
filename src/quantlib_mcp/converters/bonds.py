"""Bond converters.

``QL_BOND_PRICE_TYPE`` maps to ``ql.BondPrice.Clean`` / ``ql.BondPrice.Dirty``
and ``QL_CALLABILITY_TYPE`` to ``ql.Callability`` enums. Invalid values raise
a ValueError listing all valid keys. ``qBondPriceType`` is the single bond
price type converter of the package.
"""

import QuantLib as ql

from .utilities import enum_value

QL_BOND_PRICE_TYPE = {
    "CLEAN": ql.BondPrice.Clean,
    "DIRTY": ql.BondPrice.Dirty,
}

QL_CALLABILITY_TYPE = {
    "CALL": ql.Callability.Call,
    "PUT": ql.Callability.Put,
}


def _qBondPriceType(bond_price_type: str) -> int:
    return enum_value(bond_price_type, QL_BOND_PRICE_TYPE, type_name="bond price type")


def _qCallabilityType(callability_type: str) -> int:
    return enum_value(callability_type, QL_CALLABILITY_TYPE, type_name="callability type")


def qBondPriceType(bond_price_type: str) -> int:
    """Convert a bond price type string (e.g. 'CLEAN') to a ql.BondPrice enum."""
    return _qBondPriceType(bond_price_type)


def qCallabilityType(callability_type: str) -> int:
    """Convert a callability type string (e.g. 'CALL') to a ql.Callability enum."""
    return _qCallabilityType(callability_type)
