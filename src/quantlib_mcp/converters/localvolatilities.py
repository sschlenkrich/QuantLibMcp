"""Local volatility converters.

``QL_FIXEDLOCALVOL_SURFACE_EXTRAPOLATION`` maps extrapolation strings to
``ql.FixedLocalVolSurface`` enums. Invalid values raise a ValueError listing
all valid keys; the UNKNOWN sentinel key is kept in the dictionary but
excluded from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_FIXEDLOCALVOL_SURFACE_EXTRAPOLATION = {
    "CONSTANT": ql.FixedLocalVolSurface.ConstantExtrapolation,
    "DEFAULT": ql.FixedLocalVolSurface.InterpolatorDefaultExtrapolation,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qFixedLocalVolSurfaceExtrapolation(s: str) -> int:
    return enum_value(s, QL_FIXEDLOCALVOL_SURFACE_EXTRAPOLATION, type_name="local vol surface extrapolation")


def qFixedLocalVolSurfaceExtrapolation(s: str) -> int:
    """Convert an extrapolation string (e.g. 'CONSTANT') to a ql.FixedLocalVolSurface enum."""
    return _qFixedLocalVolSurfaceExtrapolation(s)
