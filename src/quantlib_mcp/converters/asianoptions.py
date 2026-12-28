"""Asian option converters.

``QL_AVERAGE_TYPE`` is copied verbatim from ``quantlib_xloil/asianoptions.py``
in the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys; the UNKNOWN sentinel key is
kept but excluded from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_AVERAGE_TYPE = {
    "ARITHMETIC": ql.Average.Arithmetic,
    "GEOMETRIC": ql.Average.Geometric,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qAverageType(s: str) -> int:
    return enum_value(s, QL_AVERAGE_TYPE, type_name="average type")


def qAverageType(s: str) -> int:
    """Convert an average type string (e.g. 'ARITHMETIC') to a ql.Average enum."""
    return _qAverageType(s)
