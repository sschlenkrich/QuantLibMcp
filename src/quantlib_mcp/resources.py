"""Static MCP resources documenting the repository payload format (port of DiffFusionServerMcp.jl src/resources/Resources.jl and tools/ResourceTools.jl).

Each resource function returns a plain dictionary; server.py serialises them
to JSON for @mcp.resource registration, and the flag-gated bridge tools
(list_resources_tool / get_resource_tool) return them directly for MCP
clients without resource support (e.g. Mistral Le Chat / Studio). No logic
is duplicated between the two paths.
"""

import json
from collections import OrderedDict

from . import errors as _errors
from .config import BUILD_OP, COPY_OP
from .serialization import VALUE_WRAPPERS


def error_codes_resource() -> dict:
    meanings = {
        "UnknownSessionId": "Session does not exist; call create_session first",
        "MissingKey": "Required key missing in a request",
        "AliasNotFound": "Alias not present in the session repository",
        "OperationNotImplemented": "Unknown operation string (valid: COPY, BUILD)",
        "BuildObjectError": "BUILD payload failed; message preserves the underlying error and appends a hint",
        "SerialiseObjectError": "Result could not be converted to JSON",
        "AliasAlreadyExists": "Alias exists and override=false",
        "ShouldNotHappen": "Internal error",
        "AliasesAndObjectsLengthMismatch": "Batch input length mismatch",
        "InvalidRegexPattern": "Invalid regex in find_constructors",
        "MethodCallError": "Method call on a stored object failed; message lists available attributes when the method is unknown",
    }
    entries = [
        OrderedDict(
            error_code=code,
            symbol=symbol,
            meaning=meanings.get(symbol, ""),
        )
        for symbol, (code, _func) in _errors._ERRORS.items()
    ]
    entries.append(OrderedDict(error_code=9999, symbol="<fallback>", meaning="Unknown error symbol"))
    return OrderedDict(error_codes=entries)


def success_codes_resource() -> dict:
    entries = [
        OrderedDict(success_code=code, symbol=symbol)
        for symbol, (code, _func) in _errors._SUCCESS.items()
    ]
    entries.append(OrderedDict(success_code=8999, symbol="<fallback>"))
    return OrderedDict(success_codes=entries)


def operations_resource() -> dict:
    return OrderedDict(
        operations=[
            OrderedDict(
                operation=COPY_OP,
                description="Store the raw JSON value as-is under the alias (no QuantLib object is built).",
            ),
            OrderedDict(
                operation=BUILD_OP,
                description=(
                    "Build a QuantLib object from the payload: 'constructor' (name or "
                    "expression) is resolved in the QuantLib module and called with the "
                    "converted 'args'/'kwargs'. See schema://payload-format."
                ),
            ),
        ]
    )


def payload_format_resource() -> dict:
    return OrderedDict(
        payload_shape=OrderedDict(
            typename="Optional documentary type name, e.g. 'QuantLib.FlatForward'",
            constructor=(
                "Required. A simple name is resolved as ql.<name>; any other string is "
                "evaluated as a Python expression in a namespace containing ql, the "
                "converter functions and eval_date (the session's evaluation date), "
                "with builtins removed, e.g. 'ql.ActualActual(ql.ActualActual.ISMA)' "
                "or 'ql.EuropeanExercise(eval_date + 365)'."
            ),
            args="Optional list of positional arguments (values converted, see wrappers)",
            kwargs="Optional object of keyword arguments (values converted)",
        ),
        value_wrappers=OrderedDict(
            (wrapper, description)
            for wrapper, description in zip(
                VALUE_WRAPPERS,
                [
                    "ql.Date from an ISO string, e.g. {\"$date\": \"2026-12-27\"}",
                    "The session's evaluation date, e.g. {\"$today\": true}",
                    "ql.Period from notation, e.g. {\"$period\": \"3M\"}",
                    "ql.DayCounter, e.g. {\"$daycounter\": \"ACT/365\"} (aliases allowed)",
                    "ql.Calendar, e.g. {\"$calendar\": \"TARGET\"}",
                    "ql frequency enum, e.g. {\"$frequency\": \"ANNUAL\"}",
                    "ql time unit enum, e.g. {\"$timeunit\": \"DAYS\"}",
                    "ql weekday enum, e.g. {\"$weekday\": \"MONDAY\"}",
                    "ql business day convention, e.g. {\"$bdc\": \"FOLLOWING\"}",
                    "ql compounding enum: SIMPLE/COMPOUNDED/CONTINUOUS",
                    "ql option type: CALL/PUT",
                    "Nested BUILD payload, constructed inline (not stored), e.g. handles and payoffs",
                ],
            )
        ),
        references=(
            "A plain string of the form \"{alias}\" resolves to the object stored under "
            "that alias in the same session repository at BUILD/call time. Post objects "
            "in dependency order. Unknown aliases raise a self-describing error."
        ),
        notes=[
            "Plain scalars, lists and dicts pass through (recursively converted).",
            "Every BUILD and method call anchors the QuantLib evaluation date to the "
            "session's evaluation date (set at create_session; default: system today "
            "at creation). '$today' wrappers and 'eval_date' expressions resolve to it.",
            "Errors are self-describing: invalid enum strings list the valid values.",
        ],
    )


def workflow_resource() -> dict:
    return OrderedDict(
        recommended_order=[
            "1. create_session (optionally with evaluation_date 'YYYY-MM-DD') -> session_id + evaluation_date",
            "2. post_object_tool BUILD: market data (quotes, curves, volatilities)",
            "3. post_object_tool BUILD: processes referencing market data via \"{alias}\" strings and $call-wrapped handles",
            "4. post_object_tool BUILD: instruments (options, ...)",
            "5. call_method_tool: attach pricing engines (e.g. setPricingEngine) and read results (NPV, delta, ...)",
            "6. get_object_tool / list_aliases to inspect what is stored; delete_object_tool to clean up",
        ],
        notes=[
            "Read schema://payload-format before constructing payloads.",
            "Read example://black-scholes for a complete working payload sequence.",
            "Use find_constructors and explain_constructor to discover QuantLib constructors.",
        ],
    )


def black_scholes_example_resource() -> dict:
    """Complete working example: European call, spot 100, strike 100, vol 20%, rate 5%."""
    return OrderedDict(
        description=(
            "European call option priced through the session repository; session "
            "evaluation date 2026-12-27, expiry = evaluation date + 365d; "
            "npv ~ 10.45 for rate 5% (continuous), ~ 9.41 for 3%."
        ),
        steps=[
            OrderedDict(
                step="create_session (anchors the evaluation date)",
                tool="create_session",
                arguments=OrderedDict(evaluation_date="2026-12-27"),
            ),
            OrderedDict(
                step="post spot quote",
                tool="post_object_tool",
                arguments=OrderedDict(
                    session_id="<sid>", alias="spot/SPX", operation=BUILD_OP,
                    object=OrderedDict(constructor="SimpleQuote", args=[100.0]),
                ),
            ),
            OrderedDict(
                step="post flat rate curve (5% continuous, Act/365)",
                tool="post_object_tool",
                arguments=OrderedDict(
                    session_id="<sid>", alias="yc/USD", operation=BUILD_OP,
                    object=OrderedDict(
                        constructor="FlatForward",
                        args=[OrderedDict(**{"$today": True}), 0.05, OrderedDict(**{"$daycounter": "ACT/365"})],
                    ),
                ),
            ),
            OrderedDict(
                step="post constant volatility (20%)",
                tool="post_object_tool",
                arguments=OrderedDict(
                    session_id="<sid>", alias="vol/SPX", operation=BUILD_OP,
                    object=OrderedDict(
                        constructor="BlackConstantVol",
                        args=[
                            OrderedDict(**{"$today": True}),
                            OrderedDict(**{"$calendar": "NULLCALENDAR"}),
                            0.2,
                            OrderedDict(**{"$daycounter": "ACT/365"}),
                        ],
                    ),
                ),
            ),
            OrderedDict(
                step="post Black-Scholes process referencing spot/curve/vol",
                tool="post_object_tool",
                arguments=OrderedDict(
                    session_id="<sid>", alias="process/SPX", operation=BUILD_OP,
                    object=OrderedDict(
                        constructor="BlackScholesProcess",
                        args=[
                            OrderedDict(**{"$call": OrderedDict(constructor="QuoteHandle", args=["{spot/SPX}"])}),
                            OrderedDict(**{"$call": OrderedDict(constructor="YieldTermStructureHandle", args=["{yc/USD}"])}),
                            OrderedDict(**{"$call": OrderedDict(constructor="BlackVolTermStructureHandle", args=["{vol/SPX}"])}),
                        ],
                    ),
                ),
            ),
            OrderedDict(
                step="post European call option (strike 100, expiry = eval_date + 365d)",
                tool="post_object_tool",
                arguments=OrderedDict(
                    session_id="<sid>", alias="option/call", operation=BUILD_OP,
                    object=OrderedDict(
                        constructor="VanillaOption",
                        args=[
                            OrderedDict(**{"$call": OrderedDict(constructor="PlainVanillaPayoff", args=[OrderedDict(**{"$optiontype": "CALL"}), 100.0])}),
                            OrderedDict(**{"$call": OrderedDict(constructor="ql.EuropeanExercise(eval_date + 365)")}),
                        ],
                    ),
                ),
            ),
            OrderedDict(
                step="attach analytic engine referencing the process",
                tool="call_method_tool",
                arguments=OrderedDict(
                    session_id="<sid>", alias="option/call", method="setPricingEngine",
                    args=[OrderedDict(**{"$call": OrderedDict(constructor="AnalyticEuropeanEngine", args=["{process/SPX}"])})],
                ),
            ),
            OrderedDict(
                step="read the price",
                tool="call_method_tool",
                arguments=OrderedDict(session_id="<sid>", alias="option/call", method="NPV"),
                expected="result ~ 10.45 (rate 5%)",
            ),
        ],
    )


_RESOURCE_DISPATCH = OrderedDict(
    (uri, func)
    for uri, func in [
        ("config://error-codes", error_codes_resource),
        ("config://success-codes", success_codes_resource),
        ("config://operations", operations_resource),
        ("schema://payload-format", payload_format_resource),
        ("schema://workflow", workflow_resource),
        ("example://black-scholes", black_scholes_example_resource),
    ]
)


def list_resources() -> dict:
    """URIs of all static resources (mirrors MCP resources/list)."""
    uris = sorted(_RESOURCE_DISPATCH)
    return OrderedDict(count=len(uris), uris=uris)


def get_resource(uri: str) -> dict:
    """Content of a static resource (mirrors MCP resources/read).

    Returns an error dict listing the available URIs for unknown URIs.
    """
    if uri not in _RESOURCE_DISPATCH:
        return OrderedDict(
            error=f"Unknown resource URI: {uri}",
            available_uris=sorted(_RESOURCE_DISPATCH),
        )
    return _RESOURCE_DISPATCH[uri]()


def resource_json(uri: str) -> str:
    """JSON string form of a resource, for @mcp.resource registration."""
    return json.dumps(get_resource(uri), indent=2, default=str)
