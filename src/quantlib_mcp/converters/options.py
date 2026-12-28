"""Option engine converters.

The dictionaries are copied verbatim from ``quantlib_xloil/options.py`` in the
QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork:

- the ``xloil`` Excel layer is not copied; invalid values raise a ValueError
  listing all valid keys; UNKNOWN sentinel keys are kept but excluded from
  lookup,
- the fork's ``QL_FOURIER_INTEGRATION`` / ``_qAnalyticHestonEngineIntegration``
  are not copied: they resolve to integration *functions*
  (``ql.FourierIntegration.simpson`` etc.), which are passed via constructor
  expressions in the MCP server rather than converted from strings,
- ``QL_BINOMIAL_ENGINE_TYPE`` and ``QL_MC_TRAITS`` map to the plain strings
  the fork's engine-builder functions expect (e.g. "coxrossrubinstein"),
- ``QL_FDM_SCHEME_DESC`` and ``QL_QD_FP_ITERATION_SCHEME`` map to instances
  created at module import (as in the fork).
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_CASH_DIVIDEND_MODEL = {
    "SPOT": ql.CashDividendEuropeanEngine.Spot,
    "ESCROWED": ql.CashDividendEuropeanEngine.Escrowed,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_BINOMIAL_ENGINE_TYPE = {
    "COXROSSRUBINSTEIN": "coxrossrubinstein",
    "CRR": "coxrossrubinstein",
    "JARROWRUDD": "jarrowrudd",
    "JR": "jarrowrudd",
    "EQP": "eqp",
    "JOSHI4": "joshi4",
    "J4": "joshi4",
    "LEISENREIMER": "leisenreimer",
    "LR": "leisenreimer",
    "TIAN": "tian",
    "TRIGEORGIS": "trigeorgis",
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_MC_TRAITS = {
    "LD": "lowdiscrepancy",
    "LOWDISCREPANCY": "lowdiscrepancy",
    "PR": "pseudorandom",
    "PSEUDORANDOM": "pseudorandom",
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_LSM_BASIS_SYSTEM_POLYNOMIAL_TYPE = {
    "CHEBYSHEV": ql.LsmBasisSystem.Chebyshev,
    "CHEBYSHEV2ND": ql.LsmBasisSystem.Chebyshev2nd,
    "HERMITE": ql.LsmBasisSystem.Hermite,
    "HYPERBOLIC": ql.LsmBasisSystem.Hyperbolic,
    "LAGUERRE": ql.LsmBasisSystem.Laguerre,
    "LEGENDRE": ql.LsmBasisSystem.Legendre,
    "MONOMIAL": ql.LsmBasisSystem.Monomial,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_ANALYTIC_HESTON_COMPLEX_LOG_FORMULA = {
    "ANDERSENPITERBARG": ql.AnalyticHestonEngine.AndersenPiterbarg,
    "ANDERSENPITERBARGOPTCV": ql.AnalyticHestonEngine.AndersenPiterbargOptCV,
    "ANGLEDCONTOUR": ql.AnalyticHestonEngine.AngledContour,
    "ANGLEDCONTOURNOCV": ql.AnalyticHestonEngine.AngledContourNoCV,
    "ASYMPTOTICCHF": ql.AnalyticHestonEngine.AsymptoticChF,
    "BRANCHCORRECTION": ql.AnalyticHestonEngine.BranchCorrection,
    "GATHERAL": ql.AnalyticHestonEngine.Gatheral,
    "OPTIMALCV": ql.AnalyticHestonEngine.OptimalCV,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_ANALYTIC_PTD_HESTON_COMPLEX_LOG_FORMULA = {
    "ANDERSENPITERBARG": ql.AnalyticPTDHestonEngine.AndersenPiterbarg,
    "GATHERAL": ql.AnalyticPTDHestonEngine.Gatheral,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_ANALYTIC_ROUGH_HESTON_APPROXIMATION = {
    "ADAMSPREDICTORCORRECTOR": ql.AnalyticRoughHestonEngine.AdamsPredictorCorrector,
    "PADE": ql.AnalyticRoughHestonEngine.Pade,
    "LIFTED": ql.AnalyticRoughHestonEngine.Lifted,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_FDM_SCHEME_TYPE = {
    "CRAIGSNEYD": ql.FdmSchemeDesc.CraigSneydType,
    "CRANKNICOLSON": ql.FdmSchemeDesc.CrankNicolsonType,
    "DOUGLAS": ql.FdmSchemeDesc.DouglasType,
    "EXPLICITEULER": ql.FdmSchemeDesc.ExplicitEulerType,
    "HUNDSDORFER": ql.FdmSchemeDesc.HundsdorferType,
    "IMPLICITEULER": ql.FdmSchemeDesc.ImplicitEulerType,
    "METHODOFLINES": ql.FdmSchemeDesc.MethodOfLinesType,
    "MODIFIEDCRAIGSNEYD": ql.FdmSchemeDesc.ModifiedCraigSneydType,
    "TRBDF2": ql.FdmSchemeDesc.TrBDF2Type,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_FDM_SCHEME_DESC = {
    "CRAIGSNEYD": ql.FdmSchemeDesc.CraigSneyd(),
    "CRANKNICOLSON": ql.FdmSchemeDesc.CrankNicolson(),
    "DOUGLAS": ql.FdmSchemeDesc.Douglas(),
    "EXPLICITEULER": ql.FdmSchemeDesc.ExplicitEuler(),
    "HUNDSDORFER": ql.FdmSchemeDesc.Hundsdorfer(),
    "IMPLICITEULER": ql.FdmSchemeDesc.ImplicitEuler(),
    "METHODOFLINES": ql.FdmSchemeDesc.MethodOfLines(),
    "MODIFIEDCRAIGSNEYD": ql.FdmSchemeDesc.ModifiedCraigSneyd(),
    "MODIFIEDHUNDSDORFER": ql.FdmSchemeDesc.ModifiedHundsdorfer(),
    "TRBDF2": ql.FdmSchemeDesc.TrBDF2(),
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_FD_BLACK_SCHOLES_CASH_DIVIDEND_MODEL = {
    "ESCROWED": ql.FdBlackScholesVanillaEngine.Escrowed,
    "SPOT": ql.FdBlackScholesVanillaEngine.Spot,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_QD_PLUS_SOLVER_TYPE = {
    "BRENT": ql.QdPlusAmericanEngine.Brent,
    "HALLEY": ql.QdPlusAmericanEngine.Halley,
    "NEWTON": ql.QdPlusAmericanEngine.Newton,
    "RIDDER": ql.QdPlusAmericanEngine.Ridder,
    "SUPERHALLEY": ql.QdPlusAmericanEngine.SuperHalley,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_QD_FP_FIXED_POINT_EQUATION = {
    "AUTO": ql.QdFpAmericanEngine.Auto,
    "FP_A": ql.QdFpAmericanEngine.FP_A,
    "FP_B": ql.QdFpAmericanEngine.FP_B,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_QD_FP_ITERATION_SCHEME = {
    "FAST": ql.QdFpAmericanEngine.fastScheme(),
    "ACCURATE": ql.QdFpAmericanEngine.accurateScheme(),
    "HIGH_PRECISION": ql.QdFpAmericanEngine.highPrecisionScheme(),
}

QL_DELTA_VOL_QUOTE_DELTA_TYPE = {
    "FWD": ql.DeltaVolQuote.Fwd,
    "PAFWD": ql.DeltaVolQuote.PaFwd,
    "PASPOT": ql.DeltaVolQuote.PaSpot,
    "SPOT": ql.DeltaVolQuote.Spot,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_DELTA_VOL_QUOTE_ATM_TYPE = {
    "ATMDELTANEUTRAL": ql.DeltaVolQuote.AtmDeltaNeutral,
    "ATMFWD": ql.DeltaVolQuote.AtmFwd,
    "ATMGAMMAMAX": ql.DeltaVolQuote.AtmGammaMax,
    "ATMNULL": ql.DeltaVolQuote.AtmNull,
    "ATMPUTCALL50": ql.DeltaVolQuote.AtmPutCall50,
    "ATMSPOT": ql.DeltaVolQuote.AtmSpot,
    "ATMVEGAMAX": ql.DeltaVolQuote.AtmVegaMax,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qCashDividendModel(s: str) -> int:
    return enum_value(s, QL_CASH_DIVIDEND_MODEL, type_name="cash dividend model")


def _qBinomialEngineType(s: str) -> str:
    return enum_value(s, QL_BINOMIAL_ENGINE_TYPE, type_name="binomial engine type")


def _qMCTraits(s: str) -> str:
    return enum_value(s, QL_MC_TRAITS, type_name="Monte Carlo traits")


def _qLsmBasisSystemPolynomialType(s: str) -> int:
    return enum_value(s, QL_LSM_BASIS_SYSTEM_POLYNOMIAL_TYPE, type_name="LSM basis system polynomial type")


def _qAnalyticHestonComplexLogFormula(s: str) -> int:
    return enum_value(s, QL_ANALYTIC_HESTON_COMPLEX_LOG_FORMULA, type_name="analytic Heston complex log formula")


def _qAnalyticPTDHestonComplexLogFormula(s: str) -> int:
    return enum_value(s, QL_ANALYTIC_PTD_HESTON_COMPLEX_LOG_FORMULA, type_name="analytic PTD Heston complex log formula")


def _qAnalyticRoughHestonApproximation(s: str) -> int:
    return enum_value(s, QL_ANALYTIC_ROUGH_HESTON_APPROXIMATION, type_name="analytic rough Heston approximation")


def _qFdmSchemeType(s: str) -> int:
    return enum_value(s, QL_FDM_SCHEME_TYPE, type_name="FDM scheme type")


def _qFdmSchemeDesc(s: str) -> int:
    return enum_value(s, QL_FDM_SCHEME_DESC, type_name="FDM scheme description")


def _qFdBlackScholesCashDividendModel(s: str) -> int:
    return enum_value(s, QL_FD_BLACK_SCHOLES_CASH_DIVIDEND_MODEL, type_name="FD Black-Scholes cash dividend model")


def _qQdPlusSolverType(s: str) -> int:
    return enum_value(s, QL_QD_PLUS_SOLVER_TYPE, type_name="QD+ solver type")


def _qQdFpFixedPointEquation(s: str) -> int:
    return enum_value(s, QL_QD_FP_FIXED_POINT_EQUATION, type_name="QD+ fixed point equation")


def _qQdFpIterationScheme(s: str) -> int:
    return enum_value(
        s,
        QL_QD_FP_ITERATION_SCHEME,
        value_type=type(ql.QdFpAmericanEngine.accurateScheme()),
        type_name="QD+ iteration scheme",
    )


def _qDeltaVolQuoteDeltaType(s: str) -> int:
    return enum_value(s, QL_DELTA_VOL_QUOTE_DELTA_TYPE, type_name="delta vol quote delta type")


def _qDeltaVolQuoteAtmType(s: str) -> int:
    return enum_value(s, QL_DELTA_VOL_QUOTE_ATM_TYPE, type_name="delta vol quote ATM type")


def qCashDividendModel(s: str) -> int:
    """Convert a cash dividend model string (e.g. 'SPOT') to a ql.CashDividendEuropeanEngine enum."""
    return _qCashDividendModel(s)


def qBinomialEngineType(s: str) -> str:
    """Convert a binomial engine type string (e.g. 'CRR') to the engine name string."""
    return _qBinomialEngineType(s)


def qMCTraits(s: str) -> str:
    """Convert an MC traits string (e.g. 'LD') to the traits name string."""
    return _qMCTraits(s)


def qLsmBasisSystemPolynomialType(s: str) -> int:
    """Convert a polynomial type string (e.g. 'MONOMIAL') to a ql.LsmBasisSystem enum."""
    return _qLsmBasisSystemPolynomialType(s)


def qAnalyticHestonComplexLogFormula(s: str) -> int:
    """Convert a complex log formula string (e.g. 'GATHERAL') to a ql.AnalyticHestonEngine enum."""
    return _qAnalyticHestonComplexLogFormula(s)


def qAnalyticPTDHestonComplexLogFormula(s: str) -> int:
    """Convert a complex log formula string (e.g. 'GATHERAL') to a ql.AnalyticPTDHestonEngine enum."""
    return _qAnalyticPTDHestonComplexLogFormula(s)


def qAnalyticRoughHestonApproximation(s: str) -> int:
    """Convert an approximation string (e.g. 'PADE') to a ql.AnalyticRoughHestonEngine enum."""
    return _qAnalyticRoughHestonApproximation(s)


def qFdmSchemeType(s: str) -> int:
    """Convert an FDM scheme type string (e.g. 'DOUGLAS') to a ql.FdmSchemeDesc type enum."""
    return _qFdmSchemeType(s)


def qFdmSchemeDesc(s: str) -> int:
    """Convert an FDM scheme description string (e.g. 'DOUGLAS') to a ql.FdmSchemeDesc instance."""
    return _qFdmSchemeDesc(s)


def qFdBlackScholesCashDividendModel(s: str) -> int:
    """Convert a dividend model string (e.g. 'ESCROWED') to a ql.FdBlackScholesVanillaEngine enum."""
    return _qFdBlackScholesCashDividendModel(s)


def qQdPlusSolverType(s: str) -> int:
    """Convert a solver type string (e.g. 'NEWTON') to a ql.QdPlusAmericanEngine enum."""
    return _qQdPlusSolverType(s)


def qQdFpFixedPointEquation(s: str) -> int:
    """Convert a fixed point equation string (e.g. 'FP_A') to a ql.QdFpAmericanEngine enum."""
    return _qQdFpFixedPointEquation(s)


def qQdFpIterationScheme(s: str) -> int:
    """Convert an iteration scheme string (e.g. 'ACCURATE') to a ql.QdFpIterationScheme instance."""
    return _qQdFpIterationScheme(s)


def qDeltaVolQuoteDeltaType(s: str) -> int:
    """Convert a delta type string (e.g. 'SPOT') to a ql.DeltaVolQuote enum."""
    return _qDeltaVolQuoteDeltaType(s)


def qDeltaVolQuoteAtmType(s: str) -> int:
    """Convert an ATM type string (e.g. 'ATMSPOT') to a ql.DeltaVolQuote enum."""
    return _qDeltaVolQuoteAtmType(s)
