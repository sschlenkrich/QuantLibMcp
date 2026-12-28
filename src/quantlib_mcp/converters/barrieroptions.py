"""Barrier option converters.

The dictionaries map barrier strings to ``ql.Barrier``, ``ql.PartialBarrier``
and ``ql.DoubleBarrier`` enums. Invalid values raise a ValueError listing all
valid keys; UNKNOWN sentinel keys are kept in the dictionaries but excluded
from lookup.

Barrier engine classes (e.g. ``ql.VannaVolgaIKDoubleBarrierEngine``) are not
converted from strings; they are constructed via ``$call`` payloads or
constructor expressions.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_BARRIER_TYPE = {
    "DI": ql.Barrier.DownIn,
    "DOWNIN": ql.Barrier.DownIn,
    "DO": ql.Barrier.DownOut,
    "DOWNOUT": ql.Barrier.DownOut,
    "UI": ql.Barrier.UpIn,
    "UPIN": ql.Barrier.UpIn,
    "UO": ql.Barrier.UpOut,
    "UPOUT": ql.Barrier.UpOut,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_PARTIAL_BARRIER_RANGE = {
    "START": ql.PartialBarrier.Start,
    "ENDB1": ql.PartialBarrier.EndB1,
    "ENDB2": ql.PartialBarrier.EndB2,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_DOUBLE_BARRIER_TYPE = {
    "KIKO": ql.DoubleBarrier.KIKO,
    "KNOCKIN": ql.DoubleBarrier.KnockIn,
    "KNOCKOUT": ql.DoubleBarrier.KnockOut,
    "KOKI": ql.DoubleBarrier.KOKI,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qBarrierType(s: str) -> int:
    return enum_value(s, QL_BARRIER_TYPE, type_name="barrier type")


def _qPartialBarrierRange(s: str) -> int:
    return enum_value(s, QL_PARTIAL_BARRIER_RANGE, type_name="partial barrier range")


def _qDoubleBarrierType(s: str) -> int:
    return enum_value(s, QL_DOUBLE_BARRIER_TYPE, type_name="double barrier type")


def qBarrierType(s: str) -> int:
    """Convert a barrier type string (e.g. 'DOWNIN', 'UI') to a ql.Barrier enum."""
    return _qBarrierType(s)


def qPartialBarrierRange(s: str) -> int:
    """Convert a partial barrier range string (e.g. 'START') to a ql.PartialBarrier enum."""
    return _qPartialBarrierRange(s)


def qDoubleBarrierType(s: str) -> int:
    """Convert a double barrier type string (e.g. 'KIKO') to a ql.DoubleBarrier enum."""
    return _qDoubleBarrierType(s)
