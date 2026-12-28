"""Payload -> QuantLib object conversion (BUILD) and result -> JSON conversion.

QuantLib's SWIG objects have no generic serialise/deserialise framework like
DiffFusion.jl, and they cannot be pickled. Construction therefore goes
through ``eval()`` on the QuantLib module (a deliberate design decision for
this PoC — see the security note in the README), combined with explicit
typed wrappers for argument values that need conversion:

- ``{"$date": "2026-12-27"}``        -> ql.Date (ISO string, via qDate)
- ``{"$today": true}``               -> the session's evaluation date
                                        (system today outside a session)
- ``{"$period": "3M"}``              -> ql.Period
- ``{"$daycounter": "ACT/365"}``     -> ql.DayCounter (aliases allowed)
- ``{"$calendar": "TARGET"}``        -> ql.Calendar
- ``{"$frequency": "ANNUAL"}``       -> ql frequency enum
- ``{"$timeunit": "DAYS"}``          -> ql time unit enum
- ``{"$weekday": "MONDAY"}``         -> ql weekday enum
- ``{"$bdc": "FOLLOWING"}``          -> ql business day convention enum
- ``{"$compounding": "CONTINUOUS"}`` -> ql compounding enum
- ``{"$optiontype": "CALL"}``         -> ql.Option.Call / ql.Option.Put
- ``{"$dategenerationrule": "BACKWARD"}`` -> ql.DateGeneration enum
- ``{"$exercisetype": "EUROPEAN"}``   -> ql.Exercise enum
- ``{"$currency": "USD"}``           -> ql.Currency
- ``{"$settlementtype": "CASH"}``    -> ql.Settlement enum
- ``{"$settlementmethod": "PHYSICALOTC"}`` -> ql.Settlement enum
- ``{"$barriertype": "DOWNIN"}``     -> ql.Barrier enum
- ``{"$averagetype": "ARITHMETIC"}`` -> ql.Average enum
- ``{"$position": "LONG"}``          -> ql.Position enum
- ``{"$capfloortype": "CAP"}``       -> ql.CapFloor type int
- ``{"$protectionside": "BUYER"}``   -> ql.Protection enum
- ``{"$call": {...payload...}}``     -> nested BUILD (inline object, not stored)
- ``"{alias}"`` (plain string)       -> object stored under that alias in the
                                        session repository (reference syntax
                                        ported from DiffFusionServerMcp.jl)

Plain scalars, lists and dicts pass through (recursively converted). The
``constructor`` of a payload is either a simple name (resolved as
``ql.<name>``) or a full Python expression evaluated in a namespace
containing ``ql``, all converter functions of ``quantlib_mcp.converters``
(e.g. ``qSettlementType("CASH")``, ``qHestonProcessDiscretization("REFLECTION")``),
and ``eval_date`` (the session's evaluation date, when operating in a
session), with builtins removed. Converters without a dedicated ``$``
wrapper are used through these constructor expressions.
"""

import re

import QuantLib as ql

from .converters.asianoptions import qAverageType
from .converters.barrieroptions import qBarrierType, qDoubleBarrierType, qPartialBarrierRange
from .converters.basketoptions import qOperatorSplittingSpreadEngineOrder
from .converters.bonds import qBondPriceType, qCallabilityType
from .converters.calendars import qCalendar, qJointCalendarRule
from .converters.calibrationhelpers import qBlackCalibrationHelperErrorType
from .converters.capfloor import qCapFloorType
from .converters.cashflows import (
    qDurationType,
    qRateAveragingType,
    qStubIndexSelectionConvention,
    qTimingAdjustmentType,
    qYieldCurveModel,
)
from .converters.credit import qProtectionSide
from .converters.creditdefaultswap import (
    qCreditDefaultSwapPricingModel,
    qIsdaCdsEngineAccrualBias,
    qIsdaCdsEngineForwardsInCouponPeriod,
    qIsdaCdsEngineNumericalFix,
)
from .converters.currencies import qCurrency
from .converters.dates import (
    qBusinessDayConvention,
    qDate,
    qFrequency,
    qPeriod,
    qTimeUnit,
    qWeekday,
    xDate,
)
from .converters.daycounters import qDayCounter
from .converters.exchangerates import qExchangeRateType
from .converters.exercise import qExerciseType
from .converters.fra import qPosition
from .converters.futures import (
    qDiscountingPerpetualFuturesEngineInterpolationType,
    qPerpetualFuturesFundingType,
    qPerpetualFuturesPayoffType,
)
from .converters.gaussian1dmodel import qGaussian1dProbabilities
from .converters.inflation import qCPIInterpolationType, qYoYInflationCapFloorType
from .converters.localvolatilities import qFixedLocalVolSurfaceExtrapolation
from .converters.money import qMoneyConversionType
from .converters.optimizers import qEndCriteriaType, qResetScheme
from .converters.options import (
    qAnalyticHestonComplexLogFormula,
    qAnalyticPTDHestonComplexLogFormula,
    qAnalyticRoughHestonApproximation,
    qBinomialEngineType,
    qCashDividendModel,
    qDeltaVolQuoteAtmType,
    qDeltaVolQuoteDeltaType,
    qFdBlackScholesCashDividendModel,
    qFdmSchemeDesc,
    qFdmSchemeType,
    qLsmBasisSystemPolynomialType,
    qMCTraits,
    qQdFpFixedPointEquation,
    qQdFpIterationScheme,
    qQdPlusSolverType,
)
from .converters.payoffs import qOptionType
from .converters.ratehelpers import qFuturesType, qPillarChoice
from .converters.scheduler import qDateGenerationRule
from .converters.stochasticprocess import qGJRGARCHProcessDiscretization, qHestonProcessDiscretization
from .converters.swap import qMtMCrossCurrencyBasisSwapType, qSwapType
from .converters.swaption import qCashAnnuityModel, qSettlementMethod, qSettlementType, qSwaptionPriceType
from .converters.termstructures import qCompounding
from .converters.volatilities import qBlackVolTimeExtrapolation, qVolatilityType
from .repository import entry_typename

VALUE_WRAPPERS = (
    "$date",
    "$today",
    "$period",
    "$daycounter",
    "$calendar",
    "$frequency",
    "$timeunit",
    "$weekday",
    "$bdc",
    "$compounding",
    "$optiontype",
    "$dategenerationrule",
    "$exercisetype",
    "$currency",
    "$settlementtype",
    "$settlementmethod",
    "$barriertype",
    "$averagetype",
    "$position",
    "$capfloortype",
    "$protectionside",
    "$call",
)

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_REF = re.compile(r"^\{(.+)\}$")

# Namespace for constructor expressions: the QuantLib module plus all
# converter functions. Builtins are removed at eval time.
_EVAL_NAMESPACE = {
    "ql": ql,
    "QuantLib": ql,
    "qDate": qDate,
    "qPeriod": qPeriod,
    "qDayCounter": qDayCounter,
    "qCalendar": qCalendar,
    "qFrequency": qFrequency,
    "qTimeUnit": qTimeUnit,
    "qWeekday": qWeekday,
    "qBusinessDayConvention": qBusinessDayConvention,
    "qCompounding": qCompounding,
    "qOptionType": qOptionType,
    "qDateGenerationRule": qDateGenerationRule,
    "qJointCalendarRule": qJointCalendarRule,
    "qExerciseType": qExerciseType,
    "qCurrency": qCurrency,
    "qSettlementType": qSettlementType,
    "qSettlementMethod": qSettlementMethod,
    "qSwaptionPriceType": qSwaptionPriceType,
    "qCashAnnuityModel": qCashAnnuityModel,
    "qCapFloorType": qCapFloorType,
    "qProtectionSide": qProtectionSide,
    "qCreditDefaultSwapPricingModel": qCreditDefaultSwapPricingModel,
    "qIsdaCdsEngineNumericalFix": qIsdaCdsEngineNumericalFix,
    "qIsdaCdsEngineAccrualBias": qIsdaCdsEngineAccrualBias,
    "qIsdaCdsEngineForwardsInCouponPeriod": qIsdaCdsEngineForwardsInCouponPeriod,
    "qDurationType": qDurationType,
    "qRateAveragingType": qRateAveragingType,
    "qTimingAdjustmentType": qTimingAdjustmentType,
    "qYieldCurveModel": qYieldCurveModel,
    "qStubIndexSelectionConvention": qStubIndexSelectionConvention,
    "qBondPriceType": qBondPriceType,
    "qCallabilityType": qCallabilityType,
    "qPillarChoice": qPillarChoice,
    "qFuturesType": qFuturesType,
    "qPosition": qPosition,
    "qSwapType": qSwapType,
    "qMtMCrossCurrencyBasisSwapType": qMtMCrossCurrencyBasisSwapType,
    "qMoneyConversionType": qMoneyConversionType,
    "qExchangeRateType": qExchangeRateType,
    "qAverageType": qAverageType,
    "qBarrierType": qBarrierType,
    "qPartialBarrierRange": qPartialBarrierRange,
    "qDoubleBarrierType": qDoubleBarrierType,
    "qOperatorSplittingSpreadEngineOrder": qOperatorSplittingSpreadEngineOrder,
    "qBlackCalibrationHelperErrorType": qBlackCalibrationHelperErrorType,
    "qPerpetualFuturesPayoffType": qPerpetualFuturesPayoffType,
    "qPerpetualFuturesFundingType": qPerpetualFuturesFundingType,
    "qDiscountingPerpetualFuturesEngineInterpolationType": qDiscountingPerpetualFuturesEngineInterpolationType,
    "qGaussian1dProbabilities": qGaussian1dProbabilities,
    "qCPIInterpolationType": qCPIInterpolationType,
    "qYoYInflationCapFloorType": qYoYInflationCapFloorType,
    "qFixedLocalVolSurfaceExtrapolation": qFixedLocalVolSurfaceExtrapolation,
    "qEndCriteriaType": qEndCriteriaType,
    "qResetScheme": qResetScheme,
    "qCashDividendModel": qCashDividendModel,
    "qBinomialEngineType": qBinomialEngineType,
    "qMCTraits": qMCTraits,
    "qLsmBasisSystemPolynomialType": qLsmBasisSystemPolynomialType,
    "qAnalyticHestonComplexLogFormula": qAnalyticHestonComplexLogFormula,
    "qAnalyticPTDHestonComplexLogFormula": qAnalyticPTDHestonComplexLogFormula,
    "qAnalyticRoughHestonApproximation": qAnalyticRoughHestonApproximation,
    "qFdmSchemeType": qFdmSchemeType,
    "qFdmSchemeDesc": qFdmSchemeDesc,
    "qFdBlackScholesCashDividendModel": qFdBlackScholesCashDividendModel,
    "qQdPlusSolverType": qQdPlusSolverType,
    "qQdFpFixedPointEquation": qQdFpFixedPointEquation,
    "qQdFpIterationScheme": qQdFpIterationScheme,
    "qDeltaVolQuoteDeltaType": qDeltaVolQuoteDeltaType,
    "qDeltaVolQuoteAtmType": qDeltaVolQuoteAtmType,
    "qHestonProcessDiscretization": qHestonProcessDiscretization,
    "qGJRGARCHProcessDiscretization": qGJRGARCHProcessDiscretization,
    "qBlackVolTimeExtrapolation": qBlackVolTimeExtrapolation,
    "qVolatilityType": qVolatilityType,
}


def resolve_constructor(constructor: str, evaluation_date: ql.Date | None = None):
    """Resolve a constructor name or expression to a QuantLib object/callable.

    Simple identifiers are resolved as ``ql.<name>`` unless they name a
    variable of the evaluation namespace itself (e.g. ``eval_date`` or a
    converter function); anything else is evaluated as a Python expression
    in that namespace (builtins removed), which also contains ``eval_date``
    — the session's evaluation date — when one is provided. Raises whatever
    eval/attribute access raises.
    """
    name = constructor.strip()
    namespace = dict(_EVAL_NAMESPACE)
    if evaluation_date is not None:
        namespace["eval_date"] = evaluation_date
    expr = f"ql.{name}" if _IDENTIFIER.match(name) and name not in namespace else name
    return eval(expr, {"__builtins__": {}}, namespace)


def _apply_wrapper(key: str, raw, repo, evaluation_date: ql.Date | None = None) -> object:
    if key == "$date":
        return qDate(raw)
    if key == "$today":
        return evaluation_date if evaluation_date is not None else ql.Date.todaysDate()
    if key == "$period":
        return qPeriod(raw)
    if key == "$daycounter":
        return qDayCounter(raw)
    if key == "$calendar":
        return qCalendar(raw)
    if key == "$frequency":
        return qFrequency(raw)
    if key == "$timeunit":
        return qTimeUnit(raw)
    if key == "$weekday":
        return qWeekday(raw)
    if key == "$bdc":
        return qBusinessDayConvention(raw)
    if key == "$compounding":
        return qCompounding(raw)
    if key == "$optiontype":
        return qOptionType(raw)
    if key == "$dategenerationrule":
        return qDateGenerationRule(raw)
    if key == "$exercisetype":
        return qExerciseType(raw)
    if key == "$currency":
        return qCurrency(raw)
    if key == "$settlementtype":
        return qSettlementType(raw)
    if key == "$settlementmethod":
        return qSettlementMethod(raw)
    if key == "$barriertype":
        return qBarrierType(raw)
    if key == "$averagetype":
        return qAverageType(raw)
    if key == "$position":
        return qPosition(raw)
    if key == "$capfloortype":
        return qCapFloorType(raw)
    if key == "$protectionside":
        return qProtectionSide(raw)
    if key == "$call":
        return build_object(raw, repo, evaluation_date)
    raise ValueError(
        f"Unknown value wrapper '{key}'. Valid wrappers are: {', '.join(VALUE_WRAPPERS)}"
    )


def convert_value(value, repo, evaluation_date: ql.Date | None = None):
    """Recursively convert a JSON payload value to a QuantLib-friendly value.

    ``repo`` is the session repository (alias -> entry dict) used to resolve
    ``{alias}`` references; ``evaluation_date`` is the session's evaluation
    date used by the ``$today`` wrapper and ``eval_date`` expressions.
    Raises ValueError with a self-describing message on unknown wrappers or
    references.
    """
    if isinstance(value, str):
        m = _REF.match(value.strip())
        if m:
            alias = m.group(1).strip()
            if alias not in repo:
                raise ValueError(
                    f"Unknown reference '{{{alias}}}': alias not found in the session "
                    f"repository. Post the object first (post_object_tool) or check "
                    f"list_aliases."
                )
            return repo[alias]["object"]
        return value
    if isinstance(value, dict):
        if len(value) == 1:
            key = next(iter(value))
            if isinstance(key, str) and key.startswith("$"):
                return _apply_wrapper(key, value[key], repo, evaluation_date)
        return {k: convert_value(v, repo, evaluation_date) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [convert_value(v, repo, evaluation_date) for v in value]
    return value


def build_object(payload, repo, evaluation_date: ql.Date | None = None):
    """Build a QuantLib object from a JSON payload (the BUILD operation).

    Payload shape::

        {
          "typename": "QuantLib.FlatForward",   # optional, documentary
          "constructor": "FlatForward",          # name or expression (required)
          "args": [...],                         # optional positional args
          "kwargs": {...}                        # optional keyword args
        }

    ``evaluation_date`` is the session's evaluation date: it feeds the
    ``$today`` wrapper and the ``eval_date`` variable available to
    constructor expressions. Raises ValueError (self-describing) on invalid
    payloads; eval and QuantLib errors propagate for the caller to wrap.
    """
    if not isinstance(payload, dict):
        raise ValueError(
            f"BUILD payload must be a JSON object with a 'constructor' key, "
            f"got: {payload!r}. Use operation=COPY to store a plain JSON value."
        )
    if "constructor" not in payload:
        raise ValueError(
            f"BUILD payload has no 'constructor' key: {payload!r}. "
            f"Use operation=COPY to store a plain JSON value."
        )
    constructor = payload["constructor"]
    if not isinstance(constructor, str) or not constructor.strip():
        raise ValueError(f"the 'constructor' key must be a non-empty string, got: {constructor!r}")
    args = payload.get("args") or []
    kwargs = payload.get("kwargs") or {}
    if not isinstance(args, list):
        raise ValueError(f"'args' must be a list, got: {args!r}")
    if not isinstance(kwargs, dict):
        raise ValueError(f"'kwargs' must be an object, got: {kwargs!r}")

    target = resolve_constructor(constructor, evaluation_date)
    cargs = [convert_value(a, repo, evaluation_date) for a in args]
    ckwargs = {k: convert_value(v, repo, evaluation_date) for k, v in kwargs.items()}
    if callable(target):
        return target(*cargs, **ckwargs)
    if cargs or ckwargs:
        raise ValueError(
            f"constructor expression {constructor!r} evaluated to a non-callable "
            f"{entry_typename(target)} but args/kwargs were given"
        )
    return target


def jsonify_result(value):
    """Convert a method-call result to a JSON-serialisable value.

    QuantLib dates become ISO strings, periods their notation string, day
    counters and calendars their display names; unknown objects fall back to
    a ``{"typename", "repr"}`` dictionary (QuantLib has no round-trip
    serialiser like DiffFusion.jl's).
    """
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, ql.Date):
        return xDate(value)
    if isinstance(value, ql.Period):
        return str(value)
    if isinstance(value, ql.DayCounter):
        return value.name()
    if isinstance(value, ql.Calendar):
        return value.name()
    if isinstance(value, (list, tuple)):
        return [jsonify_result(v) for v in value]
    if isinstance(value, dict):
        return {k: jsonify_result(v) for k, v in value.items()}
    return {"typename": entry_typename(value), "repr": str(value)}
