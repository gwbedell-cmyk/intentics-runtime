"""Private definitions of the constitutional evaluation plan.

An evaluation plan is a **descriptive, typed, immutable** structure. It records
the *intended* path of a future constraint evaluation: an ordered list of steps,
each naming one constraint (by identifier) that would be evaluated later. It is
a plan, not a run.

A plan **decides nothing**. It never evaluates whether a constraint passes or
fails, applies policy, verifies evidence, processes testimony, scores, judges,
enforces, compiles, executes, escalates, allows, denies, or decides. Ordering
steps is not judging them: the order is descriptive intent, not a verdict.

Like the object model, these are frozen dataclasses whose only logic is
*structural* validation and *explicit* dict-based serialization.

This is a private module. Consumers must import the plan objects through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import datetime
from typing import Any

from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _parse_datetime,
    _require_aware_datetime,
    _require_field,
    _require_mapping,
    _require_non_empty_str,
    _require_sequence,
)


@dataclass(frozen=True, slots=True)
class ConstitutionalEvaluationStep:
    """One step of an evaluation plan.

    A step names exactly one constraint (by identifier) that a future evaluation
    would consider, and carries its own identifier so steps can be ordered and
    de-duplicated. It may also carry an optional ``group`` — a descriptive
    grouping/category label used to organize steps within a plan (for example,
    to record that several steps belong to the same phase). A step records *what
    would be looked at* and *how it is grouped*; it holds no result, outcome,
    verdict, or score, because none is computed here. The group is a label, not a
    judgement.
    """

    identifier: str
    constraint_identifier: str
    group: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identifier", _require_non_empty_str(self.identifier, "identifier")
        )
        object.__setattr__(
            self,
            "constraint_identifier",
            _require_non_empty_str(self.constraint_identifier, "constraint_identifier"),
        )
        if self.group is not None:
            object.__setattr__(
                self, "group", _require_non_empty_str(self.group, "group")
            )

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "identifier": self.identifier,
            "constraint_identifier": self.constraint_identifier,
        }
        if self.group is not None:
            data["group"] = self.group
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstitutionalEvaluationStep:
        data = _require_mapping(data, cls.__name__)
        return cls(
            identifier=_require_field(data, "identifier", cls.__name__),
            constraint_identifier=_require_field(
                data, "constraint_identifier", cls.__name__
            ),
            group=data.get("group"),
        )


@dataclass(frozen=True, slots=True)
class ConstitutionalEvaluationPlan:
    """A descriptive plan for a future constraint evaluation.

    The plan references the request it is for (by identifier), carries a trace
    identifier and a creation timestamp, and lists the ordered steps that a
    future evaluation *would* take. It records intent only: it does not evaluate
    any constraint, produce any outcome, or decide anything.

    Structural invariants (plan well-formedness, not judgement):

    * the plan, trace, and request identifiers are non-empty strings;
    * ``created_at`` is timezone-aware;
    * every step is a well-formed ``ConstitutionalEvaluationStep``; and
    * step identifiers are unique within the plan.
    """

    identifier: str
    trace_id: str
    request_identifier: str
    created_at: datetime
    steps: Sequence[ConstitutionalEvaluationStep] = ()
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identifier", _require_non_empty_str(self.identifier, "identifier")
        )
        object.__setattr__(
            self, "trace_id", _require_non_empty_str(self.trace_id, "trace_id")
        )
        object.__setattr__(
            self,
            "request_identifier",
            _require_non_empty_str(self.request_identifier, "request_identifier"),
        )
        object.__setattr__(
            self, "created_at", _require_aware_datetime(self.created_at, "created_at")
        )
        object.__setattr__(
            self,
            "steps",
            _freeze_object_tuple(self.steps, ConstitutionalEvaluationStep, "steps"),
        )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )
        self._reject_duplicate_step_identifiers()

    def _reject_duplicate_step_identifiers(self) -> None:
        seen: set[str] = set()
        for step in self.steps:
            if step.identifier in seen:
                raise ValueError(f"duplicate step identifier: {step.identifier!r}")
            seen.add(step.identifier)

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "trace_id": self.trace_id,
            "request_identifier": self.request_identifier,
            "created_at": self.created_at.isoformat(),
            "steps": [step.to_dict() for step in self.steps],
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstitutionalEvaluationPlan:
        data = _require_mapping(data, cls.__name__)
        raw_steps = _require_sequence(data.get("steps", ()), f"{cls.__name__} 'steps'")
        return cls(
            identifier=_require_field(data, "identifier", cls.__name__),
            trace_id=_require_field(data, "trace_id", cls.__name__),
            request_identifier=_require_field(data, "request_identifier", cls.__name__),
            created_at=_parse_datetime(
                _require_field(data, "created_at", cls.__name__), cls.__name__
            ),
            steps=tuple(
                ConstitutionalEvaluationStep.from_dict(item) for item in raw_steps
            ),
            metadata=data.get("metadata", _EMPTY_STR_MAP),
        )
