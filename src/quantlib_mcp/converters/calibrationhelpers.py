"""Calibration helper converters.

``QL_BLACK_CALIBRATION_HELPER_ERROR_TYPE`` maps error-type strings to
``ql.BlackCalibrationHelper`` enums. Invalid values raise a ValueError
listing all valid keys; the UNKNOWN sentinel key is kept in the dictionary
but excluded from lookup.
"""

import QuantLib as ql

from .utilities import UNKNOWN_KEY, UNKNOWN_VALUE, enum_value

QL_BLACK_CALIBRATION_HELPER_ERROR_TYPE = {
    "IMPLIEDVOL": ql.BlackCalibrationHelper.ImpliedVolError,
    "PRICE": ql.BlackCalibrationHelper.PriceError,
    "RELATIVEPRICE": ql.BlackCalibrationHelper.RelativePriceError,
    UNKNOWN_KEY: UNKNOWN_VALUE,
}


def _qBlackCalibrationHelperErrorType(s: str) -> int:
    return enum_value(s, QL_BLACK_CALIBRATION_HELPER_ERROR_TYPE, type_name="calibration helper error type")


def qBlackCalibrationHelperErrorType(s: str) -> int:
    """Convert an error type string (e.g. 'PRICE') to a ql.BlackCalibrationHelper enum."""
    return _qBlackCalibrationHelperErrorType(s)
