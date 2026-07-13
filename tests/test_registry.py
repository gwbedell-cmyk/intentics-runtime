"""Tests for the constitutional constraint registry.

Everything here consumes the registry through the **public** Runtime API
(``intentics.runtime``), exactly as a future Runtime module or application
would. The tests prove that constraints can be registered, retrieved, listed,
and checked for existence; that duplicate, missing, and invalid cases fail
clearly; and that the registry performs no evaluation, scoring, judgement, or
enforcement.
"""

from __future__ import annotations

from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionalConstraint,
    ConstitutionalConstraintRegistry,
    ConstraintNotFoundError,
    ConstraintRegistryError,
    DuplicateConstraintError,
)


def _constraint(identifier: str, description: str = "") -> ConstitutionalConstraint:
    return ConstitutionalConstraint(identifier=identifier, description=description)


def _construct(cls: Any, **kwargs: Any) -> Any:
    """Call ``cls`` with ``Any``-typed args (for intentionally-invalid inputs)."""
    return cls(**kwargs)


# ---------------------------------------------------------------------------
# Registration, retrieval, listing, existence
# ---------------------------------------------------------------------------


def test_new_registry_is_empty() -> None:
    registry = ConstitutionalConstraintRegistry()
    assert len(registry) == 0
    assert registry.identifiers() == ()
    assert registry.constraints() == ()


def test_register_and_retrieve_by_identifier() -> None:
    registry = ConstitutionalConstraintRegistry()
    constraint = _constraint("c1", "first")
    registry.register(constraint)
    assert registry.get("c1") is constraint
    assert len(registry) == 1


def test_list_registered_constraints_in_order() -> None:
    registry = ConstitutionalConstraintRegistry()
    first, second = _constraint("c1"), _constraint("c2")
    registry.register(first)
    registry.register(second)
    assert registry.constraints() == (first, second)
    assert registry.identifiers() == ("c1", "c2")


def test_existence_checks() -> None:
    registry = ConstitutionalConstraintRegistry()
    registry.register(_constraint("c1"))
    assert registry.contains("c1") is True
    assert registry.contains("absent") is False
    assert "c1" in registry
    assert "absent" not in registry


def test_iteration_yields_constraints() -> None:
    registry = ConstitutionalConstraintRegistry()
    first, second = _constraint("c1"), _constraint("c2")
    registry.register(first)
    registry.register(second)
    assert list(registry) == [first, second]


def test_construct_from_initial_iterable() -> None:
    first, second = _constraint("c1"), _constraint("c2")
    registry = ConstitutionalConstraintRegistry([first, second])
    assert registry.identifiers() == ("c1", "c2")


def test_listing_returns_immutable_snapshots() -> None:
    registry = ConstitutionalConstraintRegistry()
    registry.register(_constraint("c1"))
    assert isinstance(registry.constraints(), tuple)
    assert isinstance(registry.identifiers(), tuple)


# ---------------------------------------------------------------------------
# Failure behaviour
# ---------------------------------------------------------------------------


def test_duplicate_registration_fails_clearly() -> None:
    registry = ConstitutionalConstraintRegistry()
    registry.register(_constraint("c1", "first"))
    with pytest.raises(DuplicateConstraintError) as excinfo:
        registry.register(_constraint("c1", "second"))
    assert excinfo.value.identifier == "c1"
    assert "c1" in str(excinfo.value)


def test_duplicate_in_initial_iterable_fails_clearly() -> None:
    with pytest.raises(DuplicateConstraintError):
        ConstitutionalConstraintRegistry([_constraint("c1"), _constraint("c1")])


def test_missing_lookup_fails_clearly() -> None:
    registry = ConstitutionalConstraintRegistry()
    with pytest.raises(ConstraintNotFoundError) as excinfo:
        registry.get("absent")
    assert excinfo.value.identifier == "absent"
    assert "absent" in str(excinfo.value)


def test_registry_errors_share_a_common_base() -> None:
    """Consumers can catch every registry error via the base class."""
    assert issubclass(DuplicateConstraintError, ConstraintRegistryError)
    assert issubclass(ConstraintNotFoundError, ConstraintRegistryError)


def test_registering_non_constraint_fails_clearly() -> None:
    registry = ConstitutionalConstraintRegistry()
    with pytest.raises(TypeError, match="must be a ConstitutionalConstraint"):
        _construct_register(registry, "not-a-constraint")


def test_lookup_with_non_string_identifier_fails_clearly() -> None:
    registry = ConstitutionalConstraintRegistry()
    with pytest.raises(TypeError, match="identifier must be a str"):
        _call(registry.get, 123)
    with pytest.raises(TypeError, match="identifier must be a str"):
        _call(registry.contains, 123)


def _construct_register(registry: ConstitutionalConstraintRegistry, value: Any) -> None:
    registry.register(value)


def _call(func: Any, *args: Any) -> Any:
    return func(*args)


# ---------------------------------------------------------------------------
# The registry stores but does not evaluate
# ---------------------------------------------------------------------------

ALLOWED_PUBLIC_METHODS = {"register", "get", "contains", "identifiers", "constraints"}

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


def test_registry_exposes_no_evaluation_behavior() -> None:
    """The registry's public methods are storage/retrieval only."""
    public_methods = {
        name
        for name in dir(ConstitutionalConstraintRegistry)
        if not name.startswith("_")
        and callable(getattr(ConstitutionalConstraintRegistry, name))
    }
    assert public_methods == ALLOWED_PUBLIC_METHODS
    assert public_methods.isdisjoint(FORBIDDEN_METHOD_NAMES)
