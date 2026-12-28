"""Term structure converters.

``QL_COMPOUNDING`` maps compounding strings to QuantLib compounding enums
(COMPOUNDED, COMPOUNDEDTHENSIMPLE, CONTINUOUS, SIMPLE, SIMPLETHENCOMPOUNDED).
Invalid values raise a ValueError listing all valid keys. This module backs
the ``$compounding`` wrapper.
"""

import QuantLib as ql

from .utilities import enum_value

QL_COMPOUNDING = {
    "COMPOUNDED": ql.Compounded,
    "COMPOUNDEDTHENSIMPLE": ql.CompoundedThenSimple,
    "CONTINUOUS": ql.Continuous,
    "SIMPLE": ql.Simple,
    "SIMPLETHENCOMPOUNDED": ql.SimpleThenCompounded,
}


def _qCompounding(compounding: str) -> int:
    return enum_value(compounding, QL_COMPOUNDING, type_name="compounding")


def qCompounding(compounding: str) -> int:
    """Convert a compounding string (e.g. 'CONTINUOUS') to a ql compounding enum."""
    return _qCompounding(compounding)
