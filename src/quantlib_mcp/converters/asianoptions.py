"""Asian option converters.

``QL_AVERAGE_TYPE`` maps average-type strings to ``ql.Average`` enums.
Invalid values raise a ValueError listing all valid keys; the UNKNOWN
sentinel key is kept in the dictionary but excluded from lookup.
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
