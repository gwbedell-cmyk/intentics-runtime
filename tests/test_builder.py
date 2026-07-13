"""Tests for the constitutional request builder.

Everything here consumes the builder through the **public** Runtime API
(``intentics.runtime``), exactly as an application would. The tests prove that a
valid request can be built; that actor/action/context are required; that
boundaries, constraints, metadata, and identifiers are handled cleanly; that
invalid parts fail clearly; and that the builder performs no evaluation,
scoring, judgement, or enforcement.
"""

from __future__ import annotations

from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionalContext,
    ConstitutionalRequest,
    ConstitutionalRequestBuilder,
)

ACTOR = ConstitutionalActor(identifier="alice")
ACTION = ConstitutionalAction(identifier="deploy")
CONTEXT = ConstitutionalContext(identifier="ctx")


def _base_builder() -> ConstitutionalRequestBuilder:
    """A builder with the three required parts already set."""
    return (
        ConstitutionalRequestBuilder()
        .with_actor(ACTOR)
        .with_action(ACTION)
        .with_context(CONTEXT)
    )


def _call(func: Any, *args: Any) -> Any:
    """Call ``func`` with ``Any``-typed args (for intentionally-invalid inputs)."""
    return func(*args)


# ---------------------------------------------------------------------------
# Valid construction
# ---------------------------------------------------------------------------


def test_builds_minimal_valid_request() -> None:
    request = _base_builder().build()
    assert isinstance(request, ConstitutionalRequest)
    assert request.actor == ACTOR
    assert request.action == ACTION
    assert request.context == CONTEXT


def test_builder_methods_are_chainable() -> None:
    builder = ConstitutionalRequestBuilder()
    assert builder.with_actor(ACTOR) is builder
    assert builder.with_action(ACTION) is builder
    assert builder.with_context(CONTEXT) is builder


def test_attach_valid_boundaries() -> None:
    boundary = ConstitutionalBoundary(identifier="b1")
    request = _base_builder().add_boundary(boundary).build()
    assert request.boundaries == (boundary,)


def test_attach_valid_constraints() -> None:
    constraint = ConstitutionalConstraint(identifier="c1")
    request = _base_builder().add_constraint(constraint).build()
    assert request.constraints == (constraint,)


def test_attach_optional_metadata() -> None:
    request = _base_builder().with_metadata({"origin": "app"}).build()
    assert request.metadata == {"origin": "app"}


def test_attach_optional_identifier() -> None:
    request = _base_builder().with_identifier("req-42").build()
    assert request.identifier == "req-42"


def test_identifier_is_generated_when_absent() -> None:
    request = _base_builder().build()
    assert isinstance(request.identifier, str)
    assert request.identifier


def test_generated_identifiers_are_unique() -> None:
    first = _base_builder().build()
    second = _base_builder().build()
    assert first.identifier != second.identifier


def test_multiple_additions_accumulate_in_order() -> None:
    b1, b2 = ConstitutionalBoundary(identifier="b1"), ConstitutionalBoundary(
        identifier="b2"
    )
    request = _base_builder().add_boundary(b1).add_boundary(b2).build()
    assert request.boundaries == (b1, b2)


# ---------------------------------------------------------------------------
# Required fields
# ---------------------------------------------------------------------------


def test_actor_is_required() -> None:
    builder = ConstitutionalRequestBuilder().with_action(ACTION).with_context(CONTEXT)
    with pytest.raises(ValueError, match="actor is required"):
        builder.build()


def test_action_is_required() -> None:
    builder = ConstitutionalRequestBuilder().with_actor(ACTOR).with_context(CONTEXT)
    with pytest.raises(ValueError, match="action is required"):
        builder.build()


def test_context_is_required() -> None:
    builder = ConstitutionalRequestBuilder().with_actor(ACTOR).with_action(ACTION)
    with pytest.raises(ValueError, match="context is required"):
        builder.build()


# ---------------------------------------------------------------------------
# Invalid parts fail clearly
# ---------------------------------------------------------------------------


def test_invalid_actor_fails_clearly() -> None:
    with pytest.raises(TypeError, match="actor must be a ConstitutionalActor"):
        _call(ConstitutionalRequestBuilder().with_actor, "alice")


def test_invalid_action_fails_clearly() -> None:
    with pytest.raises(TypeError, match="action must be a ConstitutionalAction"):
        _call(ConstitutionalRequestBuilder().with_action, "deploy")


def test_invalid_context_fails_clearly() -> None:
    with pytest.raises(TypeError, match="context must be a ConstitutionalContext"):
        _call(ConstitutionalRequestBuilder().with_context, "ctx")


def test_invalid_boundary_fails_clearly() -> None:
    with pytest.raises(TypeError, match="boundary must be a ConstitutionalBoundary"):
        _call(ConstitutionalRequestBuilder().add_boundary, "b1")


def test_invalid_constraint_fails_clearly() -> None:
    with pytest.raises(
        TypeError, match="constraint must be a ConstitutionalConstraint"
    ):
        _call(ConstitutionalRequestBuilder().add_constraint, "c1")


def test_invalid_metadata_fails_clearly() -> None:
    with pytest.raises(TypeError, match="values must be str"):
        _call(ConstitutionalRequestBuilder().with_metadata, {"k": 1})


def test_empty_identifier_fails_clearly() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        ConstitutionalRequestBuilder().with_identifier("")


# ---------------------------------------------------------------------------
# The builder constructs but does not evaluate
# ---------------------------------------------------------------------------

ALLOWED_PUBLIC_METHODS = {
    "with_actor",
    "with_action",
    "with_context",
    "with_identifier",
    "add_boundary",
    "add_constraint",
    "with_metadata",
    "build",
}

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
    "check",
}


def test_builder_exposes_no_evaluation_behavior() -> None:
    """The builder's public methods are construction only."""
    public_methods = {
        name
        for name in dir(ConstitutionalRequestBuilder)
        if not name.startswith("_")
        and callable(getattr(ConstitutionalRequestBuilder, name))
    }
    assert public_methods == ALLOWED_PUBLIC_METHODS
    assert public_methods.isdisjoint(FORBIDDEN_METHOD_NAMES)
