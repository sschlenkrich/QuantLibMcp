"""Cash flow converters.

The dictionaries are copied verbatim from ``quantlib_xloil/cashflows.py`` in
the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork:

- the ``xloil`` Excel layer is not copied; invalid values raise a ValueError
  listing all valid keys; UNKNOWN sentinel keys are kept but excluded from
  lookup,
- the fork's ``qQuoteHandle`` converter is not copied: the MCP server builds
  handles via the ``$call`` wrapper and the plain ``QuoteHandle`` constructor.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_DURATION_TYPE = {
    "MACAULAY": ql.Duration.Macaulay,
    "MODIFIED": ql.Duration.Modified,
    "SIMPLE": ql.Duration.Simple,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_RATE_AVERAGING_TYPE = {
    "COMPOUND": ql.RateAveraging.Compound,
    "SIMPLE": ql.RateAveraging.Simple,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_TIMING_ADJUSTMENT_TYPE = {
    "BLACK76": ql.BlackIborCouponPricer.Black76,
    "BIVARIATELOGNORMAL": ql.BlackIborCouponPricer.BivariateLognormal,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_YIELD_CURVE_MODEL = {
    "STANDARD": ql.GFunctionFactory.Standard,
    "EXACTYIELD": ql.GFunctionFactory.ExactYield,
    "PARALLELSHIFTS": ql.GFunctionFactory.ParallelShifts,
    "NONPARALLELSHIFTS": ql.GFunctionFactory.NonParallelShifts,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_STUB_INDEX_SELECTION_CONVENTION = {
    "CLOSESTINDEX": ql.StubIndexSelection.ClosestIndex,
    "INTERPOLATED": ql.StubIndexSelection.Interpolated,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qDurationType(duration_type: str) -> int:
    return enum_value(duration_type, QL_DURATION_TYPE, type_name="duration type")


def _qRateAveragingType(averaging_type: str) -> int:
    return enum_value(averaging_type, QL_RATE_AVERAGING_TYPE, type_name="rate averaging type")


def _qTimingAdjustmentType(timing_adjustment_type: str) -> int:
    return enum_value(
        timing_adjustment_type, QL_TIMING_ADJUSTMENT_TYPE, type_name="timing adjustment type"
    )


def _qYieldCurveModel(yield_curve_model: str) -> int:
    return enum_value(yield_curve_model, QL_YIELD_CURVE_MODEL, type_name="yield curve model")


def _qStubIndexSelectionConvention(convention: str) -> int:
    return enum_value(
        convention, QL_STUB_INDEX_SELECTION_CONVENTION, type_name="stub index selection convention"
    )


def qDurationType(duration_type: str) -> int:
    """Convert a duration type string (e.g. 'MODIFIED') to a ql.Duration enum."""
    return _qDurationType(duration_type)


def qRateAveragingType(averaging_type: str) -> int:
    """Convert a rate averaging type string (e.g. 'COMPOUND') to a ql.RateAveraging enum."""
    return _qRateAveragingType(averaging_type)


def qTimingAdjustmentType(timing_adjustment_type: str) -> int:
    """Convert a timing adjustment type string (e.g. 'BLACK76') to a ql.BlackIborCouponPricer enum."""
    return _qTimingAdjustmentType(timing_adjustment_type)


def qYieldCurveModel(yield_curve_model: str) -> int:
    """Convert a yield curve model string (e.g. 'STANDARD') to a ql.GFunctionFactory enum."""
    return _qYieldCurveModel(yield_curve_model)


def qStubIndexSelectionConvention(convention: str) -> int:
    """Convert a stub index selection string (e.g. 'INTERPOLATED') to a ql.StubIndexSelection enum."""
    return _qStubIndexSelectionConvention(convention)
