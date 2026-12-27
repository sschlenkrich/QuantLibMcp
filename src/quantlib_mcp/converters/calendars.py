"""Calendar converters — liquid-markets subset.

The pattern is copied from ``quantlib_xloil/calendars.py`` in the
QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil): entries
are classes or zero-arg lambda factories, resolved with ``enum_instance``.
The dictionary is a liquid-markets subset of the fork's ~60 calendars; the
JointCalendar/BespokeCalendar registries are out of scope for the PoC.

Adaptations vs. the fork (keys the brief lists but the fork does not have,
or that QuantLib's Python bindings do not expose):

- ``EURIBOR SWAP CALENDAR`` -> TARGET (Euribor fixings follow TARGET days),
- ``LIBOR SWAP CALENDAR`` -> UnitedKingdom (Libor was fixed in London),
- ``NETHERLANDS`` -> TARGET proxy: the QuantLib Python bindings expose no
  Netherlands calendar class,
- ``NYSE``, ``SOFR``, ``US GOVERNMENTBOND``, ``UK``, ``GBR``, ``TOKYO`` are
  aliases added on top of the fork's spellings.

Note on display names: in QuantLib >= 1.44 the Germany calendar markets are
named "German settlement", "Frankfurt stock exchange", "Xetra" and "Eurex"
(no market is named plain "Germany" anymore), and the default market of
``ql.Germany()`` is the Frankfurt stock exchange.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, enum_instance

QL_CALENDAR = {
    # --- EUR rates ---
    "TARGET": ql.TARGET,
    "EURIBOR SWAP CALENDAR": ql.TARGET,
    # --- Germany ---
    "GERMANY": ql.Germany,
    "FRANKFURT STOCK EXCHANGE": ql.Germany,
    "GERMANY_SETTLEMENT": lambda: ql.Germany(ql.Germany.Settlement),
    "GERMANY_EUREX": lambda: ql.Germany(ql.Germany.Eurex),
    # --- United States ---
    "UNITEDSTATES": lambda: ql.UnitedStates(ql.UnitedStates.NYSE),
    "US_SETTLEMENT": lambda: ql.UnitedStates(ql.UnitedStates.Settlement),
    "NYSE": lambda: ql.UnitedStates(ql.UnitedStates.NYSE),
    "US GOVERNMENTBOND": lambda: ql.UnitedStates(ql.UnitedStates.GovernmentBond),
    "SOFR": lambda: ql.UnitedStates(ql.UnitedStates.SOFR),
    # --- United Kingdom ---
    "UNITEDKINGDOM": ql.UnitedKingdom,
    "UK": ql.UnitedKingdom,
    "GBR": ql.UnitedKingdom,
    "LONDON STOCK EXCHANGE": lambda: ql.UnitedKingdom(ql.UnitedKingdom.Exchange),
    "LIBOR SWAP CALENDAR": ql.UnitedKingdom,
    # --- Other European markets ---
    "FRANCE": ql.France,
    "ITALY": ql.Italy,
    "NETHERLANDS": ql.TARGET,
    "SWITZERLAND": ql.Switzerland,
    # --- Asia-Pacific ---
    "JAPAN": ql.Japan,
    "TOKYO": ql.Japan,
    "CHINA": ql.China,
    "CHINA_IB": lambda: ql.China(ql.China.IB),
    "AUSTRALIA": ql.Australia,
    "INDIA": ql.India,
    # --- Americas ---
    "CANADA": ql.Canada,
    "TSX": lambda: ql.Canada(ql.Canada.TSX),
    "BRAZIL": ql.Brazil,
    "BOVESPA": lambda: ql.Brazil(ql.Brazil.Exchange),
    # --- special calendars ---
    "NULLCALENDAR": ql.NullCalendar,
    "WEEKENDSONLY": ql.WeekendsOnly,
    #
    UNKNOWN_KEY: None,
}


def _qCalendar(name) -> ql.Calendar:
    return enum_instance(name, QL_CALENDAR, ql.Calendar)


def qCalendar(name) -> ql.Calendar:
    """Convert a calendar string (e.g. 'TARGET') to a ql.Calendar."""
    return _qCalendar(name)
