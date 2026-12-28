"""Cap/floor converters.

``QL_CAPFLOOR_TYPE`` maps cap/floor/collar strings to the plain ints 0/1/2
(equal to ``ql.CapFloor.Cap`` / ``ql.CapFloor.Floor`` / ``ql.CapFloor.Collar``
in the Python bindings). Invalid values raise a ValueError listing all valid
keys.
"""

from .utilities import enum_value

QL_CAPFLOOR_TYPE = {
    "CAP": 0,
    "FLOOR": 1,
    "COLLAR": 2,
}


def _qCapFloorType(type: str) -> int:
    return enum_value(type, QL_CAPFLOOR_TYPE, type_name="cap/floor type")


def qCapFloorType(type: str) -> int:
    """Convert a cap/floor type string (e.g. 'CAP') to the ql.CapFloor type int."""
    return _qCapFloorType(type)
