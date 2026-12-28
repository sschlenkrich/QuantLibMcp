"""Swap converters.

The dictionaries are copied verbatim from ``quantlib_xloil/swap.py`` in the
QuantLibXlOil fork (https://github.com/sschlenkrich/QuantLibXlOil).
Adaptations vs. the fork: the ``xloil`` Excel layer is not copied; invalid
values raise a ValueError listing all valid keys. ``_qSwapType`` keeps the
fork's int/float handling (JSON payloads may carry plain numbers).
"""

import QuantLib as ql

from .utilities import enum_value

QL_SWAP_TYPE = {
    "PAYER": ql.Swap.Payer,
    "RECEIVER": ql.Swap.Receiver,
    "1": ql.Swap.Payer,
    "-1": ql.Swap.Receiver,
    "1.0": ql.Swap.Payer,
    "-1.0": ql.Swap.Receiver,
}

QL_MTM_CROSS_CURRENCY_BASIS_SWAP_TYPE = {
    "PAYFXBASECURRENCY": ql.MtMCrossCurrencyBasisSwap.PayFxBaseCurrency,
    "RECEIVEFXBASECURRENCY": ql.MtMCrossCurrencyBasisSwap.ReceiveFxBaseCurrency,
}


def _qSwapType(swap_type) -> int:
    if isinstance(swap_type, (int, float)) and not isinstance(swap_type, bool):
        return enum_value(str(swap_type), QL_SWAP_TYPE, type_name="swap type")
    return enum_value(swap_type, QL_SWAP_TYPE, type_name="swap type")


def _qMtMCrossCurrencyBasisSwapType(swap_type: str) -> int:
    return enum_value(
        swap_type, QL_MTM_CROSS_CURRENCY_BASIS_SWAP_TYPE, type_name="MtM cross-currency basis swap type"
    )


def qSwapType(swap_type) -> int:
    """Convert a swap type ('PAYER'/'RECEIVER' or 1/-1) to a ql.Swap enum."""
    return _qSwapType(swap_type)


def qMtMCrossCurrencyBasisSwapType(swap_type: str) -> int:
    """Convert an MtM basis swap type string (e.g. 'PAYFXBASECURRENCY') to a ql enum."""
    return _qMtMCrossCurrencyBasisSwapType(swap_type)
