"""Day-count convention converters.

``QL_DAYCOUNTER`` is copied verbatim from ``quantlib_xloil/daycounters.py``
in the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil),
except that the UNKNOWN sentinel maps to ``None``. The dictionary
intentionally maps three spellings to each counter:

- canonical:    ``ACTUAL360``, ``ACTUAL365FIXED``, ``THIRTY360``, ...
- display names: ``ACTUAL/360``, ``ACTUAL/365 (FIXED)``, ``30/360 (BOND BASIS)``, ...
- shortcuts:    ``ACT/360``, ``ACT/365``, ``30/360``

Entries are classes or zero-arg lambda factories; ``_qDayCounter`` resolves
them with ``enum_instance``, which calls the factory. The ``xloil`` Excel
layer is not copied.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, enum_instance

QL_DAYCOUNTER = {
    "ACTUAL360": ql.Actual360,
    "ACTUAL364": ql.Actual364,
    "ACTUAL36525": ql.Actual36525,
    "ACTUAL365FIXED": ql.Actual365Fixed,
    "ACTUAL366": ql.Actual366,
    "ACTUALACTUAL": lambda: ql.ActualActual(ql.ActualActual.ISMA),
    "BUSINESS252": ql.Business252,
    "ONEDAYCOUNTER": ql.OneDayCounter,
    "SIMPLEDAYCOUNTER": ql.SimpleDayCounter,
    "THIRTY360": lambda: ql.Thirty360(ql.Thirty360.ISMA),
    "THIRTY365": ql.Thirty365,
    # display names
    "ACTUAL/360": ql.Actual360,
    "ACTUAL/364": ql.Actual364,
    "ACTUAL/365.25": ql.Actual36525,
    "ACTUAL/365 (FIXED)": ql.Actual365Fixed,
    "ACTUAL/366": ql.Actual366,
    "ACTUAL/ACTUAL (ISMA)": lambda: ql.ActualActual(ql.ActualActual.ISMA),
    "BUSINESS/252(BRAZIL)": ql.Business252,
    "1/1": ql.OneDayCounter,
    "SIMPLE": ql.SimpleDayCounter,
    "30/360 (BOND BASIS)": lambda: ql.Thirty360(ql.Thirty360.BondBasis),
    "30/365": ql.Thirty365,
    # short cuts
    "ACT/360": ql.Actual360,
    "ACT/365": ql.Actual365Fixed,
    "30/360": lambda: ql.Thirty360(ql.Thirty360.BondBasis),
    #
    UNKNOWN_KEY: None,
}


def _qDayCounter(name) -> ql.DayCounter:
    return enum_instance(name, QL_DAYCOUNTER, ql.DayCounter)


def qDayCounter(name) -> ql.DayCounter:
    """Convert a day-counter string (e.g. 'ACT/360') to a ql.DayCounter."""
    return _qDayCounter(name)


def xDayCounter(daycounter: ql.DayCounter) -> str:
    """Return the canonical display name of a ql.DayCounter."""
    return daycounter.name()
