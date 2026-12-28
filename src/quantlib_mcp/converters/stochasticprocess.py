"""Stochastic process converters.

The dictionaries are copied verbatim from ``quantlib_xloil/stochasticprocess.py``
in the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys; UNKNOWN sentinel keys are
kept but excluded from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_HESTON_PROCESS_DISCRETIZATION = {
    "BROADIEKAYAEXACTSCHEMELOBATTO": ql.HestonProcess.BroadieKayaExactSchemeLobatto,
    "BROADIEKAYAEXACTSCHEMELAGUERRE": ql.HestonProcess.BroadieKayaExactSchemeLaguerre,
    "BROADIEKAYAEXACTSCHEMETRAPEZOIDAL": ql.HestonProcess.BroadieKayaExactSchemeTrapezoidal,
    "FULLTRUNCATION": ql.HestonProcess.FullTruncation,
    "NONCENTRALCHISQUAREVARIANCE": ql.HestonProcess.NonCentralChiSquareVariance,
    "PARTIALTRUNCATION": ql.HestonProcess.PartialTruncation,
    "QUADRATICEXPONENTIAL": ql.HestonProcess.QuadraticExponential,
    "QUADRATICEXPONENTIALMARTINGALE": ql.HestonProcess.QuadraticExponentialMartingale,
    "REFLECTION": ql.HestonProcess.Reflection,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_GJRGARCH_PROCESS_DISCRETIZATION = {
    "FULLTRUNCATION": ql.GJRGARCHProcess.FullTruncation,
    "PARTIALTRUNCATION": ql.GJRGARCHProcess.PartialTruncation,
    "REFLECTION": ql.GJRGARCHProcess.Reflection,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qHestonProcessDiscretization(discretization: str) -> int:
    return enum_value(discretization, QL_HESTON_PROCESS_DISCRETIZATION, type_name="Heston process discretization")


def _qGJRGARCHProcessDiscretization(discretization: str) -> int:
    return enum_value(discretization, QL_GJRGARCH_PROCESS_DISCRETIZATION, type_name="GJR GARCH process discretization")


def qHestonProcessDiscretization(discretization: str) -> int:
    """Convert a discretization string (e.g. 'REFLECTION') to a ql.HestonProcess enum."""
    return _qHestonProcessDiscretization(discretization)


def qGJRGARCHProcessDiscretization(discretization: str) -> int:
    """Convert a discretization string (e.g. 'FULLTRUNCATION') to a ql.GJRGARCHProcess enum."""
    return _qGJRGARCHProcessDiscretization(discretization)
