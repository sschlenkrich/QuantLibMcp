"""Coded error and success responses.

Ported from DiffFusionServerMcp.jl ``src/lib/Errors.jl`` and ``Success.jl``.
Error codes keep the reference's numbering where the semantics match
(1001 UnknownSessionId, 1003 AliasNotFound, 1007 BuildObjectError, ...);
1015+ are QuantLibMcp-specific. Operations return these dictionaries
instead of raising, so MCP clients receive structured, self-describing
errors; converter ValueErrors are wrapped into BuildObjectError (1007)
with their message preserved.
"""

from collections import OrderedDict

_ERRORS = {
    "UnknownSessionId": (1001, lambda session_id: f"Unknown session ID: {session_id}"),
    "MissingKey": (1002, lambda key, request: f"Missing key in request: {key}. Request: {request}"),
    "AliasNotFound": (1003, lambda alias, session_id: f"Alias not found: {alias} in session: {session_id}"),
    "OperationNotImplemented": (1004, lambda operation: f"Operation not implemented: {operation}"),
    "BuildObjectError": (1007, lambda payload, error: f"Failed to build object from payload: {payload}. Error: {error}"),
    "SerialiseObjectError": (1010, lambda alias, error: f"Failed to serialise result for alias: {alias}. Error: {error}"),
    "AliasAlreadyExists": (1011, lambda alias, session_id: f"Alias already exists: {alias} in session: {session_id}"),
    "ShouldNotHappen": (1012, lambda *args: f"Internal error: this should not happen. Args: {args}"),
    "AliasesAndObjectsLengthMismatch": (1013, lambda aliases, objects: f"Length mismatch: {len(aliases)} aliases but {len(objects)} objects."),
    "InvalidRegexPattern": (1014, lambda pattern, error: f"Invalid regex pattern: {pattern}. Error: {error}"),
    "MethodCallError": (1015, lambda alias, method, error: f"Failed to call method '{method}' on object with alias: {alias}. Error: {error}"),
    "ReservedAlias": (1016, lambda alias: f"Alias starts with the reserved prefix '@': {alias}. Aliases starting with '@' are reserved for objects auto-registered from method-call results; choose a different alias."),
}

_SUCCESS = {
    "ObjectCopied": (2001, lambda alias, typename, session_id: f"Object copied with alias: {alias}, type: {typename} in session: {session_id}"),
    "ObjectBuilt": (2002, lambda alias, typename, session_id: f"Object built with alias: {alias}, type: {typename} in session: {session_id}"),
    "ObjectDeleted": (2004, lambda alias, typename, session_id: f"Object deleted with alias: {alias}, type: {typename} in session: {session_id}"),
}


def error_message(symbol, *args):
    if symbol in _ERRORS:
        code, message_func = _ERRORS[symbol]
        return code, message_func(*args)
    return 9999, f"Unknown error symbol: {symbol}, args: {args}"


def error_response(symbol, *args):
    code, message = error_message(symbol, *args)
    return OrderedDict(error_code=code, message=message)


def success_message(symbol, *args):
    if symbol in _SUCCESS:
        code, message_func = _SUCCESS[symbol]
        return code, message_func(*args)
    return 8999, f"Unknown success symbol: {symbol}, args: {args}"


def success_response(symbol, *args):
    code, message = success_message(symbol, *args)
    return OrderedDict(success_code=code, message=message)


def is_error(result) -> bool:
    return isinstance(result, dict) and "error_code" in result
