"""Tests for payload -> QuantLib conversion (serialization.py): typed
wrappers, {alias} references, eval-based constructors, result JSON-ification."""

import pytest
import QuantLib as ql

from quantlib_mcp.repository import repository_session_id, delete_repository, repository
from quantlib_mcp.serialization import (
    VALUE_WRAPPERS,
    build_object,
    convert_value,
    jsonify_result,
    resolve_constructor,
)


@pytest.fixture()
def repo():
    sid = repository_session_id()
    yield repository(sid)
    delete_repository(sid)


def test_date_wrapper(repo):
    d = convert_value({"$date": "2026-12-27"}, repo)
    assert isinstance(d, ql.Date)
    assert (d.year(), d.month(), d.dayOfMonth()) == (2026, 12, 27)


def test_today_wrapper(repo):
    d = convert_value({"$today": True}, repo)
    assert isinstance(d, ql.Date)
    assert d == ql.Date.todaysDate()


def test_today_wrapper_uses_session_evaluation_date(repo):
    session_date = ql.Date(1, 1, 2020)
    d = convert_value({"$today": True}, repo, session_date)
    assert d == session_date


def test_eval_date_variable_in_constructor_expression(repo):
    session_date = ql.Date(27, 12, 2026)
    # expression evaluating to a non-callable is stored as-is
    obj = build_object({"constructor": "eval_date"}, repo, session_date)
    assert obj == session_date
    # date arithmetic off the session date
    exercise = build_object(
        {"constructor": "ql.EuropeanExercise(eval_date + 365)"}, repo, session_date
    )
    assert exercise.lastDate() == ql.Date(27, 12, 2027)


def test_daycounter_wrapper_aliasing(repo):
    for alias in ("ACT/360", "ACTUAL360", "ACTUAL/360"):
        dc = convert_value({"$daycounter": alias}, repo)
        assert dc.name() == "Actual/360"


def test_invalid_enum_wrapper_error_is_self_describing(repo):
    with pytest.raises(ValueError) as excinfo:
        convert_value({"$daycounter": "ACT/252"}, repo)
    assert "ACTUAL36525" in str(excinfo.value)


def test_unknown_wrapper_lists_valid_wrappers(repo):
    with pytest.raises(ValueError) as excinfo:
        convert_value({"$bogus": 1}, repo)
    msg = str(excinfo.value)
    for wrapper in VALUE_WRAPPERS:
        assert wrapper in msg


def test_alias_reference_resolution(repo):
    repo["spot"] = {"object": ql.SimpleQuote(100.0), "payload": None, "typename": "QuantLib.SimpleQuote"}
    obj = convert_value("{spot}", repo)
    assert isinstance(obj, ql.SimpleQuote)
    assert obj.value() == 100.0


def test_unknown_reference_error_is_self_describing(repo):
    with pytest.raises(ValueError) as excinfo:
        convert_value("{nope}", repo)
    assert "{nope}" in str(excinfo.value)
    assert "list_aliases" in str(excinfo.value)


def test_plain_values_pass_through(repo):
    assert convert_value(0.05, repo) == 0.05
    assert convert_value("hello", repo) == "hello"
    assert convert_value([1, {"$date": "2026-12-27"}], repo)[0] == 1
    assert isinstance(convert_value([1, {"$date": "2026-12-27"}], repo)[1], ql.Date)
    assert convert_value({"a": {"$period": "3M"}}, repo)["a"].length() == 3


def test_build_simple_name_constructor(repo):
    obj = build_object({"constructor": "Actual360"}, repo)
    assert isinstance(obj, ql.Actual360)


def test_build_with_args_and_kwargs(repo):
    obj = build_object(
        {
            "constructor": "FlatForward",
            "args": [{"$today": True}, 0.05, {"$daycounter": "ACT/365"}],
        },
        repo,
    )
    assert isinstance(obj, ql.FlatForward)


def test_build_expression_constructor(repo):
    obj = build_object({"constructor": "ql.ActualActual(ql.ActualActual.ISMA)"}, repo)
    assert obj.name() == "Actual/Actual (ISMA)"


def test_build_nested_call(repo):
    obj = build_object(
        {
            "constructor": "QuoteHandle",
            "args": [{"$call": {"constructor": "SimpleQuote", "args": [42.0]}}],
        },
        repo,
    )
    assert isinstance(obj, ql.QuoteHandle)


def test_build_expression_non_callable_with_args_rejected(repo):
    with pytest.raises(ValueError, match="non-callable"):
        build_object(
            {"constructor": "ql.Actual360()", "args": [1]},
            repo,
        )


def test_build_missing_constructor_rejected(repo):
    with pytest.raises(ValueError, match="constructor"):
        build_object({"rate": 0.05}, repo)
    with pytest.raises(ValueError, match="COPY"):
        build_object([1, 2, 3], repo)


def test_resolve_constructor_unknown_name_raises(repo):
    with pytest.raises(Exception):
        resolve_constructor("NoSuchQuantLibThing")


def test_jsonify_result_dates_and_names(repo):
    assert jsonify_result(ql.Date(27, 12, 2026)) == "2026-12-27"
    assert jsonify_result(ql.Period(3, ql.Months)) == "3M"
    assert jsonify_result(ql.Actual360()) == "Actual/360"
    assert jsonify_result(ql.TARGET()) == "TARGET"
    assert jsonify_result(1.5) == 1.5
    assert jsonify_result(None) is None
    assert jsonify_result([ql.Date(27, 12, 2026)]) == ["2026-12-27"]


def test_jsonify_result_unknown_object_falls_back(repo):
    result = jsonify_result(ql.SimpleQuote(1.0))
    assert result["typename"] == "QuantLib.SimpleQuote"
    assert "repr" in result


# --- ported converters: curated wrappers and eval namespace -----------------


@pytest.mark.parametrize(
    "wrapper,raw,check",
    [
        ("$dategenerationrule", "BACKWARD", lambda v: v == ql.DateGeneration.Backward),
        ("$exercisetype", "EUROPEAN", lambda v: v == ql.Exercise.European),
        ("$currency", "USD", lambda v: isinstance(v, ql.Currency) and v.code() == "USD"),
        ("$settlementtype", "CASH", lambda v: v == ql.Settlement.Cash),
        ("$settlementmethod", "PHYSICALOTC", lambda v: v == ql.Settlement.PhysicalOTC),
        ("$barriertype", "DOWNIN", lambda v: v == ql.Barrier.DownIn),
        ("$averagetype", "GEOMETRIC", lambda v: v == ql.Average.Geometric),
        ("$position", "SHORT", lambda v: v == ql.Position.Short),
        ("$capfloortype", "COLLAR", lambda v: v == ql.CapFloor.Collar),
        ("$protectionside", "BUYER", lambda v: v == ql.Protection.Buyer),
        # $compounding now runs through the ported converter (fork's full dict)
        ("$compounding", "COMPOUNDEDTHENSIMPLE", lambda v: v == ql.CompoundedThenSimple),
        ("$optiontype", "PUT", lambda v: v == ql.Option.Put),
    ],
)
def test_ported_value_wrappers(repo, wrapper, raw, check):
    assert check(convert_value({wrapper: raw}, repo))


def test_ported_wrapper_error_is_self_describing(repo):
    with pytest.raises(ValueError) as excinfo:
        convert_value({"$settlementtype": "NOPE"}, repo)
    assert "CASH" in str(excinfo.value)


def test_converter_functions_available_in_constructor_expressions(repo):
    # converters without a dedicated $ wrapper are used via eval expressions
    assert resolve_constructor("qSettlementMethod('PHYSICALCLEARED')") == ql.Settlement.PhysicalCleared
    assert resolve_constructor("qHestonProcessDiscretization('REFLECTION')") == ql.HestonProcess.Reflection
    currency = build_object({"constructor": "qCurrency('EUR')"}, repo)
    assert isinstance(currency, ql.Currency)
    assert currency.code() == "EUR"
    # combined with ql in one expression
    cal = build_object({"constructor": "ql.UnitedStates(ql.UnitedStates.SOFR)"}, repo)
    assert cal.name() == "SOFR fixing calendar"
