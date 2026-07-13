"""Private definitions of the Runtime result envelope.

This module defines a **typed, immutable, infrastructural** container that
future Runtime operations will use to return structured outcomes. It is
deliberately *not* a constitutional judgement:

* ``ResultStatus`` records whether an *operation* completed
  (``SUCCESS``/``FAILURE``) — it is not an allow/deny verdict, a score, or any
  constitutional decision.
* The envelope carries an optional payload, a structured error, metadata, a
  trace identifier, and a creation timestamp. It interprets none of them.

Like the constitutional object model, this module contains NO decision logic,
policy evaluation, testimony, evidence validation, scoring, escalation,
compiler, verifier, or execution behaviour. Its only logic is *structural*
validation and *explicit* dict-based serialization.

This is a private module. Consumers must import the result envelope through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import datetime
from enum import Enum
from typing import Any

from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_str_mapping,
    _parse_datetime,
    _require_aware_datetime,
    _require_field,
    _require_mapping,
    _require_non_empty_str,
)


class ResultStatus(Enum):
    """Whether a Runtime operation completed successfully.

    This is an *operational* status, not a constitutional outcome. ``SUCCESS``
    means an operation ran and produced a result; ``FAILURE`` means it did not.
    Neither value expresses any constitutional judgement.
    """

    SUCCESS = "success"
    FAILURE = "failure"


def _parse_status(value: object, context: str) -> ResultStatus:
    """Coerce a serialized status value into a :class:`ResultStatus`."""
    if isinstance(value, ResultStatus):
        return value
    try:
        return ResultStatus(value)
    except ValueError:
        raise ValueError(f"{context} has an invalid status: {value!r}") from None


@dataclass(frozen=True, slots=True)
class RuntimeErrorDetail:
    """Structured information about a failure.

    Errors are structured data — a machine-readable ``code``, a human-readable
    ``message``, and optional descriptive ``details`` — rather than a loose
    string. This module attaches no meaning to any particular code.
    """

    code: str
    message: str
    details: Mapping[str, str] = dataclass_field(default_factory=lambda: _EMPTY_STR_MAP)

    def __post_init__(self) -> None:
        object.__setattr__(self, "code", _require_non_empty_str(self.code, "code"))
        object.__setattr__(
            self, "message", _require_non_empty_str(self.message, "message")
        )
        object.__setattr__(
            self, "details", _freeze_str_mapping(self.details, "details")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "details": dict(self.details),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RuntimeErrorDetail:
        data = _require_mapping(data, cls.__name__)
        return cls(
            code=_require_field(data, "code", cls.__name__),
            message=_require_field(data, "message", cls.__name__),
            details=data.get("details", _EMPTY_STR_MAP),
        )


@dataclass(frozen=True, slots=True)
class RuntimeResult:
    """A standard envelope for the outcome of a Runtime operation.

    The envelope is infrastructural: it describes *that* an operation produced
    an outcome and carries the associated data. It makes no constitutional
    decision and interprets none of its contents.

    Structural invariants (envelope consistency, not judgement):

    * a ``FAILURE`` result must carry an ``error``; and
    * a ``SUCCESS`` result must not carry an ``error``.

    The ``created_at`` timestamp must be timezone-aware so it is unambiguous.
    Callers supply it explicitly; this container embeds no clock.
    """

    status: ResultStatus
    trace_id: str
    created_at: datetime
    payload: Mapping[str, str] | None = None
    error: RuntimeErrorDetail | None = None
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        if not isinstance(self.status, ResultStatus):
            raise TypeError(
                f"status must be a ResultStatus, got {type(self.status).__name__}"
            )
        object.__setattr__(
            self, "trace_id", _require_non_empty_str(self.trace_id, "trace_id")
        )
        _require_aware_datetime(self.created_at, "created_at")
        if self.payload is not None:
            object.__setattr__(
                self, "payload", _freeze_str_mapping(self.payload, "payload")
            )
        if self.error is not None and not isinstance(self.error, RuntimeErrorDetail):
            raise TypeError(
                f"error must be a RuntimeErrorDetail, got {type(self.error).__name__}"
            )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

        # Structural consistency between status and error.
        if self.status is ResultStatus.FAILURE and self.error is None:
            raise ValueError("a FAILURE result must include an error detail")
        if self.status is ResultStatus.SUCCESS and self.error is not None:
            raise ValueError("a SUCCESS result must not include an error detail")

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "trace_id": self.trace_id,
            "created_at": self.created_at.isoformat(),
            "payload": None if self.payload is None else dict(self.payload),
            "error": None if self.error is None else self.error.to_dict(),
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RuntimeResult:
        data = _require_mapping(data, cls.__name__)
        raw_error = data.get("error")
        error = None if raw_error is None else RuntimeErrorDetail.from_dict(raw_error)
        return cls(
            status=_parse_status(
                _require_field(data, "status", cls.__name__), cls.__name__
            ),
            trace_id=_require_field(data, "trace_id", cls.__name__),
            created_at=_parse_datetime(
                _require_field(data, "created_at", cls.__name__), cls.__name__
            ),
            payload=data.get("payload"),
            error=error,
            metadata=data.get("metadata", _EMPTY_STR_MAP),
        )
