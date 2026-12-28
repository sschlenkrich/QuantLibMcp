"""Tests for method-call result serialization: flattener registry, defensive
field extraction, '@'-prefixed auto-registration, hard alias reservation and
entry metadata."""

import pytest
import QuantLib as ql

from quantlib_mcp.operations import (
    call_method,
    delete_object,
    get_object,
    list_aliases,
    post_object,
    post_objects,
)
from quantlib_mcp.repository import repository, repository_session_id, delete_repository
from quantlib_mcp.serialization import (
    AUTO_ALIAS_PREFIX,
    _RESULT_FLATTENERS,
    convert_value,
    jsonify_result,
)

EVAL_DATE = ql.Date(27, 12, 2026)

SWAP_PAYLOAD = {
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


@pytest.fixture()
def sid():
    session_id = repository_session_id(evaluation_date=EVAL_DATE)
    yield session_id
    delete_repository(session_id)


@pytest.fixture()
def swap_sid(sid):
    post_object(sid, "swap", SWAP_PAYLOAD)
    return sid


# --- flattener registry ------------------------------------------------------


def test_flattener_registry_order_is_most_specific_first():
    # FloatingRateCoupon is a Coupon is a CashFlow; order pins specificity
    assert [name for name, _ in _RESULT_FLATTENERS] == [
        "floating_rate_coupon",
        "coupon",
        "cashflow",
    ]


def test_plain_cashflow_flattens_to_date_and_amount():
    cf = ql.SimpleCashFlow(100.0, EVAL_DATE + 30)
    out = jsonify_result(cf)
    assert out == {"type": "CashFlow", "date": "2027-01-26", "amount": 100.0}


def test_jsonify_result_pure_mode_keeps_fallback_without_repo():
    # no repo/origin -> no auto-registration, opaque fallback as before
    out = jsonify_result(ql.SimpleQuote(1.0))
    assert out["typename"] == "QuantLib.SimpleQuote"
    assert "repr" in out


# --- leg flattening ------------------------------------------------------------


def test_fixed_leg_flattens_to_coupon_dicts(swap_sid):
    result = call_method(swap_sid, "swap", "fixedLeg")["result"]
    assert isinstance(result, list) and len(result) == 20
    first = result[0]
    assert first["type"] == "Coupon"
    assert first["date"] == "2027-06-28"
    assert first["amount"] == pytest.approx(15000.0, rel=1e-6)
    assert first["rate"] == pytest.approx(0.03)
    assert first["nominal"] == pytest.approx(1_000_000.0)
    assert first["accrualStartDate"] == "2026-12-28"
    assert first["accrualEndDate"] == "2027-06-28"
    assert first["accrualPeriod"] == pytest.approx(0.5)
    assert first["dayCounter"] == "30/360 (Bond Basis)"
    assert first["accruedAmount"] == pytest.approx(0.0)
    assert "errors" not in first


def test_floating_leg_missing_fixing_is_defensive(swap_sid):
    # first coupon's fixing date (2026-12-23) precedes the evaluation date and
    # no historical fixing is loaded: amount/rate/indexFixing must come back
    # null with the reason in 'errors', not fail the whole leg
    result = call_method(swap_sid, "swap", "floatingLeg")["result"]
    first = result[0]
    assert first["type"] == "FloatingRateCoupon"
    assert first["amount"] is None
    assert first["rate"] is None
    assert first["indexFixing"] is None
    assert first["index"] == "Euribor6M Actual/360"
    assert first["fixingDate"] == "2026-12-23"
    assert first["spread"] == pytest.approx(0.0)
    assert first["gearing"] == pytest.approx(1.0)
    assert first["nominal"] == pytest.approx(1_000_000.0)
    assert "errors" in first
    assert "Missing Euribor6M" in first["errors"]["amount"]
    assert "amount" in first["errors"] and "rate" in first["errors"]


def test_floating_leg_future_fixing_forecasts(swap_sid):
    result = call_method(swap_sid, "swap", "floatingLeg")["result"]
    last = result[-1]
    assert last["fixingDate"] > "2026-12-27"
    assert last["indexFixing"] is not None  # forecast off the curve
    assert last["amount"] is not None
    assert "errors" not in last


def test_accrued_amount_uses_session_evaluation_date(swap_sid):
    result = call_method(swap_sid, "swap", "fixedLeg")["result"]
    # evaluation date 2026-12-27 is before the first accrual start (2026-12-28)
    assert all(cf["accruedAmount"] == pytest.approx(0.0) for cf in result)


# --- auto-registration ---------------------------------------------------------


def test_owning_swig_result_is_auto_registered(sid):
    post_object(sid, "ytsh", {
        "constructor": "RelinkableYieldTermStructureHandle",
        "args": [{"$call": {"constructor": "FlatForward",
                            "args": [{"$today": True}, 0.02, {"$daycounter": "ACT/365"}]}}],
    })
    result = call_method(sid, "ytsh", "currentLink")["result"]
    assert result == "{@ytsh.currentLink}"
    repo = repository(sid)
    assert "@ytsh.currentLink" in repo
    entry = repo["@ytsh.currentLink"]
    assert entry["auto"] is True
    assert entry["origin"] == {"parent": "ytsh", "method": "currentLink", "index": None}
    assert entry["payload"] is None
    assert entry["typename"] == "QuantLib.YieldTermStructure"


def test_auto_registered_reference_is_immediately_usable(sid):
    post_object(sid, "ytsh", {
        "constructor": "RelinkableYieldTermStructureHandle",
        "args": [{"$call": {"constructor": "FlatForward",
                            "args": [{"$today": True}, 0.02, {"$daycounter": "ACT/365"}]}}],
    })
    ref = call_method(sid, "ytsh", "currentLink")["result"]
    alias = ref.strip("{}")
    # as a call target
    r = call_method(sid, alias, "referenceDate")
    assert r["result"] == "2026-12-27"
    # as an argument reference
    repo = repository(sid)
    resolved = convert_value(ref, repo)
    assert isinstance(resolved, ql.YieldTermStructure)


def test_auto_registration_is_deterministic_on_repeat_calls(sid):
    post_object(sid, "ytsh", {
        "constructor": "RelinkableYieldTermStructureHandle",
        "args": [{"$call": {"constructor": "FlatForward",
                            "args": [{"$today": True}, 0.02, {"$daycounter": "ACT/365"}]}}],
    })
    call_method(sid, "ytsh", "currentLink")
    n_before = len(repository(sid))
    call_method(sid, "ytsh", "currentLink")
    assert len(repository(sid)) == n_before  # overwrite, not accumulate


def test_container_elements_get_indexed_aliases(sid):
    repo = repository(sid)
    origin = {"parent": "p", "method": "m"}
    out = jsonify_result([ql.SimpleQuote(1.0), ql.SimpleQuote(2.0)], repo=repo, origin=origin)
    assert out == ["{@p.m[0]}", "{@p.m[1]}"]
    assert repo["@p.m[0]"]["origin"]["index"] == "[0]"
    assert repo["@p.m[1]"]["origin"]["index"] == "[1]"


def test_non_owning_proxy_falls_back_instead_of_registering(sid):
    # Money.currency() returns a non-owning (thisown=False) proxy: storing it
    # could dangle when the parent is deleted, so it must NOT be registered
    post_object(sid, "money", {"constructor": "ql.Money(1000.0, ql.USDCurrency())"})
    result = call_method(sid, "money", "currency")["result"]
    assert result["typename"] == "QuantLib.Currency"
    assert "repr" in result
    assert not any(k.startswith(AUTO_ALIAS_PREFIX) for k in repository(sid))


def test_auto_registered_object_survives_parent_deletion(sid):
    post_object(sid, "ytsh", {
        "constructor": "RelinkableYieldTermStructureHandle",
        "args": [{"$call": {"constructor": "FlatForward",
                            "args": [{"$today": True}, 0.02, {"$daycounter": "ACT/365"}]}}],
    })
    ref = call_method(sid, "ytsh", "currentLink")["result"]
    alias = ref.strip("{}")
    delete_object(sid, "ytsh")
    import gc
    gc.collect()
    r = call_method(sid, alias, "referenceDate")
    assert r["result"] == "2026-12-27"


# --- metadata -------------------------------------------------------------------


def test_get_object_exposes_auto_and_origin_metadata(sid):
    post_object(sid, "ytsh", {
        "constructor": "RelinkableYieldTermStructureHandle",
        "args": [{"$call": {"constructor": "FlatForward",
                            "args": [{"$today": True}, 0.02, {"$daycounter": "ACT/365"}]}}],
    })
    call_method(sid, "ytsh", "currentLink")
    got = get_object(sid, "@ytsh.currentLink")
    assert got["auto"] is True
    assert got["origin"] == {"parent": "ytsh", "method": "currentLink", "index": None}
    assert got["typename"] == "QuantLib.YieldTermStructure"
    assert got["payload"] is None


def test_get_object_user_entry_has_no_auto_metadata(sid):
    post_object(sid, "spot", {"constructor": "SimpleQuote", "args": [100.0]})
    got = get_object(sid, "spot")
    assert "auto" not in got
    assert "origin" not in got


def test_list_aliases_shape_unchanged_and_shows_auto_aliases(sid):
    post_object(sid, "ytsh", {
        "constructor": "RelinkableYieldTermStructureHandle",
        "args": [{"$call": {"constructor": "FlatForward",
                            "args": [{"$today": True}, 0.02, {"$daycounter": "ACT/365"}]}}],
    })
    call_method(sid, "ytsh", "currentLink")
    aliases = list_aliases(sid)
    assert aliases["ytsh"] == "QuantLib.RelinkableYieldTermStructureHandle"
    assert aliases["@ytsh.currentLink"] == "QuantLib.YieldTermStructure"
    assert all(isinstance(v, str) for v in aliases.values())


def test_delete_object_works_on_auto_aliases(sid):
    post_object(sid, "ytsh", {
        "constructor": "RelinkableYieldTermStructureHandle",
        "args": [{"$call": {"constructor": "FlatForward",
                            "args": [{"$today": True}, 0.02, {"$daycounter": "ACT/365"}]}}],
    })
    call_method(sid, "ytsh", "currentLink")
    result = delete_object(sid, "@ytsh.currentLink")
    assert result["success_code"] == 2004
    assert "@ytsh.currentLink" not in repository(sid)


# --- hard reservation of the '@' prefix ------------------------------------------


def test_post_object_rejects_reserved_alias_prefix(sid):
    result = post_object(sid, "@foo", {"constructor": "SimpleQuote", "args": [1.0]})
    assert result["error_code"] == 1016
    assert "reserved" in result["message"]
    assert "@foo" in result["message"]
    assert "@foo" not in repository(sid)


def test_post_copy_rejects_reserved_alias_prefix(sid):
    result = post_object(sid, "@foo", {"a": 1}, operation="COPY")
    assert result["error_code"] == 1016


def test_batch_post_rejects_reserved_alias_per_alias(sid):
    results = post_objects(
        sid,
        ["ok", "@bad"],
        [{"constructor": "SimpleQuote", "args": [1.0]}, {"constructor": "SimpleQuote", "args": [2.0]}],
    )
    assert results["ok"]["success_code"] == 2002
    assert results["@bad"]["error_code"] == 1016
    assert "ok" in repository(sid)
    assert "@bad" not in repository(sid)


def test_user_aliases_without_prefix_still_work(sid):
    # aliases that merely contain '@' elsewhere or look similar are fine
    post_object(sid, "yc/USD:SOFR", {"constructor": "FlatForward",
                                     "args": [{"$today": True}, 0.02, {"$daycounter": "ACT/365"}]})
    post_object(sid, "mail@desk", {"constructor": "SimpleQuote", "args": [1.0]})
    assert set(list_aliases(sid)) == {"yc/USD:SOFR", "mail@desk"}
