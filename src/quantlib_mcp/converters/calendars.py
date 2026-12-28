"""Calendar converters.

The pattern is copied from ``quantlib_xloil/calendars.py`` in the QuantLibXlOil
fork (https://github.com/sschlenkrich/QuantLibXlOil): entries are classes or
zero-arg lambda factories, resolved with ``enum_instance``.

The dictionary now carries the fork's full calendar set; every entry was
verified to evaluate against the QuantLib Python bindings (QuantLib 1.44.1).
Adaptations vs. the fork:

- ``EURIBOR SWAP CALENDAR`` -> TARGET (Euribor fixings follow TARGET days),
- ``LIBOR SWAP CALENDAR`` -> UnitedKingdom (Libor was fixed in London),
- ``NETHERLANDS`` -> TARGET proxy: the QuantLib Python bindings expose no
  Netherlands calendar class,
- ``NYSE``, ``SOFR``, ``US GOVERNMENTBOND``, ``UK``, ``GBR``, ``TOKYO`` are
  aliases kept from the earlier liquid-markets subset,
- the fork's ``BESPOKECALENDAR`` / ``JOINTCALENDAR`` dictionary entries and
  its ``BESPOKECALENDAR(...)`` / ``JOINTCALENDAR(...)`` string syntax (with
  its name registries) are out of scope for the PoC and not copied; the
  joint calendar *rule* enum (``QL_JOINTCALENDARRULE``) is ported so
  ``ql.JointCalendar`` can be built via constructor expressions,
- invalid names raise a ValueError listing all valid keys; the UNKNOWN
  sentinel key is kept but excluded from lookup.

Note on display names: in QuantLib >= 1.44 the Germany calendar markets are
named "German settlement", "Frankfurt stock exchange", "Xetra" and "Eurex"
(no market is named plain "Germany" anymore), and the default market of
``ql.Germany()`` is the Frankfurt stock exchange.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, enum_instance, enum_value

QL_CALENDAR = {
    # --- EUR rates ---
    "TARGET": ql.TARGET,
    "EURIBOR SWAP CALENDAR": ql.TARGET,
    # --- Argentina ---
    "ARGENTINA": ql.Argentina,
    "BUENOS AIRES STOCK EXCHANGE": ql.Argentina,
    # --- Australia ---
    "AUSTRALIA": ql.Australia,
    "AUSTRALIA SETTLEMENT": ql.Australia,
    # --- Austria ---
    "AUSTRIA": ql.Austria,
    "AUSTRIAN SETTLEMENT": ql.Austria,
    # --- Botswana ---
    "BOTSWANA": ql.Botswana,
    # --- Brazil ---
    "BRAZIL": ql.Brazil,
    "BRAZIL_EXCHANGE": lambda: ql.Brazil(ql.Brazil.Exchange),
    "BOVESPA": lambda: ql.Brazil(ql.Brazil.Exchange),
    # --- Canada ---
    "CANADA": ql.Canada,
    "CANADA_TSX": lambda: ql.Canada(ql.Canada.TSX),
    "TSX": lambda: ql.Canada(ql.Canada.TSX),
    # --- Chile ---
    "CHILE": ql.Chile,
    "SANTIAGO STOCK EXCHANGE": ql.Chile,
    # --- China ---
    "CHINA": ql.China,
    "CHINA_IB": lambda: ql.China(ql.China.IB),
    "CHINA INTER BANK MARKET": lambda: ql.China(ql.China.IB),
    "SHANGHAI STOCK EXCHANGE": ql.China,
    # --- Croatia ---
    "CROATIA": ql.Croatia,
    "ZAGREB STOCK EXCHANGE": ql.Croatia,
    # --- Czech Republic ---
    "CZECHREPUBLIC": ql.CzechRepublic,
    "PRAGUE STOCK EXCHANGE": ql.CzechRepublic,
    # --- Denmark / Finland ---
    "DENMARK": ql.Denmark,
    "FINLAND": ql.Finland,
    # --- France ---
    "FRANCE": ql.France,
    "FRENCH SETTLEMENT": ql.France,
    "FRANCE_EXCHANGE": lambda: ql.France(ql.France.Exchange),
    "PARIS STOCK EXCHANGE": lambda: ql.France(ql.France.Exchange),
    # --- Germany ---
    "GERMANY": ql.Germany,
    "FRANKFURT STOCK EXCHANGE": ql.Germany,
    "GERMANY_SETTLEMENT": lambda: ql.Germany(ql.Germany.Settlement),
    "GERMAN SETTLEMENT": lambda: ql.Germany(ql.Germany.Settlement),
    "GERMANY_XETRA": lambda: ql.Germany(ql.Germany.Xetra),
    "XETRA": lambda: ql.Germany(ql.Germany.Xetra),
    "GERMANY_EUREX": lambda: ql.Germany(ql.Germany.Eurex),
    "EUREX": lambda: ql.Germany(ql.Germany.Eurex),
    # --- Hong Kong ---
    "HONGKONG": ql.HongKong,
    "HONG KONG STOCK EXCHANGE": ql.HongKong,
    # --- Hungary ---
    "HUNGARY": ql.Hungary,
    # --- Iceland ---
    "ICELAND": ql.Iceland,
    "ICELAND STOCK EXCHANGE": ql.Iceland,
    # --- India ---
    "INDIA": ql.India,
    "NATIONAL STOCK EXCHANGE OF INDIA": ql.India,
    # --- Indonesia ---
    "INDONESIA": ql.Indonesia,
    "JAKARTA STOCK EXCHANGE": ql.Indonesia,
    # --- Israel ---
    "ISRAEL": ql.Israel,
    "TEL AVIV STOCK EXCHANGE": ql.Israel,
    "ISRAEL_TASE": lambda: ql.Israel(ql.Israel.TASE),
    "ISRAEL_SHIR": lambda: ql.Israel(ql.Israel.SHIR),
    "SHIR FIXING CALENDAR": lambda: ql.Israel(ql.Israel.SHIR),
    "ISRAEL_TELBOR": lambda: ql.Israel(ql.Israel.Telbor),
    "TELBOR FIXING CALENDAR": lambda: ql.Israel(ql.Israel.Telbor),
    # --- Italy ---
    "ITALY": ql.Italy,
    "ITALIAN SETTLEMENT": ql.Italy,
    "ITALY_EXCHANGE": lambda: ql.Italy(ql.Italy.Exchange),
    "MILAN STOCK EXCHANGE": lambda: ql.Italy(ql.Italy.Exchange),
    # --- Japan ---
    "JAPAN": ql.Japan,
    "TOKYO": ql.Japan,
    # --- Mexico ---
    "MEXICO": ql.Mexico,
    "MEXICAN STOCK EXCHANGE": ql.Mexico,
    # --- Malta ---
    "MALTA": ql.Malta,
    "MALTA STOCK EXCHANGE": ql.Malta,
    # --- Malaysia ---
    "MALAYSIA": ql.Malaysia,
    "KUALA LUMPUR STOCK EXCHANGE": ql.Malaysia,
    # --- Montenegro ---
    "MONTENEGRO": ql.Montenegro,
    "MONTENEGRO STOCK EXCHANGE": ql.Montenegro,
    # --- North Macedonia ---
    "NORTHMACEDONIA": ql.NorthMacedonia,
    "MACEDONIAN STOCK EXCHANGE": ql.NorthMacedonia,
    # --- Netherlands (proxy) ---
    "NETHERLANDS": ql.TARGET,
    # --- New Zealand ---
    "NEWZEALAND": ql.NewZealand,
    "NEW ZEALAND (WELLINGTON)": ql.NewZealand,
    "NEWZEALAND_AUCKLAND": lambda: ql.NewZealand(ql.NewZealand.Auckland),
    "NEW ZEALAND (AUCKLAND)": lambda: ql.NewZealand(ql.NewZealand.Auckland),
    # --- Norway ---
    "NORWAY": ql.Norway,
    # --- Philippines ---
    "PHILIPPINES": ql.Philippines,
    "PHILIPPINE STOCK EXCHANGE": ql.Philippines,
    # --- Poland ---
    "POLAND": ql.Poland,
    "POLAND SETTLEMENT": ql.Poland,
    "POLAND_WSE": lambda: ql.Poland(ql.Poland.WSE),
    "WARSAW STOCK EXCHANGE": lambda: ql.Poland(ql.Poland.WSE),
    # --- Romania ---
    "ROMANIA": ql.Romania,
    "BUCHAREST STOCK EXCHANGE": ql.Romania,
    # --- Russia ---
    "RUSSIA": ql.Russia,
    "RUSSIAN SETTLEMENT": ql.Russia,
    "RUSSIA_MOEX": lambda: ql.Russia(ql.Russia.MOEX),
    "MOSCOW EXCHANGE": lambda: ql.Russia(ql.Russia.MOEX),
    # --- Saudi Arabia ---
    "SAUDIARABIA": ql.SaudiArabia,
    # --- Serbia ---
    "SERBIA": ql.Serbia,
    "BELGRADE STOCK EXCHANGE": ql.Serbia,
    # --- Singapore ---
    "SINGAPORE": ql.Singapore,
    "SINGAPORE EXCHANGE": ql.Singapore,
    # --- Slovakia ---
    "SLOVAKIA": ql.Slovakia,
    "BRATISLAVA STOCK EXCHANGE": ql.Slovakia,
    # --- Slovenia ---
    "SLOVENIA": ql.Slovenia,
    "LJUBLJANA STOCK EXCHANGE": ql.Slovenia,
    # --- South Africa ---
    "SOUTHAFRICA": ql.SouthAfrica,
    "SOUTH AFRICA": ql.SouthAfrica,
    # --- South Korea ---
    "SOUTHKOREA": ql.SouthKorea,
    "SOUTH-KOREA EXCHANGE": ql.SouthKorea,
    "SOUTHKOREA_SETTLEMENT": lambda: ql.SouthKorea(ql.SouthKorea.Settlement),
    "SOUTH-KOREAN SETTLEMENT": lambda: ql.SouthKorea(ql.SouthKorea.Settlement),
    # --- Sweden / Switzerland ---
    "SWEDEN": ql.Sweden,
    "SWITZERLAND": ql.Switzerland,
    # --- Taiwan ---
    "TAIWAN": ql.Taiwan,
    "TAIWAN STOCK EXCHANGE": ql.Taiwan,
    # --- Thailand ---
    "THAILAND": ql.Thailand,
    "THAILAND STOCK EXCHANGE": ql.Thailand,
    # --- Turkey ---
    "TURKEY": ql.Turkey,
    # --- Ukraine ---
    "UKRAINE": ql.Ukraine,
    "UKRAINIAN STOCK EXCHANGE": ql.Ukraine,
    # --- United States ---
    "UNITEDSTATES": lambda: ql.UnitedStates(ql.UnitedStates.NYSE),
    "US_SETTLEMENT": lambda: ql.UnitedStates(ql.UnitedStates.Settlement),
    "US SETTLEMENT": lambda: ql.UnitedStates(ql.UnitedStates.Settlement),
    "NYSE": lambda: ql.UnitedStates(ql.UnitedStates.NYSE),
    "US_NYSE": lambda: ql.UnitedStates(ql.UnitedStates.NYSE),
    "NEWYORK": lambda: ql.UnitedStates(ql.UnitedStates.NYSE),
    "NYC": lambda: ql.UnitedStates(ql.UnitedStates.NYSE),
    "NEW YORK STOCK EXCHANGE": lambda: ql.UnitedStates(ql.UnitedStates.NYSE),
    "US GOVERNMENTBOND": lambda: ql.UnitedStates(ql.UnitedStates.GovernmentBond),
    "US_GOVERNMENTBOND": lambda: ql.UnitedStates(ql.UnitedStates.GovernmentBond),
    "US GOVERNMENT BOND MARKET": lambda: ql.UnitedStates(ql.UnitedStates.GovernmentBond),
    "SOFR": lambda: ql.UnitedStates(ql.UnitedStates.SOFR),
    "US_SOFR": lambda: ql.UnitedStates(ql.UnitedStates.SOFR),
    "SOFR FIXING CALENDAR": lambda: ql.UnitedStates(ql.UnitedStates.SOFR),
    "US_NERC": lambda: ql.UnitedStates(ql.UnitedStates.NERC),
    "NORTH AMERICAN ENERGY RELIABILITY COUNCIL": lambda: ql.UnitedStates(ql.UnitedStates.NERC),
    "US_LIBORIMPACT": lambda: ql.UnitedStates(ql.UnitedStates.LiborImpact),
    "US WITH LIBOR IMPACT": lambda: ql.UnitedStates(ql.UnitedStates.LiborImpact),
    "US_FEDERALRESERVE": lambda: ql.UnitedStates(ql.UnitedStates.FederalReserve),
    "FEDERAL RESERVE BANKWIRE SYSTEM": lambda: ql.UnitedStates(ql.UnitedStates.FederalReserve),
    # --- United Kingdom ---
    "UNITEDKINGDOM": ql.UnitedKingdom,
    "UK": ql.UnitedKingdom,
    "GBR": ql.UnitedKingdom,
    "LONDON": ql.UnitedKingdom,
    "LDN": ql.UnitedKingdom,
    "UK SETTLEMENT": ql.UnitedKingdom,
    "UK_SETTLEMENT": lambda: ql.UnitedKingdom(ql.UnitedKingdom.Settlement),
    "LONDON STOCK EXCHANGE": lambda: ql.UnitedKingdom(ql.UnitedKingdom.Exchange),
    "UK_EXCHANGE": lambda: ql.UnitedKingdom(ql.UnitedKingdom.Exchange),
    "UK_METALS": lambda: ql.UnitedKingdom(ql.UnitedKingdom.Metals),
    "LONDON METAL EXCHANGE": lambda: ql.UnitedKingdom(ql.UnitedKingdom.Metals),
    "LIBOR SWAP CALENDAR": ql.UnitedKingdom,
    # --- Uzbekistan ---
    "UZBEKISTAN": ql.Uzbekistan,
    "UZBEKISTAN STOCK EXCHANGE": ql.Uzbekistan,
    # --- special calendars ---
    "NULLCALENDAR": ql.NullCalendar,
    "WEEKENDSONLY": ql.WeekendsOnly,
    #
    UNKNOWN_KEY: None,
}

QL_JOINTCALENDARRULE = {
    "JOINBUSINESSDAYS": ql.JoinBusinessDays,
    "JOINHOLIDAYS": ql.JoinHolidays,
}


def _qCalendar(name) -> ql.Calendar:
    return enum_instance(name, QL_CALENDAR, ql.Calendar)


def _qJointCalendarRule(rule_name: str) -> int:
    return enum_value(rule_name, QL_JOINTCALENDARRULE, type_name="joint calendar rule")


def qCalendar(name) -> ql.Calendar:
    """Convert a calendar string (e.g. 'TARGET') to a ql.Calendar."""
    return _qCalendar(name)


def qJointCalendarRule(rule_name: str) -> int:
    """Convert a joint calendar rule string (e.g. 'JOINHOLIDAYS') to a ql rule enum."""
    return _qJointCalendarRule(rule_name)
