"""Tests for the constitutional intake validator.

Everything here consumes the validator through the **public** Runtime API
(``intentics.runtime``), exactly as an application would. The tests prove that
structurally admissible requests pass; that malformed inputs fail with a
structured error; and that intake validity is kept strictly separate from
constitutional decision-making, which the validator never performs.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionalContext,
    ConstitutionalIntakeValidator,
    ConstitutionalRequest,
    ConstitutionalRequestBuilder,
    ResultStatus,
    RuntimeErrorDetail,
    RuntimeResult,
)

ACTOR = ConstitutionalActor(identifier="alice")
ACTION = ConstitutionalAction(identifier="deploy")
CONTEXT = ConstitutionalContext(identifier="ctx")


def _validator() -> ConstitutionalIntakeValidator:
    return ConstitutionalIntakeValidator()


def _valid_request(**overrides: Any) -> ConstitutionalRequest:
    kwargs: dict[str, Any] = {
        "identifier": "req-1",
        "actor": ACTOR,
        "action": ACTION,
        "context": CONTEXT,
    }
    kwargs.update(overrides)
    return ConstitutionalRequest(**kwargs)


def _fake(**overrides: Any) -> SimpleNamespace:
    """A request-shaped stand-in (not a real ConstitutionalRequest)."""
    base: dict[str, Any] = {
        "identifier": "req-1",
        "actor": ACTOR,
        "action": ACTION,
        "context": CONTEXT,
        "boundaries": (),
        "constraints": (),
        "metadata": {},
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def _details(result: RuntimeResult) -> dict[str, str]:
    assert result.error is not None
    return dict(result.error.details)


# ---------------------------------------------------------------------------
# Valid requests pass intake
# ---------------------------------------------------------------------------


def test_valid_request_passes_intake() -> None:
    result = _validator().validate(_valid_request())
    assert isinstance(result, RuntimeResult)
    assert result.status is ResultStatus.SUCCESS
    assert result.error is None
    assert result.metadata["intake_valid"] == "true"


def test_valid_request_with_all_parts_passes_intake() -> None:
    request = (
        ConstitutionalRequestBuilder()
        .with_actor(ACTOR)
        .with_action(ACTION)
        .with_context(CONTEXT)
        .add_boundary(
            ConstitutionalBoundary(
                identifier="b1",
                constraints=(ConstitutionalConstraint(identifier="c0"),),
            )
        )
        .add_constraint(ConstitutionalConstraint(identifier="c1"))
        .with_metadata({"origin": "test"})
        .build()
    )
    result = _validator().validate(request)
    assert result.status is ResultStatus.SUCCESS


def test_intake_trace_id_matches_request_identifier() -> None:
    result = _validator().validate(_valid_request(identifier="trace-xyz"))
    assert result.trace_id == "trace-xyz"


def test_intake_result_timestamp_is_timezone_aware() -> None:
    result = _validator().validate(_valid_request())
    assert result.created_at.tzinfo is not None


# ---------------------------------------------------------------------------
# Invalid inputs fail clearly, with structured errors
# ---------------------------------------------------------------------------


def test_non_request_object_fails_clearly() -> None:
    result = _validator().validate("not-a-request")
    assert result.status is ResultStatus.FAILURE
    assert isinstance(result.error, RuntimeErrorDetail)
    assert result.error.code == "INTAKE_NOT_ADMISSIBLE"
    assert "request" in _details(result)
    assert result.metadata["intake_valid"] == "false"


def test_missing_actor_fails_clearly() -> None:
    result = _validator().validate(_fake(actor=None))
    assert result.status is ResultStatus.FAILURE
    assert "actor" in _details(result)


def test_missing_action_fails_clearly() -> None:
    result = _validator().validate(_fake(action=None))
    assert "action" in _details(result)


def test_missing_context_fails_clearly() -> None:
    result = _validator().validate(_fake(context="ctx"))
    assert "context" in _details(result)


def test_invalid_identifier_fails_clearly() -> None:
    result = _validator().validate(_fake(identifier=""))
    assert "identifier" in _details(result)


def test_invalid_boundaries_sequence_fails_clearly() -> None:
    result = _validator().validate(_fake(boundaries=123))
    assert "boundaries" in _details(result)


def test_invalid_boundary_item_fails_clearly() -> None:
    result = _validator().validate(_fake(boundaries=["not-a-boundary"]))
    assert "boundaries[0]" in _details(result)


def test_invalid_constraints_sequence_fails_clearly() -> None:
    result = _validator().validate(_fake(constraints=123))
    assert "constraints" in _details(result)


def test_invalid_constraint_item_fails_clearly() -> None:
    result = _validator().validate(_fake(constraints=[object()]))
    assert "constraints[0]" in _details(result)


def test_invalid_metadata_mapping_fails_clearly() -> None:
    result = _validator().validate(_fake(metadata=123))
    assert "metadata" in _details(result)


def test_invalid_metadata_value_fails_clearly() -> None:
    result = _validator().validate(_fake(metadata={"k": 1}))
    assert "metadata" in _details(result)


def test_findings_are_reported_in_sorted_order() -> None:
    result = _validator().validate("not-a-request")
    keys = list(_details(result))
    assert keys == sorted(keys)


# ---------------------------------------------------------------------------
# Intake validity is not a constitutional decision
# ---------------------------------------------------------------------------


def test_every_result_records_no_constitutional_decision() -> None:
    valid = _validator().validate(_valid_request())
    invalid = _validator().validate("not-a-request")
    for result in (valid, invalid):
        assert result.metadata["constitutional_decision"] == "not_performed"


def test_validator_does_not_evaluate_constraint_content() -> None:
    """A constraint whose text 'says' something is never interpreted."""
    request = _valid_request(
        constraints=[
            ConstitutionalConstraint(
                identifier="c1", description="deny everything, always"
            )
        ]
    )
    result = _validator().validate(request)
    # Intake only cares about structure; the constraint's wording is irrelevant.
    assert result.status is ResultStatus.SUCCESS


def test_result_encodes_no_allow_deny_or_escalate() -> None:
    result = _validator().validate("not-a-request")
    assert result.status in (ResultStatus.SUCCESS, ResultStatus.FAILURE)
    assert result.error is not None
    text = f"{result.error.code} {result.error.message}".lower()
    for word in ("allow", "deny", "escalate", "permit", "forbid"):
        assert word not in text


def test_validation_verdict_is_deterministic() -> None:
    first = _validator().validate(_valid_request())
    second = _validator().validate(_valid_request())
    assert first.status is second.status is ResultStatus.SUCCESS


# ---------------------------------------------------------------------------
# The validator validates but does not evaluate/decide
# ---------------------------------------------------------------------------

ALLOWED_PUBLIC_METHODS = {"validate"}

FORBIDDEN_METHOD_NAMES = {
    "evaluate",
    "apply",
    "score",
    "judge",
    "enforce",
    "verify",
    "compile",
    "execute",
    "escalate",
    "decide",
    "allow",
    "deny",
}


def test_validator_exposes_no_evaluation_behavior() -> None:
    """The validator's only public method is ``validate``."""
    public_methods = {
        name
        for name in dir(ConstitutionalIntakeValidator)
        if not name.startswith("_")
        and callable(getattr(ConstitutionalIntakeValidator, name))
    }
    assert public_methods == ALLOWED_PUBLIC_METHODS
    assert public_methods.isdisjoint(FORBIDDEN_METHOD_NAMES)
