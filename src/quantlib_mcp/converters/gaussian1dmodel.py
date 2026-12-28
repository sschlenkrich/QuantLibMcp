"""Gaussian 1d model converters.

``QL_GAUSSIAN1D_PROBABILITIES`` maps probability strings to
``ql.Gaussian1dSwaptionEngine`` enums. Invalid values raise a ValueError
listing all valid keys; the UNKNOWN sentinel key is kept in the dictionary
but excluded from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_GAUSSIAN1D_PROBABILITIES = {
    "NONE": ql.Gaussian1dSwaptionEngine.NoProb,
    "NAIVE": ql.Gaussian1dSwaptionEngine.Naive,
    "DIGITAL": ql.Gaussian1dSwaptionEngine.Digital,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qGaussian1dProbabilities(s: str) -> int:
    return enum_value(s, QL_GAUSSIAN1D_PROBABILITIES, type_name="Gaussian 1d probabilities")


def qGaussian1dProbabilities(s: str) -> int:
    """Convert a probabilities string (e.g. 'NAIVE') to a ql.Gaussian1dSwaptionEngine enum."""
    return _qGaussian1dProbabilities(s)
