"""Structural validation and normalization helpers for the Runtime data model.

These helpers implement *structural* validation only — required fields, type
integrity, and normalization of sequences/mappings into immutable forms. They
carry no constitutional meaning and make no decisions; they check that a value
is well-formed as data, nothing more.

This is a private module shared by the Runtime's internal data structures.
Consumers must not import it (see the Runtime import contract).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from types import MappingProxyType
from typing import Any, TypeVar

_T = TypeVar("_T")

# A shared, read-only empty mapping used as an immutable default. Using a frozen
# proxy (rather than a mutable ``dict``) keeps defaults from being shared mutable
# state and is safe to reuse across every instance.
_EMPTY_STR_MAP: Mapping[str, str] = MappingProxyType({})


def _require_non_empty_str(value: object, field_name: str) -> str:
    """Return ``value`` if it is a non-empty ``str``; otherwise raise."""
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a str, got {type(value).__name__}")
    if not value:
        raise ValueError(f"{field_name} must be a non-empty str")
    return value


def _freeze_str_tuple(value: object, field_name: str) -> tuple[str, ...]:
    """Normalize a sequence of non-empty strings into an immutable tuple."""
    if isinstance(value, str) or not isinstance(value, Sequence):
        raise TypeError(
            f"{field_name} must be a sequence of str, got {type(value).__name__}"
        )
    return tuple(_require_non_empty_str(item, f"{field_name} item") for item in value)


def _freeze_object_tuple(
    value: object, item_type: type[_T], field_name: str
) -> tuple[_T, ...]:
    """Normalize a sequence of ``item_type`` instances into an immutable tuple."""
    if isinstance(value, str) or not isinstance(value, Sequence):
        raise TypeError(
            f"{field_name} must be a sequence of {item_type.__name__}, "
            f"got {type(value).__name__}"
        )
    result: list[_T] = []
    for index, item in enumerate(value):
        if not isinstance(item, item_type):
            raise TypeError(
                f"{field_name}[{index}] must be {item_type.__name__}, "
                f"got {type(item).__name__}"
            )
        result.append(item)
    return tuple(result)


def _freeze_str_mapping(value: object, field_name: str) -> Mapping[str, str]:
    """Normalize a str-to-str mapping into a read-only mapping."""
    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be a mapping, got {type(value).__name__}")
    frozen: dict[str, str] = {}
    for key, val in value.items():
        if not isinstance(key, str):
            raise TypeError(f"{field_name} keys must be str, got {type(key).__name__}")
        if not isinstance(val, str):
            raise TypeError(
                f"{field_name} values must be str, got {type(val).__name__}"
            )
        frozen[key] = val
    return MappingProxyType(frozen)


def _require_mapping(value: object, context: str) -> Mapping[str, Any]:
    """Return ``value`` if it is a mapping (used when deserializing)."""
    if not isinstance(value, Mapping):
        raise TypeError(f"{context} data must be a mapping, got {type(value).__name__}")
    return value


def _require_field(data: Mapping[str, Any], key: str, context: str) -> Any:
    """Return ``data[key]`` or raise a clear error if it is absent."""
    try:
        return data[key]
    except KeyError:
        raise ValueError(f"{context} requires field '{key}'") from None


def _require_sequence(value: object, field_name: str) -> Sequence[Any]:
    """Return ``value`` if it is a non-str sequence (used when deserializing)."""
    if isinstance(value, str) or not isinstance(value, Sequence):
        raise TypeError(f"{field_name} must be a sequence, got {type(value).__name__}")
    return value


def _parse_datetime(value: object, context: str) -> datetime:
    """Coerce a serialized timestamp into a :class:`datetime` (used on load)."""
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        raise TypeError(
            f"{context} created_at must be a datetime or ISO 8601 str, "
            f"got {type(value).__name__}"
        )
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        raise ValueError(
            f"{context} has an invalid created_at timestamp: {value!r}"
        ) from None


def _require_aware_datetime(value: object, field_name: str) -> datetime:
    """Return ``value`` if it is a timezone-aware datetime; otherwise raise."""
    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a datetime, got {type(value).__name__}")
    if value.tzinfo is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    return value
