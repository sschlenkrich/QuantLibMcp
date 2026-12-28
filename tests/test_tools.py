"""Component tests: the full workflow through the MCP tool functions
(curve -> vol -> process -> option -> price), plus introspection, method
calls, resources and the resource bridge tools."""

import pytest

from quantlib_mcp import server
from quantlib_mcp.repository import delete_repository


@pytest.fixture()
def sid():
    session_id = server.create_session()["session_id"]
    yield session_id
    delete_repository(session_id)


def _post(sid, alias, payload):
    result = server.post_object_tool(sid, alias, payload)
    assert "success_code" in result, result
    return result


def _black_scholes_workflow(sid, rate):
    """Post spot/curve/vol/process/option and price a 1y at-the-money call."""
    _post(sid, "spot", {"constructor": "SimpleQuote", "args": [100.0]})
    _post(sid, "yc", {
        "constructor": "FlatForward",
        "args": [{"$today": True}, rate, {"$daycounter": "ACT/365"}],
    })
    _post(sid, "vol", {
        "constructor": "BlackConstantVol",
        "args": [
            {"$today": True},
            {"$calendar": "NULLCALENDAR"},
            0.2,
            {"$daycounter": "ACT/365"},
        ],
    })
    _post(sid, "process", {
        "constructor": "BlackScholesProcess",
        "args": [
            {"$call": {"constructor": "QuoteHandle", "args": ["{spot}"]}},
            {"$call": {"constructor": "YieldTermStructureHandle", "args": ["{yc}"]}},
            {"$call": {"constructor": "BlackVolTermStructureHandle", "args": ["{vol}"]}},
        ],
    })
    _post(sid, "option", {
        "constructor": "VanillaOption",
        "args": [
            {"$call": {"constructor": "PlainVanillaPayoff", "args": [{"$optiontype": "CALL"}, 100.0]}},
            {"$call": {"constructor": "ql.EuropeanExercise(eval_date + 365)"}},
        ],
    })
    result = server.call_method_tool(sid, "option", "setPricingEngine", args=[
        {"$call": {"constructor": "AnalyticEuropeanEngine", "args": ["{process}"]}}
    ])
    assert "error_code" not in result, result


def test_black_scholes_workflow_npv(sid):
    _black_scholes_workflow(sid, 0.05)
    result = server.call_method_tool(sid, "option", "NPV")
    assert "error_code" not in result, result
    # classic textbook value for r = 5% (continuous), T ~ 1y
    assert result["result"] == pytest.approx(10.4506, rel=1e-2)

    delta = server.call_method_tool(sid, "option", "delta")
    assert delta["result"] == pytest.approx(0.6368, rel=2e-2)


def test_black_scholes_workflow_rate_3pct(sid):
    _black_scholes_workflow(sid, 0.03)
    result = server.call_method_tool(sid, "option", "NPV")
    # with r = 3% the correct npv is ~ 9.41 (not 10.45)
    assert result["result"] == pytest.approx(9.4134, rel=1e-2)


def test_workflow_objects_are_listed_and_gettable(sid):
    _black_scholes_workflow(sid, 0.05)
    aliases = server.list_aliases(sid)
    assert set(aliases) == {"spot", "yc", "vol", "process", "option"}
    assert aliases["option"] == "QuantLib.VanillaOption"

    got = server.get_object_tool(sid, "yc")
    assert got["typename"] == "QuantLib.FlatForward"
    assert got["payload"]["constructor"] == "FlatForward"


def test_call_method_with_wrapper_args_returns_iso_date(sid):
    _post(sid, "cal", {"constructor": "TARGET"})
    result = server.call_method_tool(
        sid, "cal", "adjust",
        args=[{"$date": "2026-12-27"}, {"$bdc": "FOLLOWING"}],
    )
    assert result["result"] == "2026-12-28"  # Sunday -> Monday, ISO string


def test_call_method_unknown_method_lists_attributes(sid):
    _post(sid, "opt", {
        "constructor": "VanillaOption",
        "args": [
            {"$call": {"constructor": "PlainVanillaPayoff", "args": [{"$optiontype": "CALL"}, 100.0]}},
            {"$call": {"constructor": "ql.EuropeanExercise(eval_date + 365)"}},
        ],
    })
    result = server.call_method_tool(sid, "opt", "NPV2")
    assert result["error_code"] == 1015
    assert "NPV" in result["message"]  # available attributes are listed


def test_call_method_alias_not_found(sid):
    result = server.call_method_tool(sid, "missing", "NPV")
    assert result["error_code"] == 1003


def test_get_version():
    import QuantLib as ql
    result = server.get_version()
    assert result["quantlib"] == ql.__version__
    assert isinstance(result["quantlib_mcp"], str) and result["quantlib_mcp"]


def test_find_constructors(sid):
    result = server.find_constructors("^FlatForward")
    assert "FlatForward" in result["constructors"]
    assert result["count"] >= 1

    bad = server.find_constructors("([")
    assert bad["error_code"] == 1014


def test_explain_constructor(sid):
    result = server.explain_constructor("FlatForward")
    assert result["found"] is True
    assert result["kind"] == "class"
    assert "FlatForward" in result["docstring"]

    missing = server.explain_constructor("NoSuchQuantLibThing")
    assert missing["found"] is False
    assert "find_constructors" in missing["message"]


def test_resources_and_bridge_tools(sid):
    listed = server.list_resources_tool()
    assert listed["count"] == 6
    assert "config://error-codes" in listed["uris"]
    assert "schema://payload-format" in listed["uris"]
    assert "example://black-scholes" in listed["uris"]

    payload_format = server.get_resource_tool("schema://payload-format")
    assert "$daycounter" in payload_format["value_wrappers"]
    assert "{alias}" in payload_format["references"]

    example = server.get_resource_tool("example://black-scholes")
    assert len(example["steps"]) >= 6

    unknown = server.get_resource_tool("bogus://x")
    assert "error" in unknown
    assert "config://error-codes" in unknown["available_uris"]


def test_delete_session(sid):
    result = server.delete_session(sid)
    assert result == {"deleted": True, "session_id": sid}
    again = server.delete_session(sid)
    assert again["error_code"] == 1001


def test_create_session_with_evaluation_date():
    result = server.create_session(evaluation_date="2026-06-30")
    try:
        assert result["evaluation_date"] == "2026-06-30"
        assert result["session_id"]
    finally:
        delete_repository(result["session_id"])

    # default: system today, anchored at creation
    default = server.create_session()
    try:
        from quantlib_mcp.converters.dates import xDate
        import QuantLib as ql
        assert default["evaluation_date"] == xDate(ql.Date.todaysDate())
    finally:
        delete_repository(default["session_id"])

    # invalid date -> self-describing error
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        server.create_session(evaluation_date="30.06.2026")


def test_session_evaluation_date_drives_builds():
    sid = server.create_session(evaluation_date="2020-01-02")["session_id"]
    try:
        _post(sid, "yc", {
            "constructor": "FlatForward",
            "args": [{"$today": True}, 0.05, {"$daycounter": "ACT/365"}],
        })
        # '$today' resolved to the session's evaluation date, not the system today
        ref = server.call_method_tool(sid, "yc", "referenceDate")
        assert ref["result"] == "2020-01-02"
    finally:
        delete_repository(sid)


def test_black_scholes_workflow_fixed_evaluation_date():
    """With an explicit session date the textbook case is exact: T = 1.0."""
    sid = server.create_session(evaluation_date="2025-01-01")["session_id"]
    try:
        _black_scholes_workflow(sid, 0.05)
        result = server.call_method_tool(sid, "option", "NPV")
        assert "error_code" not in result, result
        # eval date 2025-01-01, expiry eval_date + 365d = 2026-01-01,
        # Act/365Fixed -> T = 365/365 = 1.0 exactly
        assert result["result"] == pytest.approx(10.4506, abs=1e-4)
    finally:
        delete_repository(sid)
