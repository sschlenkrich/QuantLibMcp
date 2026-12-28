"""Session object repositories (port of DiffFusionServerMcp.jl src/lib/Repository.jl).

The global dictionary maps session_id -> session dict with keys:

- ``evaluation_date``: the ql.Date used as QuantLib's evaluation date for
  every operation in this session (set at creation; defaults to the system
  today, anchored at creation time),
- ``objects``: OrderedDict(alias -> entry), where each entry is a dict with
  keys ``object`` (the stored value: a QuantLib object for BUILD, the raw
  JSON value for COPY), ``payload`` (the originally posted JSON payload,
  echoed back by GET since QuantLib objects have no round-trip serialiser
  like DiffFusion.jl's) and ``typename`` (display name of the type).
  Entries auto-registered from method-call results additionally carry
  ``auto`` (True) and ``origin`` (parent alias, method, index path) — see
  serialization.py.

Unlike the reference, repositories start empty: the reference pre-populates
static DiffFusion objects (booleans, enum values) because its serialisation
format references them by alias; QuantLibMcp payloads use typed $-wrappers
instead, so no pre-population is needed.
"""

import uuid
from collections import OrderedDict

import QuantLib as ql

_REPOSITORIES = OrderedDict()


def repository_session_id(evaluation_date: ql.Date | None = None) -> str:
    """Generate a new unique session ID and create its repository.

    ``evaluation_date`` anchors the session's QuantLib evaluation date;
    when omitted, the system today is anchored at creation time.
    """
    session_id = str(uuid.uuid4())
    if evaluation_date is None:
        evaluation_date = ql.Date.todaysDate()
    _REPOSITORIES[session_id] = {
        "evaluation_date": evaluation_date,
        "objects": OrderedDict(),
    }
    return session_id


def has_session(session_id: str) -> bool:
    return session_id in _REPOSITORIES


def session_evaluation_date(session_id: str) -> ql.Date:
    """The evaluation date anchored to a session."""
    return _REPOSITORIES[session_id]["evaluation_date"]


def repository(session_id: str) -> OrderedDict:
    """The alias -> entry map of a session. Callers check has_session first."""
    return _REPOSITORIES[session_id]["objects"]


def delete_repository(session_id: str) -> bool:
    """Remove a session repository. Returns True if deleted, False if absent."""
    if session_id in _REPOSITORIES:
        del _REPOSITORIES[session_id]
        return True
    return False


def make_entry(obj, payload, typename: str, auto: bool = False, origin: dict | None = None) -> dict:
    """Create a repository entry.

    ``auto``/``origin`` mark entries registered automatically from
    method-call results (aliases with the reserved ``@`` prefix); user-posted
    entries (BUILD/COPY) never carry them.
    """
    entry = {"object": obj, "payload": payload, "typename": typename}
    if auto:
        entry["auto"] = True
        if origin is not None:
            entry["origin"] = origin
    return entry


def entry_typename(obj) -> str:
    """Display name for a stored object's type."""
    module = type(obj).__module__
    name = type(obj).__name__
    if module.startswith("QuantLib"):
        return f"QuantLib.{name}"
    return name
