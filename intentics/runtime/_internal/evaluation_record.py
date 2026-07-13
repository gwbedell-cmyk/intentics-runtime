"""Private definition of the constitutional evaluation record.

This module defines a **typed, immutable, in-memory audit record** for a completed
CRL rule-set evaluation run (Sprint 15). A
:class:`ConstitutionalEvaluationRecord` *binds together* — by reference — what was
evaluated (the request), against what closed input (RFC-0006), using which rule
set, and the per-rule outcomes that were produced (the embedded
:class:`CRLRuleSetEvaluationResult`). It records; it does not decide.

What it is **not**. The record is not a constitutional decision and adds no
interpretation to what it holds. It carries:

* **no aggregate verdict** and **no summary counts**;
* **no** allow / deny / authorize / compliant / enforce / escalate field;
* **no** score, rank, risk, legitimacy, or decision field.

Recording *that* an evaluation happened, and preserving its per-rule outcomes, is
not the same as ruling on them. Combining outcomes into a constitutional decision
is a later, separately-reviewed layer.

Timestamp. Unlike a pure CRL verdict result — which is a pure function of
``(rule, input)`` and therefore carries **no timestamp** (RFC-0005 §18) — this is
an *operational audit* record, so it carries a ``created_at``. That timestamp
belongs to the **record** (when this audit entry was created), not to the CRL
verdict: the embedded :class:`CRLRuleSetEvaluationResult` and every
:class:`CRLEvaluationResult` inside it remain timestamp-free. So that the Runtime
still reads no clock, ``created_at`` is **supplied by the caller** and must be
timezone-aware; this container embeds no clock (the same discipline as
:class:`RuntimeResult`).

This is a private module. Consumers must import the record through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import datetime
from typing import Any

from intentics.runtime._internal.rule_set_evaluator import CRLRuleSetEvaluationResult
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_str_mapping,
    _require_aware_datetime,
    _require_non_empty_str,
)


@dataclass(frozen=True, slots=True)
class ConstitutionalEvaluationRecord:
    """An immutable audit record for one CRL rule-set evaluation run.

    It binds references to the request, the closed evaluation input, and the rule
    set, and embeds the rule-set evaluation result verbatim. It interprets none of
    them: there is no aggregate verdict, no summary, and no decision surface.

    Fields:

    * ``record_id`` — identifier of this audit record.
    * ``trace_id`` — the trace identifier of the evaluation (must match the
      embedded result's ``trace_id``, binding the record to its result).
    * ``request_identifier`` — a reference to the originating request.
    * ``evaluation_input_reference`` — a reference to the closed RFC-0006 input
      that was evaluated (typically its trace identifier).
    * ``result`` — the embedded :class:`CRLRuleSetEvaluationResult`, preserved
      whole (its ordered per-rule outcomes are not aggregated).
    * ``created_at`` — a timezone-aware timestamp for *the record* (operational
      audit metadata; supplied by the caller, not read from a clock here).
    * ``rule_set_reference`` — an optional reference to the rule set, if the caller
      has one (a ``CRLRuleSet`` has no intrinsic identifier).
    * ``metadata`` — optional descriptive string-to-string metadata.
    """

    record_id: str
    trace_id: str
    request_identifier: str
    evaluation_input_reference: str
    result: CRLRuleSetEvaluationResult
    created_at: datetime
    rule_set_reference: str | None = None
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "record_id", _require_non_empty_str(self.record_id, "record_id")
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
            self,
            "evaluation_input_reference",
            _require_non_empty_str(
                self.evaluation_input_reference, "evaluation_input_reference"
            ),
        )
        if not isinstance(self.result, CRLRuleSetEvaluationResult):
            raise TypeError(
                "result must be a CRLRuleSetEvaluationResult, "
                f"got {type(self.result).__name__}"
            )
        _require_aware_datetime(self.created_at, "created_at")
        if self.rule_set_reference is not None:
            object.__setattr__(
                self,
                "rule_set_reference",
                _require_non_empty_str(self.rule_set_reference, "rule_set_reference"),
            )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

        # Integrity: the record's trace must match the result it embeds.
        if self.trace_id != self.result.trace_id:
            raise ValueError(
                "trace_id must match the embedded result's trace_id "
                f"({self.trace_id!r} != {self.result.trace_id!r})"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_id": self.record_id,
            "trace_id": self.trace_id,
            "request_identifier": self.request_identifier,
            "evaluation_input_reference": self.evaluation_input_reference,
            "rule_set_reference": self.rule_set_reference,
            "result": self.result.to_dict(),
            "created_at": self.created_at.isoformat(),
            "metadata": dict(self.metadata),
        }
