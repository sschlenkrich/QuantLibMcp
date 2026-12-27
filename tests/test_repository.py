"""Tests for the session repository and operations layer (port of the
reference server's unit tests for Repository.jl / Operations.jl)."""

import pytest
import QuantLib as ql

from quantlib_mcp import operations
from quantlib_mcp.repository import (
    delete_repository,
    has_session,
    repository,
    repository_session_id,
    session_evaluation_date,
)


@pytest.fixture()
def session_id():
    sid = repository_session_id()
    yield sid
    delete_repository(sid)


def test_create_and_delete_session(session_id):
    assert has_session(session_id)
    assert delete_repository(session_id) is True
    assert not has_session(session_id)
    assert delete_repository(session_id) is False


def test_session_evaluation_date():
    # default: system today, anchored at creation
    sid = repository_session_id()
    try:
        assert session_evaluation_date(sid) == ql.Date.todaysDate()
    finally:
        delete_repository(sid)
    # explicit date is stored with the session
    sid2 = repository_session_id(ql.Date(1, 1, 2020))
    try:
        assert session_evaluation_date(sid2) == ql.Date(1, 1, 2020)
        assert repository(sid2) == {}  # objects map starts empty
    finally:
        delete_repository(sid2)


def test_unknown_session_returns_coded_error():
    result = operations.list_aliases("no-such-session")
    assert result["error_code"] == 1001
    assert "no-such-session" in result["message"]


def test_post_build_and_get_echo(session_id):
    posted = operations.post_object(
        session_id, "dc/act365",
        {"constructor": "Actual365Fixed"},
    )
    assert posted["success_code"] == 2002
    assert "Actual365Fixed" in posted["message"]

    got = operations.get_object(session_id, "dc/act365")
    assert got["typename"] == "QuantLib.Actual365Fixed"
    assert got["payload"] == {"constructor": "Actual365Fixed"}

    aliases = operations.list_aliases(session_id)
    assert aliases == {"dc/act365": "QuantLib.Actual365Fixed"}


def test_post_copy_stores_raw_value(session_id):
    posted = operations.post_object(
        session_id, "raw/data", {"a": 1}, operation="COPY"
    )
    assert posted["success_code"] == 2001
    got = operations.get_object(session_id, "raw/data")
    assert got["payload"] == {"a": 1}


def test_alias_already_exists(session_id):
    operations.post_object(session_id, "x", {"constructor": "SimpleQuote", "args": [1.0]})
    result = operations.post_object(
        session_id, "x", {"constructor": "SimpleQuote", "args": [2.0]}, override=False
    )
    assert result["error_code"] == 1011


def test_alias_not_found(session_id):
    result = operations.get_object(session_id, "missing")
    assert result["error_code"] == 1003
    assert "missing" in result["message"]


def test_operation_not_implemented(session_id):
    result = operations.post_object(session_id, "x", {}, operation="BOGUS")
    assert result["error_code"] == 1004


def test_batch_length_mismatch(session_id):
    result = operations.post_objects(session_id, ["a", "b"], [{"constructor": "SimpleQuote", "args": [1.0]}])
    assert result["error_code"] == 1013


def test_batch_post_and_delete(session_id):
    results = operations.post_objects(
        session_id,
        ["q1", "q2"],
        [
            {"constructor": "SimpleQuote", "args": [1.0]},
            {"constructor": "SimpleQuote", "args": [2.0]},
        ],
    )
    assert results["q1"]["success_code"] == 2002
    assert results["q2"]["success_code"] == 2002

    deleted = operations.delete_objects(session_id, ["q1", "q2"])
    assert deleted["q1"]["success_code"] == 2004
    assert operations.list_aliases(session_id) == {}


def test_build_error_is_coded_and_self_describing(session_id):
    result = operations.post_object(
        session_id, "bad", {"constructor": "Actual360", "args": [{"$daycounter": "ACT/252"}]}
    )
    assert result["error_code"] == 1007
    # the converter's self-describing message is preserved...
    assert "ACTUAL36525" in result["message"]
    # ...and the introspection hint is appended
    assert "find_constructors" in result["message"]


def test_build_payload_without_constructor_is_rejected(session_id):
    result = operations.post_object(session_id, "bad", {"rate": 0.05})
    assert result["error_code"] == 1007
    assert "constructor" in result["message"]
    assert "COPY" in result["message"]
