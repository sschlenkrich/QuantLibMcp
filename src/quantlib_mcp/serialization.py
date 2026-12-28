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
from .repository import entry_typename, make_entry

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


AUTO_ALIAS_PREFIX = "@"
"""Reserved alias prefix for objects auto-registered from method-call results.

User posts (post_object_tool) reject aliases starting with this prefix
(ReservedAlias, error 1016), so ``@``-aliases always denote system-registered
result objects. The alias encodes provenance deterministically:
``@{parent_alias}.{method}[{index}]`` — repeat calls overwrite the same
aliases instead of growing the repository.
"""


def _try_field(errors: dict, key: str, fn):
    """Evaluate fn() defensively; on failure record the reason and return None.

    QuantLib field accessors can raise (e.g. amount()/rate()/indexFixing()
    on a floating coupon whose historical fixing is missing), so every
    flattened field goes through here: one missing fixing must not fail the
    whole result serialization.
    """
    try:
        return fn()
    except Exception as e:
        errors[key] = f"{type(e).__name__}: {e}"
        return None


def _cashflow_fields(cf, errors: dict) -> dict:
    return {
        "date": _try_field(errors, "date", lambda: xDate(cf.date())),
        "amount": _try_field(errors, "amount", lambda: float(cf.amount())),
    }


def _coupon_fields(coupon, errors: dict, evaluation_date) -> dict:
    fields = _cashflow_fields(coupon, errors)
    fields.update({
        "rate": _try_field(errors, "rate", lambda: float(coupon.rate())),
        "nominal": _try_field(errors, "nominal", lambda: float(coupon.nominal())),
        "accrualStartDate": _try_field(errors, "accrualStartDate", lambda: xDate(coupon.accrualStartDate())),
        "accrualEndDate": _try_field(errors, "accrualEndDate", lambda: xDate(coupon.accrualEndDate())),
        "accrualPeriod": _try_field(errors, "accrualPeriod", lambda: float(coupon.accrualPeriod())),
        "dayCounter": _try_field(errors, "dayCounter", lambda: coupon.dayCounter().name()),
    })
    if evaluation_date is not None:
        fields["accruedAmount"] = _try_field(
            errors, "accruedAmount", lambda: float(coupon.accruedAmount(evaluation_date))
        )
    return fields


def _flatten_cashflow(value, evaluation_date):
    """Flatten a plain ql.CashFlow; None if value is not a CashFlow."""
    if not isinstance(value, ql.CashFlow):
        return None
    errors = {}
    out = {"type": "CashFlow"}
    out.update(_cashflow_fields(value, errors))
    if errors:
        out["errors"] = errors
    return out


def _flatten_coupon(value, evaluation_date):
    """Flatten a ql.Coupon (via ql.as_coupon downcast); None if not a coupon.

    Leg elements arrive as base-class CashFlow proxies, so applicability is
    decided by the downcast, not isinstance. The isinstance guard matters:
    ql.as_coupon raises TypeError on non-CashFlow objects.
    """
    if not isinstance(value, ql.CashFlow):
        return None
    coupon = ql.as_coupon(value)
    if coupon is None:
        return None
    errors = {}
    out = {"type": "Coupon"}
    out.update(_coupon_fields(coupon, errors, evaluation_date))
    if errors:
        out["errors"] = errors
    return out


def _flatten_floating_rate_coupon(value, evaluation_date):
    """Flatten a ql.FloatingRateCoupon (via downcast); None if not one."""
    if not isinstance(value, ql.CashFlow):
        return None
    frc = ql.as_floating_rate_coupon(value)
    if frc is None:
        return None
    errors = {}
    out = {"type": "FloatingRateCoupon"}
    out.update(_coupon_fields(frc, errors, evaluation_date))
    out.update({
        "index": _try_field(errors, "index", lambda: frc.index().name()),
        "fixingDate": _try_field(errors, "fixingDate", lambda: xDate(frc.fixingDate())),
        "indexFixing": _try_field(errors, "indexFixing", lambda: float(frc.indexFixing())),
        "spread": _try_field(errors, "spread", lambda: float(frc.spread())),
        "gearing": _try_field(errors, "gearing", lambda: float(frc.gearing())),
    })
    if errors:
        out["errors"] = errors
    return out


# Ordered result flatteners, most specific first; the first flattener that
# returns a dict wins. Extending result flattening later = appending an entry
# here (mind the specificity order) plus tests pinning the output shape.
_RESULT_FLATTENERS = [
    ("floating_rate_coupon", _flatten_floating_rate_coupon),
    ("coupon", _flatten_coupon),
    ("cashflow", _flatten_cashflow),
]


def _auto_alias(origin: dict, index_path: str) -> str:
    return f"{AUTO_ALIAS_PREFIX}{origin['parent']}.{origin['method']}{index_path}"


def jsonify_result(value, repo=None, evaluation_date=None, origin=None, _index_path=""):
    """Convert a method-call result to a JSON-serialisable value.

    Resolution order:

    1. scalars pass through; ql.Date -> ISO string, ql.Period -> notation,
       ql.DayCounter/ql.Calendar -> display name;
    2. the ``_RESULT_FLATTENERS`` registry flattens known financial types
       (currently the CashFlow/Coupon/FloatingRateCoupon family) to data
       dicts — fields are extracted defensively, failures become ``null``
       plus an ``errors`` map;
    3. lists/tuples/dicts recurse (container elements get ``[i]``/``[key]``
       index paths for auto-registration aliases);
    4. any other QuantLib (SWIG) object is auto-registered in ``repo`` under
       a deterministic ``@``-prefixed alias and returned as a ``"{alias}"``
       reference string — but only when ``repo``/``origin`` are given (i.e.
       inside call_method) and the proxy owns its C++ object (``thisown``);
       non-owning proxies would dangle if their parent is deleted;
    5. everything else falls back to ``{"typename", "repr"}``.

    With ``repo=None`` (the default) this is a pure function: no
    registration happens and step 4 falls through to the fallback.
    ``evaluation_date`` feeds accruedAmount in coupon flattening;
    ``origin`` is ``{"parent": alias, "method": method}`` of the call that
    produced the result.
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
    for _name, flattener in _RESULT_FLATTENERS:
        flattened = flattener(value, evaluation_date)
        if flattened is not None:
            return flattened
    if isinstance(value, (list, tuple)):
        return [
            jsonify_result(v, repo, evaluation_date, origin, f"{_index_path}[{i}]")
            for i, v in enumerate(value)
        ]
    if isinstance(value, dict):
        return {
            k: jsonify_result(v, repo, evaluation_date, origin, f"{_index_path}[{k}]")
            for k, v in value.items()
        }
    if (
        type(value).__module__.startswith("QuantLib")
        and repo is not None
        and origin is not None
        and getattr(value, "thisown", False)
    ):
        alias = _auto_alias(origin, _index_path)
        repo[alias] = make_entry(
            value,
            None,
            entry_typename(value),
            auto=True,
            origin={
                "parent": origin["parent"],
                "method": origin["method"],
                "index": _index_path or None,
            },
        )
        return "{" + alias + "}"
    return {"typename": entry_typename(value), "repr": str(value)}
