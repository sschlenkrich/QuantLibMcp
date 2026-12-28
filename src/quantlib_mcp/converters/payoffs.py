"""Payoff converters.

``QL_OPTION_TYPE`` is copied verbatim from ``quantlib_xloil/payoffs.py`` in the
QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys; the UNKNOWN sentinel key is
kept but excluded from lookup. This module now backs the ``$optiontype``
wrapper (previously an inline dictionary in ``serialization.py``).
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_OPTION_TYPE = {
    "CALL": ql.Option.Call,
    "PUT": ql.Option.Put,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qOptionType(option_type: str) -> int:
    return enum_value(option_type, QL_OPTION_TYPE, type_name="option type")


def qOptionType(option_type: str) -> int:
    """Convert an option type string (e.g. 'CALL') to ql.Option.Call / ql.Option.Put."""
    return _qOptionType(option_type)
