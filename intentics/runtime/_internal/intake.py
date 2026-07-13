"""Private definition of the constitutional intake validator.

This module provides **structural intake validation only**. The validator
answers one narrow question: is a request *structurally admissible* — well-formed
enough to enter future processing? It returns that answer as a
:class:`RuntimeResult`.

Structural admissibility is **not** a constitutional decision. The validator
never evaluates constraints, applies policy, verifies evidence, processes
testimony, scores, judges, enforces, compiles, executes, escalates, or decides.
It produces no allow/deny/escalate outcome. Every result it returns records
``constitutional_decision = not_performed``.

A ``RuntimeResult`` with ``status == FAILURE`` here means *the request is not
structurally admissible*, not that it has been constitutionally denied — no such
denial exists.

This is a private module. Consumers must import the validator through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone

from intentics.runtime._internal.model import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionalContext,
    ConstitutionalRequest,
)
from intentics.runtime._internal.result import (
    ResultStatus,
    RuntimeErrorDetail,
    RuntimeResult,
)

# Metadata keys/values present on every intake result. They make the nature of
# the result explicit and machine-readable, and — crucially — record that no
# constitutional decision was made.
_INTAKE_VALID_KEY = "intake_valid"
_CONSTITUTIONAL_DECISION_KEY = "constitutional_decision"
_CONSTITUTIONAL_DECISION_VALUE = "not_performed"

# The single error code used to report a structurally inadmissible request. It is
# deliberately not an allow/deny/escalate outcome.
_INTAKE_ERROR_CODE = "INTAKE_NOT_ADMISSIBLE"


def _check_component(
    request: object, name: str, expected_type: type[object], findings: dict[str, str]
) -> None:
    """Record a finding if ``request.name`` is missing or the wrong type."""
    value = getattr(request, name, None)
    if not isinstance(value, expected_type):
        findings[name] = f"{name} is missing or not a {expected_type.__name__}"


def _check_identifier(request: object, findings: dict[str, str]) -> None:
    """Record a finding if the trace/request identifier is not a non-empty str."""
    value = getattr(request, "identifier", None)
    if not isinstance(value, str) or not value:
        findings["identifier"] = "identifier must be a non-empty str"


def _check_sequence(
    request: object, name: str, item_type: type[object], findings: dict[str, str]
) -> None:
    """Record findings if ``request.name`` is not a sequence of ``item_type``."""
    value = getattr(request, name, ())
    if isinstance(value, str) or not isinstance(value, Sequence):
        findings[name] = f"{name} must be a sequence of {item_type.__name__}"
        return
    for index, item in enumerate(value):
        if not isinstance(item, item_type):
            findings[f"{name}[{index}]"] = (
                f"{name}[{index}] must be a {item_type.__name__}"
            )


def _check_metadata(request: object, findings: dict[str, str]) -> None:
    """Record a finding if ``request.metadata`` is not a str-to-str mapping."""
    value = getattr(request, "metadata", {})
    if not isinstance(value, Mapping):
        findings["metadata"] = f"metadata must be a mapping, got {type(value).__name__}"
        return
    for key, val in value.items():
        if not isinstance(key, str) or not isinstance(val, str):
            findings["metadata"] = "metadata must be a mapping of str to str"
            return


class ConstitutionalIntakeValidator:
    """Validates the *structural admissibility* of a constitutional request.

    Call :meth:`validate` with a candidate request; it returns a
    :class:`RuntimeResult` whose status reports whether the request is
    structurally admissible (``SUCCESS``) or not (``FAILURE``, with a structured
    error listing what is malformed).

    This is an intake gate, not a constitutional judgement. It performs no
    constraint evaluation and produces no allow/deny/escalate outcome. Every
    result records ``constitutional_decision = not_performed``.
    """

    def validate(self, request: object) -> RuntimeResult:
        """Return a :class:`RuntimeResult` describing the request's admissibility.

        The input may be any object. Structural findings are collected without
        raising, so a non-request input is reported as inadmissible rather than
        causing an error.
        """
        findings: dict[str, str] = {}

        if not isinstance(request, ConstitutionalRequest):
            findings["request"] = (
                f"request must be a ConstitutionalRequest, "
                f"got {type(request).__name__}"
            )

        # Explicit structural admissibility checks. For a genuine, well-formed
        # ConstitutionalRequest these all pass; they are stated here so that
        # "structurally admissible" is defined by the intake gate rather than
        # assumed, and so non-request inputs are reported field by field.
        _check_component(request, "actor", ConstitutionalActor, findings)
        _check_component(request, "action", ConstitutionalAction, findings)
        _check_component(request, "context", ConstitutionalContext, findings)
        _check_identifier(request, findings)
        _check_sequence(request, "boundaries", ConstitutionalBoundary, findings)
        _check_sequence(request, "constraints", ConstitutionalConstraint, findings)
        _check_metadata(request, findings)

        return self._build_result(request, findings)

    @staticmethod
    def _build_result(request: object, findings: dict[str, str]) -> RuntimeResult:
        identifier = getattr(request, "identifier", None)
        trace_id = (
            identifier
            if isinstance(identifier, str) and identifier
            else str(uuid.uuid4())
        )
        created_at = datetime.now(timezone.utc)
        intake_valid = not findings
        metadata = {
            _INTAKE_VALID_KEY: "true" if intake_valid else "false",
            _CONSTITUTIONAL_DECISION_KEY: _CONSTITUTIONAL_DECISION_VALUE,
        }
        if intake_valid:
            return RuntimeResult(
                status=ResultStatus.SUCCESS,
                trace_id=trace_id,
                created_at=created_at,
                metadata=metadata,
            )
        error = RuntimeErrorDetail(
            code=_INTAKE_ERROR_CODE,
            message="request is not structurally admissible for intake",
            details=_sorted(findings),
        )
        return RuntimeResult(
            status=ResultStatus.FAILURE,
            trace_id=trace_id,
            created_at=created_at,
            error=error,
            metadata=metadata,
        )


def _sorted(findings: Mapping[str, str]) -> dict[str, str]:
    """Return findings in a stable, deterministic key order."""
    return {key: findings[key] for key in sorted(findings)}
