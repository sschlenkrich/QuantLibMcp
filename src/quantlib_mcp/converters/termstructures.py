"""Term structure converters.

``QL_COMPOUNDING`` is copied verbatim from ``quantlib_xloil/termstructures.py``
in the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys. This module now backs the
``$compounding`` wrapper (previously a 3-entry inline dictionary in
``serialization.py``; the fork's full dictionary adds COMPOUNDEDTHENSIMPLE
and SIMPLETHENCOMPOUNDED). The fork's TODO comment suggests moving the
dictionary to an ``interestrate.py`` module; this copy keeps the fork's
``termstructures.py`` location.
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
