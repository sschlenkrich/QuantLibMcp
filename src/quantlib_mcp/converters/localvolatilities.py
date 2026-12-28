"""Local volatility converters.

``QL_FIXEDLOCALVOL_SURFACE_EXTRAPOLATION`` is copied verbatim from
``quantlib_xloil/localvolatilities.py`` in the QuantLibXlOil fork
(https://github.com/sschlenkrich/QuantLibXlOil). Adaptations vs. the fork:
the ``xloil`` Excel layer is not copied; invalid values raise a ValueError
listing all valid keys; the UNKNOWN sentinel key is kept but excluded from
lookup.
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
