"""Tests for the constitutional object model.

Everything here consumes the model through the **public** Runtime API
(``intentics.runtime``), exactly as an application would. The tests prove the
objects are constructible, structurally validated, serializable, immutable —
and that they contain no decision, verification, testimony, evidence, compiler,
or enforcement behaviour.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionalContext,
    ConstitutionalRequest,
)

MODEL_CLASSES = (
    ConstitutionalActor,
    ConstitutionalAction,
    ConstitutionalContext,
    ConstitutionalConstraint,
    ConstitutionalBoundary,
    ConstitutionalRequest,
)

# The complete set of public callables the model is permitted to expose. If a
# decision/verification/enforcement method were ever added, this guard fails.
ALLOWED_PUBLIC_METHODS = {"to_dict", "from_dict"}

# Method names that would signal constitutional *behaviour* (not description).
# None of these may exist on any model object.
FORBIDDEN_METHOD_NAMES = {
    "evaluate",
    "decide",
    "decision",
    "verify",
    "validate",
    "enforce",
    "score",
    "judge",
    "check",
    "apply",
    "applies_to",
    "is_allowed",
    "allow",
    "deny",
    "escalate",
    "testify",
    "prove",
}


def _make_request() -> ConstitutionalRequest:
    """Build a fully populated, valid request for use across tests."""
    return ConstitutionalRequest(
        identifier="req-1",
        actor=ConstitutionalActor(
            identifier="alice", roles=("operator",), attributes={"team": "ops"}
        ),
        action=ConstitutionalAction(
            identifier="deploy",
            description="Deploy the service",
            parameters={"env": "prod"},
        ),
        context=ConstitutionalContext(
            identifier="ctx-1", attributes={"region": "eu-west"}
        ),
        boundaries=(
            ConstitutionalBoundary(
                identifier="change-window",
                description="Allowed change window",
                constraints=(
                    ConstitutionalConstraint(
                        identifier="no-friday",
                        description="No production changes on Fridays",
                    ),
                ),
            ),
        ),
    )


# ---------------------------------------------------------------------------
# Valid construction
# ---------------------------------------------------------------------------


def test_minimal_construction_of_each_object() -> None:
    """Each object constructs from only its required fields."""
    assert ConstitutionalActor(identifier="a").identifier == "a"
    assert ConstitutionalAction(identifier="act").identifier == "act"
    assert ConstitutionalContext(identifier="ctx").identifier == "ctx"
    assert ConstitutionalConstraint(identifier="c").identifier == "c"
    assert ConstitutionalBoundary(identifier="b").identifier == "b"
    request = ConstitutionalRequest(
        identifier="r",
        actor=ConstitutionalActor(identifier="a"),
        action=ConstitutionalAction(identifier="act"),
        context=ConstitutionalContext(identifier="ctx"),
    )
    assert request.boundaries == ()


def test_full_request_construction() -> None:
    """A fully populated request preserves its nested structure."""
    request = _make_request()
    assert request.actor.roles == ("operator",)
    assert request.boundaries[0].constraints[0].identifier == "no-friday"


def test_sequences_are_normalized_to_tuples() -> None:
    """List inputs are normalized to immutable tuples."""
    actor = ConstitutionalActor(identifier="a", roles=["r1", "r2"])
    assert actor.roles == ("r1", "r2")
    assert isinstance(actor.roles, tuple)


# ---------------------------------------------------------------------------
# Invalid construction fails clearly
# ---------------------------------------------------------------------------


def _construct(cls: Any, **kwargs: Any) -> Any:
    """Construct ``cls`` with deliberately-typed-``Any`` kwargs.

    Routing intentionally-invalid inputs through an ``Any``-typed helper keeps
    the *runtime* validation under test without the static type checker (rightly)
    rejecting the bad values at the call site.
    """
    return cls(**kwargs)


@pytest.mark.parametrize("cls", MODEL_CLASSES[:5])
def test_empty_identifier_is_rejected(cls: type) -> None:
    """An empty identifier is a structural error for every identified object."""
    with pytest.raises(ValueError, match="non-empty"):
        cls(identifier="")


@pytest.mark.parametrize("cls", MODEL_CLASSES[:5])
def test_non_string_identifier_is_rejected(cls: type) -> None:
    """A non-string identifier is a type error for every identified object."""
    with pytest.raises(TypeError, match="must be a str"):
        cls(identifier=123)


def test_non_string_description_is_rejected() -> None:
    """Objects with a description reject a non-string description."""
    for cls in (ConstitutionalAction, ConstitutionalConstraint, ConstitutionalBoundary):
        with pytest.raises(TypeError, match="description must be a str"):
            _construct(cls, identifier="x", description=123)


def test_non_sequence_roles_is_rejected() -> None:
    with pytest.raises(TypeError, match="must be a sequence of str"):
        _construct(ConstitutionalActor, identifier="a", roles=123)


def test_wrong_role_item_type_is_rejected() -> None:
    with pytest.raises(TypeError, match="must be a str"):
        _construct(ConstitutionalActor, identifier="a", roles=[1, 2])


def test_non_mapping_attributes_is_rejected() -> None:
    with pytest.raises(TypeError, match="must be a mapping"):
        _construct(ConstitutionalActor, identifier="a", attributes=123)


def test_non_string_attribute_key_is_rejected() -> None:
    with pytest.raises(TypeError, match="keys must be str"):
        _construct(ConstitutionalActor, identifier="a", attributes={1: "v"})


def test_wrong_attribute_value_type_is_rejected() -> None:
    with pytest.raises(TypeError, match="values must be str"):
        _construct(ConstitutionalActor, identifier="a", attributes={"k": 1})


def test_boundary_rejects_non_sequence_constraints() -> None:
    with pytest.raises(
        TypeError, match="must be a sequence of ConstitutionalConstraint"
    ):
        _construct(ConstitutionalBoundary, identifier="b", constraints=123)


def test_boundary_rejects_non_constraint_items() -> None:
    with pytest.raises(TypeError, match="must be ConstitutionalConstraint"):
        _construct(ConstitutionalBoundary, identifier="b", constraints=["nope"])


def test_request_rejects_wrong_actor_type() -> None:
    with pytest.raises(TypeError, match="must be a ConstitutionalActor"):
        _construct(
            ConstitutionalRequest,
            identifier="r",
            actor="alice",
            action=ConstitutionalAction(identifier="act"),
            context=ConstitutionalContext(identifier="ctx"),
        )


def test_request_rejects_wrong_action_type() -> None:
    with pytest.raises(TypeError, match="must be a ConstitutionalAction"):
        _construct(
            ConstitutionalRequest,
            identifier="r",
            actor=ConstitutionalActor(identifier="a"),
            action="deploy",
            context=ConstitutionalContext(identifier="ctx"),
        )


def test_request_rejects_wrong_context_type() -> None:
    with pytest.raises(TypeError, match="must be a ConstitutionalContext"):
        _construct(
            ConstitutionalRequest,
            identifier="r",
            actor=ConstitutionalActor(identifier="a"),
            action=ConstitutionalAction(identifier="act"),
            context="ctx",
        )


def test_request_rejects_non_sequence_boundaries() -> None:
    with pytest.raises(TypeError, match="must be a sequence of ConstitutionalBoundary"):
        _construct(
            ConstitutionalRequest,
            identifier="r",
            actor=ConstitutionalActor(identifier="a"),
            action=ConstitutionalAction(identifier="act"),
            context=ConstitutionalContext(identifier="ctx"),
            boundaries=123,
        )


def _minimal_request(**overrides: Any) -> Any:
    kwargs: dict[str, Any] = {
        "identifier": "r",
        "actor": ConstitutionalActor(identifier="a"),
        "action": ConstitutionalAction(identifier="act"),
        "context": ConstitutionalContext(identifier="ctx"),
    }
    kwargs.update(overrides)
    return _construct(ConstitutionalRequest, **kwargs)


def test_request_carries_standalone_constraints_and_metadata() -> None:
    request = _minimal_request(
        constraints=[ConstitutionalConstraint(identifier="c1")],
        metadata={"origin": "test"},
    )
    assert request.constraints[0].identifier == "c1"
    assert request.metadata == {"origin": "test"}


def test_request_with_constraints_and_metadata_round_trips() -> None:
    request = _minimal_request(
        constraints=[ConstitutionalConstraint(identifier="c1", description="d")],
        metadata={"origin": "test"},
    )
    assert ConstitutionalRequest.from_dict(request.to_dict()) == request


def test_request_rejects_invalid_standalone_constraints() -> None:
    with pytest.raises(TypeError, match="must be ConstitutionalConstraint"):
        _minimal_request(constraints=["not-a-constraint"])


def test_request_rejects_invalid_metadata() -> None:
    with pytest.raises(TypeError, match="values must be str"):
        _minimal_request(metadata={"k": 1})


def test_request_from_dict_rejects_non_sequence_constraints() -> None:
    with pytest.raises(TypeError, match="'constraints' must be a sequence"):
        ConstitutionalRequest.from_dict(
            {
                "identifier": "r",
                "actor": ConstitutionalActor(identifier="a").to_dict(),
                "action": ConstitutionalAction(identifier="act").to_dict(),
                "context": ConstitutionalContext(identifier="ctx").to_dict(),
                "constraints": 5,
            }
        )


# ---------------------------------------------------------------------------
# Serialization round-trips
# ---------------------------------------------------------------------------


def test_request_dict_round_trip_is_identity() -> None:
    """``from_dict(to_dict(x)) == x`` for a fully populated request."""
    request = _make_request()
    assert ConstitutionalRequest.from_dict(request.to_dict()) == request


def test_each_object_round_trips() -> None:
    """Every object survives a dict round-trip unchanged."""
    request = _make_request()
    for obj, cls in (
        (request.actor, ConstitutionalActor),
        (request.action, ConstitutionalAction),
        (request.context, ConstitutionalContext),
        (request.boundaries[0], ConstitutionalBoundary),
        (request.boundaries[0].constraints[0], ConstitutionalConstraint),
    ):
        assert cls.from_dict(obj.to_dict()) == obj


def test_from_dict_reports_missing_required_field() -> None:
    with pytest.raises(ValueError, match="requires field 'identifier'"):
        ConstitutionalActor.from_dict({"roles": ["r"]})


def test_from_dict_rejects_non_mapping() -> None:
    with pytest.raises(TypeError, match="must be a mapping"):
        ConstitutionalActor.from_dict(["not", "a", "mapping"])  # type: ignore[arg-type]


def test_from_dict_rejects_non_sequence_constraints() -> None:
    with pytest.raises(TypeError, match="must be a sequence"):
        ConstitutionalBoundary.from_dict({"identifier": "b", "constraints": 5})


# ---------------------------------------------------------------------------
# Immutability
# ---------------------------------------------------------------------------


def test_instances_are_frozen() -> None:
    actor = ConstitutionalActor(identifier="a")
    with pytest.raises(FrozenInstanceError):
        actor.identifier = "b"  # type: ignore[misc]


def test_attribute_mappings_are_read_only() -> None:
    actor = ConstitutionalActor(identifier="a", attributes={"k": "v"})
    with pytest.raises(TypeError):
        actor.attributes["k"] = "changed"  # type: ignore[index]


# ---------------------------------------------------------------------------
# The model is descriptive, not decisive
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("cls", MODEL_CLASSES)
def test_no_forbidden_behavior_methods(cls: type) -> None:
    """No model object exposes decision/verification/enforcement behaviour."""
    public_callables = {
        name
        for name in dir(cls)
        if not name.startswith("_") and callable(getattr(cls, name))
    }
    assert public_callables <= ALLOWED_PUBLIC_METHODS
    assert public_callables.isdisjoint(FORBIDDEN_METHOD_NAMES)
