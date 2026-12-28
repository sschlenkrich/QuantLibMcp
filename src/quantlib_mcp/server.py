"""FastMCP server exposing QuantLib through a session-based object repository.

LLM clients create a session, post serialised payloads that BUILD QuantLib
objects into the session repository under aliases, reference those objects
via "{alias}" strings, and read computed values back with method calls. All
tools return plain JSON; errors are coded, self-describing responses (see
errors.py).

Design principles:
- Explicit state, stateless calls. Repository state lives in named sessions
  (session_id + alias), never in implicit process state; every BUILD and
  method call anchors the QuantLib evaluation date to the session's
  evaluation date (set at create_session).
- Self-describing errors. Invalid enum strings, unknown wrappers, unknown
  references and unknown methods all produce messages that enumerate the
  valid options, wrapped in coded error responses.

Security note: BUILD evaluates constructor expressions against the QuantLib
module through an AST-whitelist validator (serialization.resolve_constructor):
only whitelisted names, public attribute access, calls, constants,
containers and arithmetic operators are allowed — dunder attributes,
subscripts, imports and other escape hatches are rejected, and every attempt
is audit-logged (logger 'quantlib_mcp.audit', stderr). The HTTP transport is
pinned to 127.0.0.1. Do not expose it to untrusted clients or networks
without adding authentication first (see the README security note).
"""

import logging
from importlib.metadata import PackageNotFoundError, version
from typing import Any

import QuantLib as ql
from mcp.server.fastmcp import FastMCP

from . import operations, resources
from .config import BUILD_OP, SERVE_RESOURCE_TOOLS
from .converters.dates import qDate, xDate
from .errors import error_response
from .repository import (
    delete_repository,
    repository_session_id,
    session_evaluation_date,
)

# Host pinned to localhost explicitly: the streamable-http transport must
# never bind a public interface unless deliberately changed here.
mcp = FastMCP("quantlib", host="127.0.0.1", port=8000)


# ----------------------------------------------------------------------------
# Server information
# ----------------------------------------------------------------------------

def _server_version() -> str:
    """This package's installed version ('unknown' when not installed)."""
    try:
        return version("QuantLibMcp")
    except PackageNotFoundError:
        return "unknown"


@mcp.tool()
def get_version() -> dict:
    """Return version information for the server and its QuantLib backend.

    Use this to check compatibility before building payloads. Note that
    ql.__version__ itself is not reachable through constructor expressions:
    the security whitelist blocks all dunder attributes.

    Returns:
        Dictionary with 'quantlib' (the QuantLib Python bindings version,
        e.g. '1.44.1') and 'quantlib_mcp' (this server's package version).
    """
    return {"quantlib": ql.__version__, "quantlib_mcp": _server_version()}


# ----------------------------------------------------------------------------
# Session management
# ----------------------------------------------------------------------------


@mcp.tool()
def create_session(evaluation_date: str | None = None) -> dict:
    """Create a new object repository session.

    Args:
        evaluation_date: optional ISO date 'YYYY-MM-DD' (e.g. '2026-12-27')
            anchoring the QuantLib evaluation date for this session. Every
            BUILD and method call in the session uses this date; '$today'
            payload wrappers and the 'eval_date' variable in constructor
            expressions resolve to it. Defaults to the system today,
            anchored at creation time.

    Returns:
        Dictionary with 'session_id' (used for all subsequent repository
        operations) and 'evaluation_date' (the anchored date, ISO string).
        Sessions are in-memory and live until delete_session or server exit.
    """
    eval_date = qDate(evaluation_date) if evaluation_date else None
    session_id = repository_session_id(eval_date)
    return {
        "session_id": session_id,
        "evaluation_date": xDate(session_evaluation_date(session_id)),
    }


@mcp.tool()
def delete_session(session_id: str) -> dict:
    """Delete a repository session and all its objects.

    Args:
        session_id: the session ID to delete.
    """
    if delete_repository(session_id):
        return {"deleted": True, "session_id": session_id}
    return error_response("UnknownSessionId", session_id)


# ----------------------------------------------------------------------------
# Repository queries
# ----------------------------------------------------------------------------


@mcp.tool()
def list_aliases(session_id: str) -> dict:
    """List all aliases and their object types in a session repository.

    Objects auto-registered from method-call results appear under their
    '@'-prefixed aliases (e.g. '@swap.fixedLeg[0]'); fetch one with
    get_object_tool to read its auto/origin metadata.

    Args:
        session_id: the session ID.
    """
    return operations.list_aliases(session_id)


@mcp.tool()
def get_object_tool(session_id: str, alias: str) -> dict:
    """Get a single object by alias from a session repository.

    Returns the posted payload echo plus the built object's typename
    (QuantLib objects have no round-trip serialiser; the payload is the
    serialised form). Use call_method_tool to read computed values off the
    stored object. Objects auto-registered from method-call results
    ('@'-prefixed aliases) additionally return 'auto': true and 'origin'
    metadata (parent alias, method, index).

    Args:
        session_id: the session ID.
        alias: the object alias (e.g. 'yc/USD:SOFR').
    """
    return operations.get_object(session_id, alias)


@mcp.tool()
def get_objects_tool(session_id: str, aliases: list[str]) -> dict:
    """Get multiple objects by their aliases. Returns the first error
    encountered, else a map of alias to object.

    Args:
        session_id: the session ID.
        aliases: list of object aliases to retrieve.
    """
    return operations.get_objects(session_id, aliases)


# ----------------------------------------------------------------------------
# Single-object and batch mutations
# ----------------------------------------------------------------------------


@mcp.tool()
def post_object_tool(
    session_id: str,
    alias: str,
    object: Any,
    override: bool = True,
    operation: str = BUILD_OP,
) -> dict:
    """Post an object to a session repository under an alias.

    operation COPY stores the raw JSON value as-is. operation BUILD
    (default) constructs a QuantLib object from the payload: 'constructor'
    (a ql name like 'FlatForward', or a full expression like
    'ql.ActualActual(ql.ActualActual.ISMA)') is called with the converted
    'args'/'kwargs'. Argument values use typed wrappers, e.g.
    {"$date": "2026-12-27"}, {"$daycounter": "ACT/365"},
    {"$calendar": "TARGET"}, {"$today": true}, {"$optiontype": "CALL"},
    {"$call": {...}} for inline nested objects; a plain string "{alias}"
    references another object in the same session. See the resources
    schema://payload-format, schema://workflow and example://black-scholes
    (via get_resource_tool if your client lacks resource support).

    Aliases starting with '@' are reserved for objects auto-registered from
    method-call results and are rejected with error 1016 (ReservedAlias).

    Args:
        session_id: the session ID.
        alias: the alias to store the object under (e.g. 'yc/USD:SOFR').
        object: the payload (BUILD) or raw JSON value (COPY).
        override: whether to overwrite an existing alias (default true).
        operation: COPY or BUILD (default BUILD).
    """
    return operations.post_object(session_id, alias, object, override, operation)


@mcp.tool()
def post_objects_tool(
    session_id: str,
    aliases: list[str],
    objects: list,
    override: bool = True,
    operation: str = BUILD_OP,
) -> dict:
    """Post multiple objects. Aliases and objects must have the same length.
    Each object is processed independently; results are returned per alias.

    Args:
        session_id: the session ID.
        aliases: list of aliases to store the objects under.
        objects: list of payloads (same shape as post_object_tool's object).
        override: whether to overwrite existing aliases (default true).
        operation: COPY or BUILD (default BUILD).
    """
    return operations.post_objects(session_id, aliases, objects, override, operation)


@mcp.tool()
def delete_object_tool(session_id: str, alias: str) -> dict:
    """Delete an object by alias from a session repository.

    Args:
        session_id: the session ID.
        alias: the object alias to delete.
    """
    return operations.delete_object(session_id, alias)


@mcp.tool()
def delete_objects_tool(session_id: str, aliases: list[str]) -> dict:
    """Delete multiple objects by alias; results are returned per alias.

    Args:
        session_id: the session ID.
        aliases: list of object aliases to delete.
    """
    return operations.delete_objects(session_id, aliases)


# ----------------------------------------------------------------------------
# Method calls on stored objects
# ----------------------------------------------------------------------------


@mcp.tool()
def call_method_tool(
    session_id: str,
    alias: str,
    method: str,
    args: list | None = None,
    kwargs: dict | None = None,
) -> dict:
    """Call a method on a stored object and return the JSON-ified result.

    This is how computed values are read out of the repository: NPV, delta,
    discount, yearFraction, dayCount, isBusinessDay, name, ... Arguments use
    the same typed wrappers and "{alias}" references as BUILD payloads, so
    e.g. setPricingEngine can receive {"$call": {"constructor":
    "AnalyticEuropeanEngine", "args": ["{process/SPX}"]}}. Dates in results
    are returned as ISO strings; day counters and calendars as their display
    names. The evaluation date is set to today on every call. Unknown
    methods raise an error listing the object's available attributes.

    Result serialization: CashFlow/Coupon/FloatingRateCoupon results (e.g.
    swap legs) are flattened to data dicts (date, amount, rate, accrual
    dates, dayCounter, nominal, index, fixingDate, indexFixing, ...);
    fields that fail (e.g. a missing historical fixing) come back as null
    with the reason in an 'errors' map. Any other owning QuantLib object in
    the result is auto-registered in the session repository under a
    deterministic '@'-prefixed alias (e.g. '{@ytsh.currentLink}') and
    returned as a reference string — pass it back as an argument or call
    target like any other "{alias}" reference; get_object_tool on it returns
    its auto/origin metadata. Non-owning proxies and unknown objects fall
    back to {"typename", "repr"}.

    Args:
        session_id: the session ID.
        alias: the alias of the stored object.
        method: the method name to call (e.g. 'NPV').
        args: optional list of positional arguments (converted).
        kwargs: optional object of keyword arguments (converted).
    """
    return operations.call_method(session_id, alias, method, args, kwargs)


# ----------------------------------------------------------------------------
# Introspection
# ----------------------------------------------------------------------------


@mcp.tool()
def find_constructors(pattern: str) -> dict:
    """Search public QuantLib constructor/function names using a regular
    expression. Use this to discover valid 'constructor' values for
    post_object_tool payloads. Patterns are case-sensitive Python regexes —
    use '(?i)' for case-insensitive search.

    Args:
        pattern: a Python regular expression, e.g. '^FlatForward' or '(?i)curve'.
    """
    return operations.find_constructors(pattern)


@mcp.tool()
def explain_constructor(constructor: str) -> dict:
    """Explain a QuantLib constructor: returns its kind (class/function/
    object), signature when available, and docstring (SWIG classes document
    their C++ overloads there). Use find_constructors first to discover
    valid names.

    Args:
        constructor: the constructor name or expression, e.g. 'FlatForward'.
    """
    return operations.explain_constructor(constructor)


# ----------------------------------------------------------------------------
# Static resources (documentation for the LLM)
# ----------------------------------------------------------------------------


@mcp.resource("config://error-codes")
def _resource_error_codes() -> str:
    """Reference of all error codes and their meanings."""
    return resources.resource_json("config://error-codes")


@mcp.resource("config://success-codes")
def _resource_success_codes() -> str:
    """Reference of all success codes."""
    return resources.resource_json("config://success-codes")


@mcp.resource("config://operations")
def _resource_operations() -> str:
    """Available operations (COPY, BUILD) for post_object_tool."""
    return resources.resource_json("config://operations")


@mcp.resource("schema://payload-format")
def _resource_payload_format() -> str:
    """The BUILD payload format: constructor resolution, typed $-wrappers, {alias} references."""
    return resources.resource_json("schema://payload-format")


@mcp.resource("schema://workflow")
def _resource_workflow() -> str:
    """Recommended order for posting objects to build a complete workflow."""
    return resources.resource_json("schema://workflow")


@mcp.resource("example://black-scholes")
def _resource_black_scholes() -> str:
    """Working example: full Black-Scholes workflow payload sequence."""
    return resources.resource_json("example://black-scholes")


# ----------------------------------------------------------------------------
# Optional resource bridge tools (clients without resource support)
# ----------------------------------------------------------------------------

if SERVE_RESOURCE_TOOLS:

    @mcp.tool()
    def list_resources_tool() -> dict:
        """List the URIs of all static resources (config://, schema://,
        example://) that can be read with get_resource_tool. Call this
        first to discover the payload-format documentation, workflow and
        examples. Mirrors MCP resources/list for clients without resource
        support."""
        return resources.list_resources()

    @mcp.tool()
    def get_resource_tool(uri: str) -> dict:
        """Read a static resource by its URI, e.g. 'schema://payload-format',
        'schema://workflow' or 'example://black-scholes'. Returns the same
        content as the MCP resource with that URI. Call list_resources_tool
        first to discover valid URIs.

        Args:
            uri: the resource URI.
        """
        return resources.get_resource(uri)


# ----------------------------------------------------------------------------
# Entry points
# ----------------------------------------------------------------------------


def _configure_logging() -> None:
    """Route audit logs to stderr (stdio reserves stdout for the MCP protocol).

    no-op if the host application already configured logging (e.g. uvicorn
    under the streamable-http transport); the audit logger level is pinned
    so INFO records are emitted regardless of the root level.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )
    logging.getLogger("quantlib_mcp.audit").setLevel(logging.INFO)


def main_stdio() -> None:
    """Run the MCP server over stdio (default transport)."""
    _configure_logging()
    mcp.run()


def main_http() -> None:
    """Run the MCP server over the streamable-http transport (127.0.0.1:8000)."""
    _configure_logging()
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main_stdio()
