"""Enum and collection conversion helpers.

Adapted from ``quantlib_xloil/utilities.py`` in the QuantLibXlOil fork
(https://github.com/sschlenkrich/QuantLibXlOil). Changes vs. the fork:

- the numpy dependency and the Excel-specific list helpers were dropped,
- error messages are self-describing: they enumerate all valid keys of the
  dictionary (excluding the UNKNOWN sentinel) so an LLM client can
  self-correct without human help,
- the UNKNOWN sentinel key is excluded from lookup, so passing "UNKNOWN"
  raises the same self-describing error instead of returning a sentinel,
- ``enum_instance`` tolerates non-callable entries (returns them as-is).
"""

import QuantLib as ql

UNKNOWN_KEY = "UNKNOWN"
UNKNOWN_VALUE = -1


def first_key(d: dict, value, default_value=None):
    """Returns the first key of a dictionary that has the specified value."""
    for k, v in d.items():
        if v == value:
            return k
    if not default_value:
        raise ValueError(f"Value {value} not found in dictionary.")
    return first_key(d, default_value, default_value=None)


def _valid_keys(enum_dict: dict) -> str:
    """Comma-separated list of valid keys, excluding the UNKNOWN sentinel."""
    return ", ".join(k for k in enum_dict if k != UNKNOWN_KEY)


def _type_name(value_type) -> str:
    name = getattr(value_type, "__name__", str(value_type))
    return name.split(".")[-1].lower()


def enum_value(key, enum_dict: dict, value_type=int, type_name: str | None = None):
    """Converts a string to an enum value using the provided dictionary.

    Raises a ValueError that lists all valid keys on unknown input.
    """
    if isinstance(key, value_type):  # handle default values
        return key
    if isinstance(key, str):
        k = key.strip().upper()
        if k in enum_dict and k != UNKNOWN_KEY:
            return enum_dict[k]
    name = type_name or _type_name(value_type)
    raise ValueError(
        f"Unknown {name}: {key!r}. Valid values are: {_valid_keys(enum_dict)}"
    )


def enum_instance(key, enum_dict: dict, value_type, type_name: str | None = None):
    """Converts a string to an instance using a dictionary of classes/factories.

    Entries may be classes, zero-arg lambda factories, or plain values;
    callables are invoked to create the instance. Raises a ValueError that
    lists all valid keys on unknown input.
    """
    if isinstance(key, value_type):
        return key
    if isinstance(key, str):
        k = key.strip().upper()
        if k in enum_dict and k != UNKNOWN_KEY:
            entry = enum_dict[k]
            return entry() if callable(entry) else entry
    name = type_name or _type_name(value_type)
    raise ValueError(
        f"Unknown {name}: {key!r}. Valid values are: {_valid_keys(enum_dict)}"
    )


def to_float_list(values) -> list[float]:
    if values is None:
        return []
    if isinstance(values, (int, float)):
        return [float(values)]
    if isinstance(values, (list, tuple)):
        return [float(v) for v in values]
    try:
        return [float(v) for v in list(values)]
    except Exception:
        raise ValueError(f"Cannot convert {values!r} to a list of floats.")


def to_float_matrix(values) -> list[list[float]]:
    if values is None:
        return []
    if isinstance(values, ql.Matrix):
        return [
            [float(values[i][j]) for j in range(values.columns())]
            for i in range(values.rows())
        ]
    return [[float(v) for v in row] for row in values]
