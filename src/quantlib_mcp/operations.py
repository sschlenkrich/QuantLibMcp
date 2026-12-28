"""Repository operations shared by the MCP tools (port of DiffFusionServerMcp.jl src/lib/Operations.jl).

All functions return OrderedDict payloads: coded error responses
(``error_code``) or success responses (``success_code``) from errors.py,
mirroring the reference server. Converter ValueErrors raised during BUILD
are wrapped into BuildObjectError (1007) with their self-describing message
preserved, plus an appended hint pointing at the introspection tools — the
same pattern the reference uses for upstream validation errors.

Every BUILD and method call anchors the process-global ``ql.Settings``
evaluation date to the *session's* evaluation date (set at create_session)
before touching QuantLib, under a lock: sessions can carry different dates
while the Settings object is shared.
"""

import inspect
import re
import threading
from collections import OrderedDict

import QuantLib as ql

from .config import BUILD_OP, COPY_OP, OPERATIONS
from .errors import error_response, is_error, success_response
from .repository import (
    entry_typename,
    has_session,
    make_entry,
    repository,
    session_evaluation_date,
)
from .serialization import (
    AUTO_ALIAS_PREFIX,
    audit_logger,
    build_object,
    convert_value,
    jsonify_result,
    resolve_constructor,
)

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

_CONSTRUCTOR_HINT = (
    "Hint: use find_constructors to search valid QuantLib constructor names "
    "and explain_constructor to inspect a constructor's docstring."
)

_MAX_LISTED_METHODS = 40
_MAX_CONSTRUCTOR_MATCHES = 200


# ql.Settings is process-global while sessions can carry different evaluation
# dates, so every QuantLib-touching operation runs under this lock after
# anchoring the global to its own session's date.
_QL_LOCK = threading.RLock()


def _anchor_evaluation_date(session_id: str) -> ql.Date:
    """Anchor the global evaluation date to the session's date; returns it."""
    evaluation_date = session_evaluation_date(session_id)
    ql.Settings.instance().evaluationDate = evaluation_date
    return evaluation_date


def _error_text(e: Exception) -> str:
    return f"{type(e).__name__}: {e}"


def _append_constructor_hint(response: dict) -> dict:
    message = str(response.get("message", ""))
    if _CONSTRUCTOR_HINT not in message:
        response["message"] = message + "\n" + _CONSTRUCTOR_HINT
    return response


# ----------------------------------------------------------------------------
# Session repository queries
# ----------------------------------------------------------------------------


def list_aliases(session_id: str) -> dict:
    """Alias -> typename map for a session repository.

    Auto-registered result objects appear under their ``@``-prefixed aliases
    (see serialization.AUTO_ALIAS_PREFIX); fetch one with get_object to read
    its ``auto``/``origin`` metadata.
    """
    if not has_session(session_id):
        return error_response("UnknownSessionId", session_id)
    repo = repository(session_id)
    return OrderedDict((alias, entry["typename"]) for alias, entry in repo.items())


def get_object(session_id: str, alias: str) -> dict:
    """Read one repository object.

    Returns the posted payload echo plus the built object's typename —
    QuantLib objects have no round-trip serialiser like DiffFusion.jl's, so
    the payload is the serialised form. Use call_method_tool to read
    computed values off the stored object. Entries auto-registered from
    method-call results (``@``-prefixed aliases) additionally return their
    ``auto`` flag and ``origin`` metadata (parent alias, method, index).
    """
    if not has_session(session_id):
        return error_response("UnknownSessionId", session_id)
    repo = repository(session_id)
    if alias not in repo:
        return error_response("AliasNotFound", alias, session_id)
    entry = repo[alias]
    result = OrderedDict(
        alias=alias, typename=entry["typename"], payload=entry["payload"]
    )
    if entry.get("auto"):
        result["auto"] = True
        if "origin" in entry:
            result["origin"] = entry["origin"]
    return result


def get_objects(session_id: str, aliases: list) -> dict:
    """Batch get; returns the first error encountered, else alias -> object."""
    if not has_session(session_id):
        return error_response("UnknownSessionId", session_id)
    result = OrderedDict()
    for alias in aliases:
        obj = get_object(session_id, alias)
        if is_error(obj):
            return obj
        result[alias] = obj
    return result


# ----------------------------------------------------------------------------
# Single-object and batch mutations
# ----------------------------------------------------------------------------


def post_object(session_id: str, alias: str, payload, override: bool = True, operation: str = BUILD_OP) -> dict:
    """Post an object to a session repository.

    operation COPY stores the raw JSON value as-is; BUILD constructs a
    QuantLib object from the payload (see serialization.py) and stores it
    together with the payload echo.
    """
    if operation not in OPERATIONS:
        return error_response("OperationNotImplemented", operation)
    if not has_session(session_id):
        return error_response("UnknownSessionId", session_id)
    if isinstance(alias, str) and alias.startswith(AUTO_ALIAS_PREFIX):
        return error_response("ReservedAlias", alias)
    repo = repository(session_id)
    if not override and alias in repo:
        return error_response("AliasAlreadyExists", alias, session_id)

    if operation == COPY_OP:
        typename = entry_typename(payload)
        repo[alias] = make_entry(payload, payload, typename)
        return success_response("ObjectCopied", alias, typename, session_id)

    with _QL_LOCK:
        evaluation_date = _anchor_evaluation_date(session_id)
        constructor = payload.get("constructor") if isinstance(payload, dict) else payload
        audit_logger.info("BUILD session=%s alias=%r constructor=%r", session_id, alias, constructor)
        try:
            obj = build_object(payload, repo, evaluation_date)
        except Exception as e:
            response = error_response("BuildObjectError", payload, _error_text(e))
            return _append_constructor_hint(response)
    typename = entry_typename(obj)
    repo[alias] = make_entry(obj, payload, typename)
    return success_response("ObjectBuilt", alias, typename, session_id)


def post_objects(session_id: str, aliases: list, payloads: list, override: bool = True, operation: str = BUILD_OP) -> dict:
    """Batch post; each alias is processed independently, results per alias."""
    if len(aliases) != len(payloads):
        return error_response("AliasesAndObjectsLengthMismatch", aliases, payloads)
    results = OrderedDict()
    for alias, payload in zip(aliases, payloads):
        results[alias] = post_object(session_id, alias, payload, override, operation)
    return results


def delete_object(session_id: str, alias: str) -> dict:
    if not has_session(session_id):
        return error_response("UnknownSessionId", session_id)
    repo = repository(session_id)
    if alias not in repo:
        return error_response("AliasNotFound", alias, session_id)
    typename = repo[alias]["typename"]
    del repo[alias]
    return success_response("ObjectDeleted", alias, typename, session_id)


def delete_objects(session_id: str, aliases: list) -> dict:
    results = OrderedDict()
    for alias in aliases:
        results[alias] = delete_object(session_id, alias)
    return results


# ----------------------------------------------------------------------------
# Method calls on stored objects (read-out of computed values)
# ----------------------------------------------------------------------------


def call_method(session_id: str, alias: str, method: str, args: list = None, kwargs: dict = None) -> dict:
    """Call a method on a stored object and return the JSON-ified result.

    Arguments are converted like BUILD payload values (typed $-wrappers and
    {alias} references allowed), so e.g. setPricingEngine can receive a
    freshly built engine referencing a stored process. Dates in results
    come back as ISO strings. The session's evaluation date is anchored on
    every call.

    Result serialization (see serialization.jsonify_result): known financial
    types (CashFlow/Coupon/FloatingRateCoupon) are flattened to data dicts;
    any other owning QuantLib object is auto-registered in the session
    repository under a deterministic ``@``-prefixed alias and returned as a
    ``"{alias}"`` reference string, immediately usable as an argument or
    call target; non-owning proxies and unknown objects fall back to
    ``{"typename", "repr"}``.
    """
    if not has_session(session_id):
        return error_response("UnknownSessionId", session_id)
    repo = repository(session_id)
    if alias not in repo:
        return error_response("AliasNotFound", alias, session_id)
    if not isinstance(method, str) or not _IDENTIFIER.match(method.strip()):
        return error_response("MethodCallError", alias, method, "method name must be a valid identifier")

    with _QL_LOCK:
        evaluation_date = _anchor_evaluation_date(session_id)
        target = repo[alias]["object"]
        try:
            attr = getattr(target, method)
        except AttributeError:
            available = [m for m in dir(target) if not m.startswith("_")][:_MAX_LISTED_METHODS]
            return error_response(
                "MethodCallError", alias, method,
                f"object of type {repo[alias]['typename']} has no attribute '{method}'. "
                f"Available attributes include: {', '.join(available)}",
            )
        if not callable(attr):
            return error_response("MethodCallError", alias, method, f"attribute '{method}' is not callable")

        try:
            cargs = [convert_value(a, repo, evaluation_date) for a in (args or [])]
            ckwargs = {k: convert_value(v, repo, evaluation_date) for k, v in (kwargs or {}).items()}
            result = attr(*cargs, **ckwargs)
        except Exception as e:
            return error_response("MethodCallError", alias, method, _error_text(e))
    return OrderedDict(
        alias=alias,
        method=method,
        result=jsonify_result(
            result,
            repo=repo,
            evaluation_date=evaluation_date,
            origin={"parent": alias, "method": method},
        ),
    )


# ----------------------------------------------------------------------------
# Introspection (port of find_constructors / explain_constructor)
# ----------------------------------------------------------------------------


def find_constructors(pattern: str) -> dict:
    """Regex-search public callable names of the QuantLib module."""
    try:
        regex = re.compile(pattern)
    except re.error as e:
        return error_response("InvalidRegexPattern", pattern, e)
    names = sorted(
        n for n in dir(ql) if not n.startswith("_") and callable(getattr(ql, n, None))
    )
    matches = [n for n in names if regex.search(n)]
    return OrderedDict(
        pattern=pattern,
        count=len(matches),
        constructors=matches[:_MAX_CONSTRUCTOR_MATCHES],
        truncated=len(matches) > _MAX_CONSTRUCTOR_MATCHES,
    )


def explain_constructor(constructor: str) -> dict:
    """Explain a QuantLib constructor: kind, signature (when available) and docstring.

    SWIG classes expose their C++ overloads in __doc__ rather than via
    inspect.signature, so the docstring is the primary source.
    """
    try:
        target = resolve_constructor(constructor)
    except Exception as e:
        return OrderedDict(
            constructor=constructor,
            found=False,
            message=(
                f"Constructor {constructor!r} could not be resolved: "
                f"{_error_text(e)}. Use find_constructors to search valid names."
            ),
        )
    if isinstance(target, type):
        kind = "class"
    elif callable(target):
        kind = "function"
    else:
        kind = "object"
    doc = ""
    try:
        doc = target.__doc__ or ""
    except Exception:
        doc = "(no docstring available)"
    if len(doc) > 3000:
        doc = doc[:3000] + "... (truncated)"
    signature = None
    try:
        signature = str(inspect.signature(target))
    except (TypeError, ValueError):
        signature = None
    return OrderedDict(
        constructor=constructor,
        found=True,
        kind=kind,
        signature=signature,
        docstring=doc,
    )
