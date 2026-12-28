"""Tests for the AST-whitelist constructor evaluator (serialization.resolve_constructor).

Pins the security property: sandbox-escape constructs are rejected with
self-describing ValueErrors, while every legitimate constructor pattern
(simple names, ql attribute chains, converter calls, eval_date arithmetic,
containers, keyword args) keeps working. Also pins the audit logging.
"""

import logging

import pytest
import QuantLib as ql

from quantlib_mcp.operations import explain_constructor, post_object
from quantlib_mcp.repository import repository_session_id, delete_repository
from quantlib_mcp.serialization import build_object, resolve_constructor

EVAL_DATE = ql.Date(27, 12, 2026)

# Escape attempts demonstrated against the previous raw eval() — all must
# raise ValueError now. Each entry: (expression, fragment expected in message).
BLOCKED_EXPRESSIONS = [
    ("ql.__builtins__", "__builtins__"),
    ("qDate.__globals__['__builtins__']['__import__']('os').name", "Subscript"),
    ("().__class__.__base__.__subclasses__()", "__subclasses__"),
    ("__import__('os')", "Unknown name"),
    ("open('C:/Windows/win.ini')", "Unknown name"),
    ("eval('1+1')", "Unknown name"),
    ("ql.Date.__init__", "__init__"),
    ("ql.__dict__", "__dict__"),
    ("f'{ql}'", "JoinedStr"),
    ("[x for x in ql.__dict__]", "ListComp"),
    ("(x for x in [1, 2])", "GeneratorExp"),
    ("ql.Date(*[1, 2, 3])", "Starred"),
    ("ql.Date(**{})", "**kwargs"),
    ("{**{'a': 1}}", "Dict ** expansion"),
    ("lambda: 1", "Lambda"),
    ("ql.Date(1, 1, 2026) if True else ql.Date(2, 2, 2026)", "IfExp"),
    ("2 ** 10", "Pow"),
    ("ql.Date(1, 1, 2026) == ql.Date(1, 1, 2026)", "Compare"),
    ("True and False", "BoolOp"),
    ("not True", "Not"),
    ("(x := 1)", "NamedExpr"),
    ("ql.Date(1, 1, 2026)[0]", "Subscript"),
    ("b'bytes'", "Constant"),
    ("...", "Constant"),
]


@pytest.mark.parametrize("expr,fragment", BLOCKED_EXPRESSIONS)
def test_escape_constructs_are_rejected(expr, fragment):
    with pytest.raises(ValueError) as excinfo:
        resolve_constructor(expr, EVAL_DATE)
    assert fragment in str(excinfo.value)


def test_rejection_messages_are_self_describing():
    with pytest.raises(ValueError) as excinfo:
        resolve_constructor("__import__('os')")
    msg = str(excinfo.value)
    assert "Allowed names" in msg and "ql" in msg


def test_syntax_errors_become_valueerrors():
    with pytest.raises(ValueError, match="syntax error"):
        resolve_constructor("ql.Date(")


# --- legitimate patterns keep working -----------------------------------------


def test_simple_name_resolves_to_ql_attribute():
    assert resolve_constructor("FlatForward") is ql.FlatForward


def test_ql_attribute_chain_expression():
    obj = resolve_constructor("ql.ActualActual(ql.ActualActual.ISMA)")
    assert obj.name() == "Actual/Actual (ISMA)"


def test_eval_date_arithmetic():
    exercise = resolve_constructor("ql.EuropeanExercise(eval_date + 365)", EVAL_DATE)
    assert exercise.lastDate() == ql.Date(27, 12, 2027)
    assert resolve_constructor("eval_date - 30", EVAL_DATE) == ql.Date(27, 11, 2026)


def test_eval_date_name_alone():
    assert resolve_constructor("eval_date", EVAL_DATE) == EVAL_DATE


def test_converter_function_calls():
    assert resolve_constructor("qSettlementType('CASH')") == ql.Settlement.Cash
    assert resolve_constructor("qCurrency('EUR')").code() == "EUR"
    assert resolve_constructor("qHestonProcessDiscretization('REFLECTION')") == ql.HestonProcess.Reflection


def test_converter_keyword_argument():
    assert resolve_constructor("qDate(value='2026-12-27')") == ql.Date(27, 12, 2026)


def test_nested_calls_and_arithmetic_operators():
    assert resolve_constructor("ql.UnitedStates(ql.UnitedStates.SOFR)").name() == "SOFR fixing calendar"
    assert resolve_constructor("1000000 * 0.05") == pytest.approx(50000.0)
    assert resolve_constructor("1000000 / 4") == pytest.approx(250000.0)
    assert resolve_constructor("-1") == -1
    assert resolve_constructor("0 - 1") == -1


def test_container_literals():
    assert resolve_constructor("[1, 2, 3]") == [1, 2, 3]
    assert resolve_constructor("(1, 2)") == (1, 2)
    assert resolve_constructor("{'a': 1}") == {"a": 1}


def test_money_expression_with_nested_calls():
    money = resolve_constructor("ql.Money(1000.0, ql.USDCurrency())")
    assert money.value() == pytest.approx(1000.0)


def test_large_schedule_expression_still_builds():
    # the VanillaSwap payload pattern used across the test suite
    payload = {
        "constructor": (
            "ql.VanillaSwap(ql.Swap.Payer, 1000000.0, "
            "ql.Schedule(eval_date, eval_date + 3650, ql.Period('6M'), ql.TARGET(), "
            "ql.Following, ql.Following, ql.DateGeneration.Forward, False), "
            "0.03, ql.Thirty360(ql.Thirty360.BondBasis), "
            "ql.Schedule(eval_date, eval_date + 3650, ql.Period('6M'), ql.TARGET(), "
            "ql.Following, ql.Following, ql.DateGeneration.Forward, False), "
            "ql.Euribor6M(ql.YieldTermStructureHandle(ql.FlatForward(eval_date, 0.02, ql.Actual365Fixed()))), "
            "0.0, ql.Actual360())"
        )
    }
    swap = build_object(payload, {}, EVAL_DATE)
    assert isinstance(swap, ql.VanillaSwap)


def test_eval_date_unknown_outside_session():
    with pytest.raises(ValueError, match="eval_date"):
        resolve_constructor("eval_date + 1")


# --- operations-level behavior ---------------------------------------------------


def test_post_object_wraps_rejection_into_build_error():
    sid = repository_session_id(evaluation_date=EVAL_DATE)
    try:
        result = post_object(sid, "evil", {"constructor": "__import__('os')"})
        assert result["error_code"] == 1007
        assert "Unknown name" in result["message"]
    finally:
        delete_repository(sid)


def test_explain_constructor_reports_rejected_expression():
    result = explain_constructor("ql.__builtins__")
    assert result["found"] is False
    assert "__builtins__" in result["message"]


# --- audit logging -----------------------------------------------------------------


def test_audit_log_records_every_attempt(caplog):
    with caplog.at_level(logging.INFO, logger="quantlib_mcp.audit"):
        resolve_constructor("ql.Actual360()")
    assert any(
        "constructor expression" in r.message and "ql.Actual360()" in r.message
        for r in caplog.records
    )


def test_audit_log_warns_on_rejected_expression(caplog):
    with caplog.at_level(logging.INFO, logger="quantlib_mcp.audit"):
        with pytest.raises(ValueError):
            resolve_constructor("ql.__builtins__")
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert any("rejected constructor expression" in r.message for r in warnings)


def test_audit_log_records_build_with_session_context(caplog):
    sid = repository_session_id(evaluation_date=EVAL_DATE)
    try:
        with caplog.at_level(logging.INFO, logger="quantlib_mcp.audit"):
            post_object(sid, "dc", {"constructor": "Actual360"})
        assert any(
            "BUILD" in r.message and "dc" in r.message and sid in r.message
            for r in caplog.records
        )
    finally:
        delete_repository(sid)
