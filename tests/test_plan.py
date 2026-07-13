"""Tests for the constitutional evaluation plan.

Everything here consumes the plan objects through the **public** Runtime API
(``intentics.runtime``), exactly as a future Runtime module would. The tests
prove that plans and steps are constructible, ordered, structurally validated,
and serializable — and that they are purely descriptive: they hold no outcome,
evaluate nothing, and decide nothing.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError, fields
from datetime import datetime, timezone
from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionalEvaluationPlan,
    ConstitutionalEvaluationStep,
)

TS = datetime(2026, 7, 5, 12, 0, 0, tzinfo=timezone.utc)


def _construct(cls: Any, **kwargs: Any) -> Any:
    """Call ``cls`` with ``Any``-typed args (for intentionally-invalid inputs)."""
    return cls(**kwargs)


def _step(
    identifier: str = "s1", constraint: str = "c1", group: str | None = None
) -> ConstitutionalEvaluationStep:
    return ConstitutionalEvaluationStep(
        identifier=identifier, constraint_identifier=constraint, group=group
    )


def _plan(**overrides: Any) -> Any:
    kwargs: dict[str, Any] = {
        "identifier": "plan-1",
        "trace_id": "trace-1",
        "request_identifier": "req-1",
        "created_at": TS,
    }
    kwargs.update(overrides)
    return _construct(ConstitutionalEvaluationPlan, **kwargs)


# ---------------------------------------------------------------------------
# Valid construction and ordering
# ---------------------------------------------------------------------------


def test_valid_step_construction() -> None:
    step = _step("s1", "c1")
    assert step.identifier == "s1"
    assert step.constraint_identifier == "c1"


def test_valid_plan_construction() -> None:
    plan = _plan(
        steps=[_step("s1", "c1"), _step("s2", "c2")],
        metadata={"category": "change-management"},
    )
    assert plan.identifier == "plan-1"
    assert plan.request_identifier == "req-1"
    assert plan.metadata == {"category": "change-management"}
    assert len(plan.steps) == 2


def test_steps_preserve_ordering() -> None:
    plan = _plan(steps=[_step("s3", "c3"), _step("s1", "c1"), _step("s2", "c2")])
    assert [step.identifier for step in plan.steps] == ["s3", "s1", "s2"]


def test_empty_plan_has_no_steps() -> None:
    plan = _plan()
    assert plan.steps == ()


# ---------------------------------------------------------------------------
# Optional per-step group / category
# ---------------------------------------------------------------------------


def test_step_group_defaults_to_none() -> None:
    assert _step("s1", "c1").group is None


def test_step_accepts_optional_group() -> None:
    step = _step("s1", "c1", group="pre-checks")
    assert step.group == "pre-checks"


def test_plan_preserves_per_step_groups() -> None:
    plan = _plan(
        steps=[
            _step("s1", "c1", group="pre-checks"),
            _step("s2", "c2", group="authority"),
            _step("s3", "c3"),
        ]
    )
    assert [step.group for step in plan.steps] == ["pre-checks", "authority", None]


def test_step_to_dict_omits_group_when_absent() -> None:
    """A grouped step round-trips its group; an ungrouped step serializes as before."""
    assert "group" not in _step("s1", "c1").to_dict()


def test_step_to_dict_includes_group_when_present() -> None:
    assert _step("s1", "c1", group="authority").to_dict()["group"] == "authority"


def test_step_with_group_round_trips() -> None:
    step = _step("s1", "c1", group="authority")
    assert ConstitutionalEvaluationStep.from_dict(step.to_dict()) == step


def test_empty_group_fails_clearly() -> None:
    with pytest.raises(ValueError, match="group must be a non-empty str"):
        _construct(
            ConstitutionalEvaluationStep,
            identifier="s1",
            constraint_identifier="c1",
            group="",
        )


def test_non_str_group_fails_clearly() -> None:
    with pytest.raises(TypeError, match="group must be a str"):
        _construct(
            ConstitutionalEvaluationStep,
            identifier="s1",
            constraint_identifier="c1",
            group=1,
        )


# ---------------------------------------------------------------------------
# Structural validation fails clearly
# ---------------------------------------------------------------------------


def test_missing_plan_identifier_fails_clearly() -> None:
    with pytest.raises(ValueError, match="identifier must be a non-empty str"):
        _plan(identifier="")


def test_missing_trace_identifier_fails_clearly() -> None:
    with pytest.raises(ValueError, match="trace_id must be a non-empty str"):
        _plan(trace_id="")


def test_missing_request_reference_fails_clearly() -> None:
    with pytest.raises(ValueError, match="request_identifier must be a non-empty str"):
        _plan(request_identifier="")


def test_missing_constraint_identifier_fails_clearly() -> None:
    with pytest.raises(
        ValueError, match="constraint_identifier must be a non-empty str"
    ):
        _construct(
            ConstitutionalEvaluationStep, identifier="s1", constraint_identifier=""
        )


def test_duplicate_step_identifiers_fail_clearly() -> None:
    with pytest.raises(ValueError, match="duplicate step identifier: 's1'"):
        _plan(steps=[_step("s1", "c1"), _step("s1", "c2")])


def test_invalid_metadata_fails_clearly() -> None:
    with pytest.raises(TypeError, match="values must be str"):
        _plan(metadata={"k": 1})


def test_invalid_steps_item_fails_clearly() -> None:
    with pytest.raises(TypeError, match="must be ConstitutionalEvaluationStep"):
        _plan(steps=["not-a-step"])


def test_non_sequence_steps_fails_clearly() -> None:
    with pytest.raises(
        TypeError, match="must be a sequence of ConstitutionalEvaluationStep"
    ):
        _plan(steps=123)


def test_naive_timestamp_fails_clearly() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        _plan(created_at=datetime(2026, 7, 5))


def test_non_datetime_timestamp_fails_clearly() -> None:
    with pytest.raises(TypeError, match="created_at must be a datetime"):
        _plan(created_at="today")


# ---------------------------------------------------------------------------
# Serialization round-trips
# ---------------------------------------------------------------------------


def test_step_round_trips() -> None:
    step = _step("s1", "c1")
    assert ConstitutionalEvaluationStep.from_dict(step.to_dict()) == step


def test_plan_round_trips() -> None:
    plan = _plan(
        steps=[_step("s1", "c1"), _step("s2", "c2")],
        metadata={"category": "cm"},
    )
    assert ConstitutionalEvaluationPlan.from_dict(plan.to_dict()) == plan


def test_plan_from_dict_reports_missing_required_field() -> None:
    with pytest.raises(ValueError, match="requires field 'request_identifier'"):
        ConstitutionalEvaluationPlan.from_dict(
            {"identifier": "p", "trace_id": "t", "created_at": TS.isoformat()}
        )


def test_plan_from_dict_rejects_non_sequence_steps() -> None:
    with pytest.raises(TypeError, match="'steps' must be a sequence"):
        ConstitutionalEvaluationPlan.from_dict(
            {
                "identifier": "p",
                "trace_id": "t",
                "request_identifier": "r",
                "created_at": TS.isoformat(),
                "steps": 5,
            }
        )


# ---------------------------------------------------------------------------
# Immutability
# ---------------------------------------------------------------------------


def test_step_is_frozen() -> None:
    step = _step()
    with pytest.raises(FrozenInstanceError):
        step.identifier = "other"  # type: ignore[misc]


def test_plan_is_frozen() -> None:
    plan = ConstitutionalEvaluationPlan(
        identifier="plan-1", trace_id="t", request_identifier="r", created_at=TS
    )
    with pytest.raises(FrozenInstanceError):
        plan.identifier = "other"  # type: ignore[misc]


def test_plan_metadata_is_read_only() -> None:
    plan = ConstitutionalEvaluationPlan(
        identifier="plan-1",
        trace_id="t",
        request_identifier="r",
        created_at=TS,
        metadata={"a": "b"},
    )
    with pytest.raises(TypeError):
        plan.metadata["a"] = "c"  # type: ignore[index]


# ---------------------------------------------------------------------------
# The plan is descriptive: it holds no outcome and evaluates nothing
# ---------------------------------------------------------------------------


def test_step_has_only_descriptive_fields() -> None:
    """A step names a constraint and its group; it holds no result/outcome/verdict."""
    field_names = {f.name for f in fields(ConstitutionalEvaluationStep)}
    assert field_names == {"identifier", "constraint_identifier", "group"}


def test_plan_has_only_descriptive_fields() -> None:
    """A plan records intent; it holds no result/outcome/decision/score."""
    field_names = {f.name for f in fields(ConstitutionalEvaluationPlan)}
    assert field_names == {
        "identifier",
        "trace_id",
        "request_identifier",
        "created_at",
        "steps",
        "metadata",
    }


ALLOWED_PUBLIC_METHODS = {"to_dict", "from_dict"}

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
    "run",
}


@pytest.mark.parametrize(
    "cls", [ConstitutionalEvaluationPlan, ConstitutionalEvaluationStep]
)
def test_plan_objects_expose_no_evaluation_behavior(cls: type) -> None:
    """Neither plan object exposes evaluation/decision behaviour."""
    public_callables = {
        name
        for name in dir(cls)
        if not name.startswith("_") and callable(getattr(cls, name))
    }
    assert public_callables <= ALLOWED_PUBLIC_METHODS
    assert public_callables.isdisjoint(FORBIDDEN_METHOD_NAMES)
