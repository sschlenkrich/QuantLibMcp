"""Basket option converters.

``QL_OPERATOR_SPLITTING_SPREAD_ENGINE_ORDER`` maps engine-order strings to
``ql.OperatorSplittingSpreadEngine`` enums. Invalid values raise a ValueError
listing all valid keys; the UNKNOWN sentinel key is kept in the dictionary
but excluded from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_OPERATOR_SPLITTING_SPREAD_ENGINE_ORDER = {
    "FIRST": ql.OperatorSplittingSpreadEngine.First,
    "SECOND": ql.OperatorSplittingSpreadEngine.Second,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qOperatorSplittingSpreadEngineOrder(s: str) -> int:
    return enum_value(
        s, QL_OPERATOR_SPLITTING_SPREAD_ENGINE_ORDER, type_name="operator splitting spread engine order"
    )


def qOperatorSplittingSpreadEngineOrder(s: str) -> int:
    """Convert an engine order string (e.g. 'FIRST') to a ql.OperatorSplittingSpreadEngine enum."""
    return _qOperatorSplittingSpreadEngineOrder(s)
