"""Session object repositories (port of DiffFusionServerMcp.jl src/lib/Repository.jl).

The global dictionary maps session_id -> OrderedDict(alias -> entry), where
each entry is a dict with keys:

- ``object``:   the stored value (a QuantLib object for BUILD, the raw JSON
                value for COPY),
- ``payload``:  the originally posted JSON payload (echoed back by GET,
                since QuantLib objects have no round-trip serialiser like
                DiffFusion.jl's),
- ``typename``: display name of the stored object's type.

Unlike the reference, repositories start empty: the reference pre-populates
static DiffFusion objects (booleans, enum values) because its serialisation
format references them by alias; QuantLibMcp payloads use typed $-wrappers
instead, so no pre-population is needed.
"""

import uuid
from collections import OrderedDict

_REPOSITORIES = OrderedDict()


def repository_session_id() -> str:
    """Generate a new unique session ID and create its repository."""
    session_id = str(uuid.uuid4())
    _REPOSITORIES[session_id] = OrderedDict()
    return session_id


def has_session(session_id: str) -> bool:
    return session_id in _REPOSITORIES


def repository(session_id: str) -> OrderedDict:
    """Get the repository for a session ID. Callers check has_session first."""
    return _REPOSITORIES[session_id]


def delete_repository(session_id: str) -> bool:
    """Remove a session repository. Returns True if deleted, False if absent."""
    if session_id in _REPOSITORIES:
        del _REPOSITORIES[session_id]
        return True
    return False


def make_entry(obj, payload, typename: str) -> dict:
    return {"object": obj, "payload": payload, "typename": typename}


def entry_typename(obj) -> str:
    """Display name for a stored object's type."""
    module = type(obj).__module__
    name = type(obj).__name__
    if module.startswith("QuantLib"):
        return f"QuantLib.{name}"
    return name
