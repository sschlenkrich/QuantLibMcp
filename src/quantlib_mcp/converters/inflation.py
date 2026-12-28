"""Inflation converters.

The dictionaries are copied verbatim from ``quantlib_xloil/inflation.py`` in
the QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys; UNKNOWN sentinel keys are
kept but excluded from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_CPI_INTERPOLATION_TYPE = {
    "ASINDEX": ql.CPI.AsIndex,
    "FLAT": ql.CPI.Flat,
    "LINEAR": ql.CPI.Linear,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}

QL_YOY_INFLATION_CAPFLOOR_TYPE = {
    "CAP": ql.YoYInflationCapFloor.Cap,
    "FLOOR": ql.YoYInflationCapFloor.Floor,
    "COLLAR": ql.YoYInflationCapFloor.Collar,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qCPIInterpolationType(interpolation_type: str) -> int:
    return enum_value(interpolation_type, QL_CPI_INTERPOLATION_TYPE, type_name="CPI interpolation type")


def _qYoYInflationCapFloorType(capfloor_type: str) -> int:
    return enum_value(capfloor_type, QL_YOY_INFLATION_CAPFLOOR_TYPE, type_name="YoY inflation cap/floor type")


def qCPIInterpolationType(interpolation_type: str) -> int:
    """Convert a CPI interpolation type string (e.g. 'FLAT') to a ql.CPI enum."""
    return _qCPIInterpolationType(interpolation_type)


def qYoYInflationCapFloorType(capfloor_type: str) -> int:
    """Convert a YoY cap/floor type string (e.g. 'CAP') to a ql.YoYInflationCapFloor enum."""
    return _qYoYInflationCapFloorType(capfloor_type)
