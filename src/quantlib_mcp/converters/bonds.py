"""Bond converters.

The dictionaries are copied from ``quantlib_xloil/bonds.py`` in the
QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork:

- the ``xloil`` Excel layer is not copied; invalid values raise a ValueError
  listing all valid keys,
- the fork also defines a second ``_qBondPriceType`` in ``ratehelpers.py``
  whose ``QL_BOND_PRICE_TYPE`` maps CLEAN/DIRTY swapped (CLEAN -> Dirty,
  DIRTY -> Clean); that copy is a bug and is not ported — this module's
  mapping (CLEAN -> ql.BondPrice.Clean, DIRTY -> ql.BondPrice.Dirty) is the
  single bond price type converter.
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
