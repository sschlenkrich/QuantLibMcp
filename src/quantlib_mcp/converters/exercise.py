"""Exercise converters.

``QL_EXERCISE_TYPE`` is copied verbatim from ``quantlib_xloil/exercise.py`` in
the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys; the UNKNOWN sentinel key is
kept but excluded from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_EXERCISE_TYPE = {
    "AMERICAN": ql.Exercise.American,
    "BERMUDAN": ql.Exercise.Bermudan,
    "EUROPEAN": ql.Exercise.European,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qExerciseType(s: str) -> int:
    return enum_value(s, QL_EXERCISE_TYPE, type_name="exercise type")


def qExerciseType(s: str) -> int:
    """Convert an exercise type string (e.g. 'EUROPEAN') to a ql.Exercise enum."""
    return _qExerciseType(s)
