"""Converter layer: plain JSON values to QuantLib types and back.

The dictionaries and conversion functions are copies, adapted from the
QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil); see each
module's docstring for the adaptations. A later reconciliation with a shared
converter core is possible but out of scope for this PoC.
"""

from . import calendars, dates, daycounters, utilities

__all__ = ["calendars", "dates", "daycounters", "utilities"]
