"""Optimizer converters.

The dictionaries are copied verbatim from ``quantlib_xloil/optimizers.py`` in
the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys. Note that the fork's
``QL_END_CRITERIA_TYPE`` maps its UNKNOWN sentinel to
``ql.EndCriteria.Unknown`` (not the generic -1); this copy keeps that.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, enum_value

QL_END_CRITERIA_TYPE = {
    "FUNCTION_EPSILON_TOO_SMALL": ql.EndCriteria.FunctionEpsilonTooSmall,
    "MAX_ITERATIONS": ql.EndCriteria.MaxIterations,
    "NO_CRITERIA": ql.EndCriteria.NoCriteria,
    "STATIONARY_POINT": ql.EndCriteria.StationaryPoint,
    "STATIONARY_FUNCTION_VALUE": ql.EndCriteria.StationaryFunctionValue,
    "STATIONARY_FUNCTION_ACCURACY": ql.EndCriteria.StationaryFunctionAccuracy,
    "ZERO_GRADIENT_NORM": ql.EndCriteria.ZeroGradientNorm,
    UNKNOWN_KEY: ql.EndCriteria.Unknown,
}

QL_RESET_SCHEME = {
    "NO_RESET_SCHEME": ql.GaussianSimulatedAnnealing.NoResetScheme,
    "RESET_TO_BEST_POINT": ql.GaussianSimulatedAnnealing.ResetToBestPoint,
    "RESET_TO_ORIGIN": ql.GaussianSimulatedAnnealing.ResetToOrigin,
}


def _qEndCriteriaType(s: str) -> int:
    return enum_value(s, QL_END_CRITERIA_TYPE, type_name="end criteria type")


def _qResetScheme(s: str) -> int:
    return enum_value(s, QL_RESET_SCHEME, type_name="reset scheme")


def qEndCriteriaType(s: str) -> int:
    """Convert an end criteria type string (e.g. 'MAX_ITERATIONS') to a ql.EndCriteria enum."""
    return _qEndCriteriaType(s)


def qResetScheme(s: str) -> int:
    """Convert a reset scheme string (e.g. 'RESET_TO_ORIGIN') to a ql.GaussianSimulatedAnnealing enum."""
    return _qResetScheme(s)
