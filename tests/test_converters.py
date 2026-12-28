"""Tests for the converter layer and the tool boundary.

Exercises the two design principles:
- coarse, stateless tools with ISO/JSON values at the boundary,
- self-describing errors that enumerate the valid options.
"""

import pytest
import QuantLib as ql

from quantlib_mcp.converters import calendars as CAL
from quantlib_mcp.converters import dates as D
from quantlib_mcp.converters import daycounters as DC
from quantlib_mcp.converters import (
    asianoptions,
    barrieroptions,
    basketoptions,
    bonds,
    calibrationhelpers,
    capfloor,
    cashflows,
    credit,
    creditdefaultswap,
    currencies,
    exchangerates,
    exercise,
    fra,
    futures,
    gaussian1dmodel,
    inflation,
    localvolatilities,
    money,
    optimizers,
    options,
    payoffs,
    ratehelpers,
    scheduler,
    stochasticprocess,
    swap,
    swaption,
    termstructures,
    volatilities,
)


# --- ISO dates at the boundary -------------------------------------------


def test_iso_date_parse_and_roundtrip():
    d = D.qDate("2026-12-27")
    assert isinstance(d, ql.Date)
    assert (d.year(), d.month(), d.dayOfMonth()) == (2026, 12, 27)
    assert D.xDate(d) == "2026-12-27"


def test_invalid_date_raises_valueerror():
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        D.qDate("27.12.2026")


def test_invalid_calendar_date_raises_valueerror():
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        D.qDate("2026-13-01")


# --- periods ---------------------------------------------------------------


def test_period_parsing():
    p = D.qPeriod("3M")
    assert p.length() == 3
    assert p.units() == ql.Months


def test_invalid_period_raises_helpful_error():
    with pytest.raises(ValueError) as excinfo:
        D.qPeriod("3X")
    msg = str(excinfo.value)
    # the error lists accepted notation examples
    assert "3M" in msg and "1Y" in msg and "90D" in msg


# --- day counters ----------------------------------------------------------


def test_daycounter_aliasing():
    for alias in ("ACT/360", "ACTUAL360", "ACTUAL/360"):
        assert DC.qDayCounter(alias).name() == "Actual/360"


def test_thirty360_year_fraction_is_exactly_one():
    dc = DC.qDayCounter("30/360")
    yf = dc.yearFraction(D.qDate("2026-01-31"), D.qDate("2027-01-31"))
    assert yf == 1.0


def test_daycounter_error_lists_valid_values():
    with pytest.raises(ValueError) as excinfo:
        DC.qDayCounter("ACT/252")
    assert "ACTUAL36525" in str(excinfo.value)


# --- calendars -------------------------------------------------------------


def test_calendar_error_lists_valid_values():
    with pytest.raises(ValueError) as excinfo:
        CAL.qCalendar("TAARGET")
    assert "TARGET" in str(excinfo.value)


def test_calendar_aliasing():
    # In QuantLib >= 1.44 no Germany market is named plain "Germany" anymore
    # (default market: "Frankfurt stock exchange"); the aliasing property —
    # both spellings resolve to the same calendar — is what matters here.
    germany = CAL.qCalendar("GERMANY")
    frankfurt = CAL.qCalendar("FRANKFURT STOCK EXCHANGE")
    assert germany.name() == frankfurt.name()
    assert germany.name() == ql.Germany().name()


def test_is_business_day_target():
    cal = CAL.qCalendar("TARGET")
    assert not cal.isBusinessDay(D.qDate("2026-12-27"))  # Sunday
    assert cal.isBusinessDay(D.qDate("2026-12-28"))  # Monday


# --- ported enum converters (fork modules) ---------------------------------
#
# Each entry: (converter function, valid input, expected value). Instance-
# returning converters (currencies, FDM scheme descriptions, QD+ iteration
# schemes, calendars) are tested separately below.

ENUM_CONVERTER_CASES = [
    (scheduler.qDateGenerationRule, "BACKWARD", ql.DateGeneration.Backward),
    (scheduler.qDateGenerationRule, "TwentiethIMM", ql.DateGeneration.TwentiethIMM),
    (CAL.qJointCalendarRule, "JOINBUSINESSDAYS", ql.JoinBusinessDays),
    (CAL.qJointCalendarRule, "JOINHOLIDAYS", ql.JoinHolidays),
    (swaption.qSettlementType, "CASH", ql.Settlement.Cash),
    (swaption.qSettlementType, "PHYSICAL", ql.Settlement.Physical),
    (swaption.qSettlementMethod, "PHYSICALOTC", ql.Settlement.PhysicalOTC),
    (swaption.qSettlementMethod, "COLLATERALIZEDCASHPRICE", ql.Settlement.CollateralizedCashPrice),
    (swaption.qSwaptionPriceType, "SPOT", ql.Swaption.Spot),
    (swaption.qCashAnnuityModel, "SWAPRATE", ql.BlackSwaptionEngine.SwapRate),
    (capfloor.qCapFloorType, "CAP", ql.CapFloor.Cap),
    (capfloor.qCapFloorType, "FLOOR", ql.CapFloor.Floor),
    (capfloor.qCapFloorType, "COLLAR", ql.CapFloor.Collar),
    (credit.qProtectionSide, "BUYER", ql.Protection.Buyer),
    (credit.qProtectionSide, "SELL", ql.Protection.Seller),
    (creditdefaultswap.qCreditDefaultSwapPricingModel, "ISDA", ql.CreditDefaultSwap.ISDA),
    (creditdefaultswap.qIsdaCdsEngineNumericalFix, "TAYLOR", ql.IsdaCdsEngine.Taylor),
    (creditdefaultswap.qIsdaCdsEngineAccrualBias, "HALF_DAY_BIAS", ql.IsdaCdsEngine.HalfDayBias),
    (creditdefaultswap.qIsdaCdsEngineForwardsInCouponPeriod, "PIECEWISE", ql.IsdaCdsEngine.Piecewise),
    (cashflows.qDurationType, "MODIFIED", ql.Duration.Modified),
    (cashflows.qRateAveragingType, "COMPOUND", ql.RateAveraging.Compound),
    (cashflows.qTimingAdjustmentType, "BLACK76", ql.BlackIborCouponPricer.Black76),
    (cashflows.qYieldCurveModel, "STANDARD", ql.GFunctionFactory.Standard),
    (cashflows.qStubIndexSelectionConvention, "INTERPOLATED", ql.StubIndexSelection.Interpolated),
    (bonds.qBondPriceType, "CLEAN", ql.BondPrice.Clean),
    (bonds.qBondPriceType, "DIRTY", ql.BondPrice.Dirty),
    (bonds.qCallabilityType, "PUT", ql.Callability.Put),
    (ratehelpers.qPillarChoice, "MATURITYDATE", ql.Pillar.MaturityDate),
    (ratehelpers.qFuturesType, "IMM", ql.Futures.IMM),
    (fra.qPosition, "LONG", ql.Position.Long),
    (fra.qPosition, "SHORT", ql.Position.Short),
    (swap.qSwapType, "PAYER", ql.Swap.Payer),
    (swap.qSwapType, "RECEIVER", ql.Swap.Receiver),
    (swap.qSwapType, 1, ql.Swap.Payer),
    (swap.qSwapType, -1.0, ql.Swap.Receiver),
    (swap.qMtMCrossCurrencyBasisSwapType, "PAYFXBASECURRENCY", ql.MtMCrossCurrencyBasisSwap.PayFxBaseCurrency),
    (money.qMoneyConversionType, "NO_CONVERSION", ql.Money.NoConversion),
    (exchangerates.qExchangeRateType, "DIRECT", ql.ExchangeRate.Direct),
    (exercise.qExerciseType, "EUROPEAN", ql.Exercise.European),
    (exercise.qExerciseType, "AMERICAN", ql.Exercise.American),
    (payoffs.qOptionType, "CALL", ql.Option.Call),
    (payoffs.qOptionType, "PUT", ql.Option.Put),
    (termstructures.qCompounding, "CONTINUOUS", ql.Continuous),
    (termstructures.qCompounding, "COMPOUNDEDTHENSIMPLE", ql.CompoundedThenSimple),
    (termstructures.qCompounding, "SIMPLETHENCOMPOUNDED", ql.SimpleThenCompounded),
    (asianoptions.qAverageType, "ARITHMETIC", ql.Average.Arithmetic),
    (asianoptions.qAverageType, "GEOMETRIC", ql.Average.Geometric),
    (barrieroptions.qBarrierType, "DOWNIN", ql.Barrier.DownIn),
    (barrieroptions.qBarrierType, "UI", ql.Barrier.UpIn),
    (barrieroptions.qBarrierType, "UPOUT", ql.Barrier.UpOut),
    (barrieroptions.qPartialBarrierRange, "ENDB1", ql.PartialBarrier.EndB1),
    (barrieroptions.qDoubleBarrierType, "KOKI", ql.DoubleBarrier.KOKI),
    (basketoptions.qOperatorSplittingSpreadEngineOrder, "SECOND", ql.OperatorSplittingSpreadEngine.Second),
    (calibrationhelpers.qBlackCalibrationHelperErrorType, "RELATIVEPRICE", ql.BlackCalibrationHelper.RelativePriceError),
    (futures.qPerpetualFuturesPayoffType, "INVERSE", ql.PerpetualFutures.Inverse),
    (futures.qPerpetualFuturesFundingType, "FUNDINGWITHCURRENTSPOT", ql.PerpetualFutures.FundingWithCurrentSpot),
    (futures.qDiscountingPerpetualFuturesEngineInterpolationType, "CUBICSPLINE", ql.DiscountingPerpetualFuturesEngine.CubicSpline),
    (gaussian1dmodel.qGaussian1dProbabilities, "DIGITAL", ql.Gaussian1dSwaptionEngine.Digital),
    (inflation.qCPIInterpolationType, "ASINDEX", ql.CPI.AsIndex),
    (inflation.qYoYInflationCapFloorType, "COLLAR", ql.YoYInflationCapFloor.Collar),
    (localvolatilities.qFixedLocalVolSurfaceExtrapolation, "CONSTANT", ql.FixedLocalVolSurface.ConstantExtrapolation),
    (optimizers.qEndCriteriaType, "MAX_ITERATIONS", ql.EndCriteria.MaxIterations),
    (optimizers.qResetScheme, "RESET_TO_BEST_POINT", ql.GaussianSimulatedAnnealing.ResetToBestPoint),
    (options.qCashDividendModel, "ESCROWED", ql.CashDividendEuropeanEngine.Escrowed),
    (options.qBinomialEngineType, "CRR", "coxrossrubinstein"),
    (options.qBinomialEngineType, "LEISENREIMER", "leisenreimer"),
    (options.qMCTraits, "PSEUDORANDOM", "pseudorandom"),
    (options.qMCTraits, "LD", "lowdiscrepancy"),
    (options.qLsmBasisSystemPolynomialType, "MONOMIAL", ql.LsmBasisSystem.Monomial),
    (options.qAnalyticHestonComplexLogFormula, "GATHERAL", ql.AnalyticHestonEngine.Gatheral),
    (options.qAnalyticPTDHestonComplexLogFormula, "ANDERSENPITERBARG", ql.AnalyticPTDHestonEngine.AndersenPiterbarg),
    (options.qAnalyticRoughHestonApproximation, "PADE", ql.AnalyticRoughHestonEngine.Pade),
    (options.qFdmSchemeType, "DOUGLAS", ql.FdmSchemeDesc.DouglasType),
    (options.qFdBlackScholesCashDividendModel, "SPOT", ql.FdBlackScholesVanillaEngine.Spot),
    (options.qQdPlusSolverType, "NEWTON", ql.QdPlusAmericanEngine.Newton),
    (options.qQdFpFixedPointEquation, "FP_A", ql.QdFpAmericanEngine.FP_A),
    (options.qDeltaVolQuoteDeltaType, "PAFWD", ql.DeltaVolQuote.PaFwd),
    (options.qDeltaVolQuoteAtmType, "ATMVEGAMAX", ql.DeltaVolQuote.AtmVegaMax),
    (stochasticprocess.qHestonProcessDiscretization, "REFLECTION", ql.HestonProcess.Reflection),
    (stochasticprocess.qGJRGARCHProcessDiscretization, "FULLTRUNCATION", ql.GJRGARCHProcess.FullTruncation),
    (volatilities.qBlackVolTimeExtrapolation, "LINEARVARIANCE", ql.BlackVolTimeExtrapolation.LinearVariance),
    (volatilities.qVolatilityType, "NORMAL", ql.Normal),
    (volatilities.qVolatilityType, "SHIFTEDLOGNORMAL", ql.ShiftedLognormal),
]


@pytest.mark.parametrize("func,raw,expected", ENUM_CONVERTER_CASES)
def test_ported_enum_converters(func, raw, expected):
    assert func(raw) == expected


ALL_ENUM_CONVERTERS = sorted({func for func, _, _ in ENUM_CONVERTER_CASES}, key=lambda f: f.__name__)


@pytest.mark.parametrize("func", ALL_ENUM_CONVERTERS)
def test_ported_enum_converter_errors_are_self_describing(func):
    with pytest.raises(ValueError) as excinfo:
        func("DEFINITELY_NOT_A_VALID_VALUE")
    assert "Valid values are" in str(excinfo.value)


@pytest.mark.parametrize("func", ALL_ENUM_CONVERTERS)
def test_ported_enum_converter_rejects_unknown_sentinel(func):
    # the UNKNOWN sentinel key is kept in the dictionaries but excluded from lookup
    with pytest.raises(ValueError):
        func("UNKNOWN")


# --- ported instance converters ---------------------------------------------


def test_currency_converter():
    assert currencies.qCurrency("USD").code() == "USD"
    assert currencies.qCurrency("eur").code() == "EUR"
    assert currencies.qCurrency("BTC").code() == "BTC"
    assert isinstance(currencies.qCurrency("JPY"), ql.Currency)


def test_currency_converter_error_lists_valid_codes():
    with pytest.raises(ValueError) as excinfo:
        currencies.qCurrency("XYZ")
    assert "USD" in str(excinfo.value)


def test_fdm_scheme_desc_returns_instance():
    desc = options.qFdmSchemeDesc("DOUGLAS")
    assert isinstance(desc, ql.FdmSchemeDesc)
    assert isinstance(options.qFdmSchemeDesc("TRBDF2"), ql.FdmSchemeDesc)


def test_qd_fp_iteration_scheme_returns_instance():
    scheme = options.qQdFpIterationScheme("ACCURATE")
    assert isinstance(scheme, ql.QdFpIterationScheme)
    assert isinstance(options.qQdFpIterationScheme("HIGH_PRECISION"), ql.QdFpIterationScheme)


# --- expanded calendar dictionary -------------------------------------------


def test_calendar_dictionary_covers_fork_set():
    # the fork's full set (minus the bespoke/joint class entries) was verified
    # against the bindings; the MCP dictionary keeps its adaptation aliases too
    assert len([k for k in CAL.QL_CALENDAR if k != "UNKNOWN"]) > 100


@pytest.mark.parametrize(
    "key,expected_name",
    [
        ("XETRA", "Xetra"),
        ("EUREX", "Eurex"),
        ("US_NERC", "North American Energy Reliability Council"),
        ("US_FEDERALRESERVE", "Federal Reserve Bankwire System"),
        ("UK_METALS", "London metals exchange"),
        ("ISRAEL_TASE", "Tel Aviv stock exchange"),
        ("NEWZEALAND_AUCKLAND", "New Zealand (Auckland)"),
        ("POLAND_WSE", "Warsaw stock exchange"),
        ("RUSSIA_MOEX", "Moscow exchange"),
        ("SOUTHKOREA_SETTLEMENT", "South-Korean settlement"),
        ("BRAZIL_EXCHANGE", "BOVESPA"),
        ("CHINA_IB", "China inter bank market"),
        ("ARGENTINA", "Buenos Aires stock exchange"),
        ("BOTSWANA", "Botswana"),
        ("NETHERLANDS", "TARGET"),  # proxy: no Netherlands calendar in the bindings
    ],
)
def test_expanded_calendar_entries(key, expected_name):
    assert CAL.qCalendar(key).name() == expected_name


def test_expanded_calendar_error_lists_valid_values():
    with pytest.raises(ValueError) as excinfo:
        CAL.qCalendar("TAARGET")
    msg = str(excinfo.value)
    assert "TARGET" in msg and "XETRA" in msg
