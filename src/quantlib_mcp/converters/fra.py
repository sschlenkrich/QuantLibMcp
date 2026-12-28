"""FRA converters.

``QL_POSITION`` maps position strings to ``ql.Position`` enums. Invalid
values raise a ValueError listing all valid keys.
"""

import QuantLib as ql

from .utilities import enum_value

QL_POSITION = {
    "LONG": ql.Position.Long,
    "SHORT": ql.Position.Short,
}


def _qPosition(position: str) -> int:
    return enum_value(position, QL_POSITION, type_name="position")


def qPosition(position: str) -> int:
    """Convert a position string (e.g. 'LONG') to a ql.Position enum."""
    return _qPosition(position)
