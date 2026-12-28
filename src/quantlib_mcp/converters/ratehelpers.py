"""Rate helper converters.

The dictionaries are copied verbatim from ``quantlib_xloil/ratehelpers.py`` in
the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork:

- the ``xloil`` Excel layer is not copied; invalid values raise a ValueError
  listing all valid keys,
- the fork's ``_qBondPriceType`` / ``QL_BOND_PRICE_TYPE`` are not copied here:
  that copy maps CLEAN/DIRTY swapped (a bug); the single bond price type
  converter lives in ``bonds.py``,
- the fork's ``qQuoteHandle`` converter is not copied: the MCP server builds
  handles via the ``$call`` wrapper and the plain ``QuoteHandle`` constructor.
"""

import QuantLib as ql

from .utilities import enum_value

QL_PILLAR_CHOICE = {
    "CUSTOMDATE": ql.Pillar.CustomDate,
    "LASTRELEVANTDATE": ql.Pillar.LastRelevantDate,
    "MATURITYDATE": ql.Pillar.MaturityDate,
}

QL_FUTURES_TYPE = {
    "ASX": ql.Futures.ASX,
    "CUSTOM": ql.Futures.Custom,
    "IMM": ql.Futures.IMM,
}


def _qPillarChoice(s: str) -> int:
    return enum_value(s, QL_PILLAR_CHOICE, type_name="pillar choice")


def _qFuturesType(s: str) -> int:
    return enum_value(s, QL_FUTURES_TYPE, type_name="futures type")


def qPillarChoice(s: str) -> int:
    """Convert a pillar choice string (e.g. 'MATURITYDATE') to a ql.Pillar enum."""
    return _qPillarChoice(s)


def qFuturesType(s: str) -> int:
    """Convert a futures type string (e.g. 'IMM') to a ql.Futures enum."""
    return _qFuturesType(s)
