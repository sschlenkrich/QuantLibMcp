"""Schedule converters.

``QL_DATEGENERATION_RULE`` maps date-generation-rule strings to
``ql.DateGeneration`` enums. Invalid rules raise a ValueError listing all
valid keys; the UNKNOWN sentinel key is kept in the dictionary but excluded
from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_DATEGENERATION_RULE = {
    "BACKWARD": ql.DateGeneration.Backward,
    "CDS": ql.DateGeneration.CDS,
    "CDS2015": ql.DateGeneration.CDS2015,
    "FORWARD": ql.DateGeneration.Forward,
    "OLDCDS": ql.DateGeneration.OldCDS,
    "THIRDWEDNESDAY": ql.DateGeneration.ThirdWednesday,
    "THIRDWEDNESDAYINCLUSIVE": ql.DateGeneration.ThirdWednesdayInclusive,
    "TWENTIETH": ql.DateGeneration.Twentieth,
    "TWENTIETHIMM": ql.DateGeneration.TwentiethIMM,
    "ZERO": ql.DateGeneration.Zero,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qDateGenerationRule(rule: str) -> int:
    return enum_value(rule, QL_DATEGENERATION_RULE, type_name="date generation rule")


def qDateGenerationRule(rule: str) -> int:
    """Convert a date generation rule string (e.g. 'BACKWARD') to a ql.DateGeneration enum."""
    return _qDateGenerationRule(rule)
