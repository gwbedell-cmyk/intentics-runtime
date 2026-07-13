"""Private definition of the constitutional evaluation recorder.

This module defines a small Runtime service that constructs
:class:`ConstitutionalEvaluationRecord` objects (Sprint 16) from existing Runtime
artifacts — a closed evaluation input and a rule-set evaluation result. Its purpose
is a **single, controlled construction path** so that applications do not
hand-assemble audit records inconsistently (mismatched references, forgotten
integrity checks, ad-hoc identifiers).

The recorder **constructs records only**. It does not persist, hash, sign, attest,
verify, or interpret records; and it does not evaluate, enforce, or decide
anything. In particular it never inspects the per-rule outcomes: it computes no
summary, counts no verdicts, and produces no aggregate result or decision.

What the recorder does:

* derives the record's references from the artifacts — ``trace_id`` and
  ``request_identifier`` and ``evaluation_input_reference`` come from the input and
  the result, so a caller cannot bind mismatched references by accident;
* enforces **trace/result integrity**: the evaluation input and the result must
  share a ``trace_id`` (i.e. the result was produced from *that* input), else
  construction fails clearly. This is the meaningful binding the Sprint 16 record
  integrity check backstops;
* fills in the operational **record identifier** and **timestamp** when the caller
  omits them, following the same convention as the Runtime's other operational
  construction layers (the request builder, intake validator, and input
  projection all mint a ``uuid4`` identifier and/or read the clock when a value is
  omitted). A caller may supply either explicitly for reproducible records.

Timestamp discipline (Sprint 16, unchanged): the ``created_at`` belongs to the
**record**, not to any CRL verdict. Pure CRL verdict results
(:class:`CRLEvaluationResult`, :class:`CRLRuleSetEvaluationResult`) remain
timestamp-free; only the operational record carries a time. The record dataclass
itself embeds no clock — the recorder, an operational service, supplies the value.

This is a private module. Consumers must import the recorder through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from datetime import datetime, timezone

from intentics.runtime._internal.evaluation_record import (
    ConstitutionalEvaluationRecord,
)
from intentics.runtime._internal.projection import ConstitutionalEvaluationInput
from intentics.runtime._internal.rule_set_evaluator import CRLRuleSetEvaluationResult
from intentics.runtime._internal.validation import _EMPTY_STR_MAP


class ConstitutionalEvaluationRecorder:
    """Constructs :class:`ConstitutionalEvaluationRecord` objects.

    A stateless, pure-of-side-effects construction service — see the module
    docstring. It records; it does not persist, verify, interpret, or decide.
    """

    def record(
        self,
        evaluation_input: ConstitutionalEvaluationInput,
        result: CRLRuleSetEvaluationResult,
        *,
        record_id: str | None = None,
        created_at: datetime | None = None,
        rule_set_reference: str | None = None,
        metadata: Mapping[str, str] | None = None,
    ) -> ConstitutionalEvaluationRecord:
        """Build a record binding ``evaluation_input`` and ``result``.

        The ``trace_id`` / ``request_identifier`` / ``evaluation_input_reference``
        of the record are derived from the artifacts. ``record_id`` and
        ``created_at`` are minted here when omitted (a ``uuid4`` string and the
        current UTC time, respectively) or taken from the caller when supplied.

        Raises:
            TypeError: if ``evaluation_input`` or ``result`` is the wrong type.
            ValueError: if the input and result do not share a ``trace_id``
                (trace/result integrity), or if a supplied field is invalid.
        """
        if not isinstance(evaluation_input, ConstitutionalEvaluationInput):
            raise TypeError(
                "evaluation_input must be a ConstitutionalEvaluationInput, "
                f"got {type(evaluation_input).__name__}"
            )
        if not isinstance(result, CRLRuleSetEvaluationResult):
            raise TypeError(
                "result must be a CRLRuleSetEvaluationResult, "
                f"got {type(result).__name__}"
            )

        # Trace/result integrity: the result must have been evaluated against this
        # input. Binding an input reference to an unrelated result is incoherent.
        if evaluation_input.trace_id != result.trace_id:
            raise ValueError(
                "evaluation_input and result do not correspond: their trace_ids "
                f"differ ({evaluation_input.trace_id!r} != {result.trace_id!r})"
            )

        return ConstitutionalEvaluationRecord(
            record_id=record_id if record_id is not None else str(uuid.uuid4()),
            trace_id=result.trace_id,
            request_identifier=evaluation_input.request_identifier,
            evaluation_input_reference=evaluation_input.trace_id,
            result=result,
            created_at=(
                created_at if created_at is not None else datetime.now(timezone.utc)
            ),
            rule_set_reference=rule_set_reference,
            metadata=metadata if metadata is not None else _EMPTY_STR_MAP,
        )
