"""Tests for the RFC-0003 constitution object model (Sprint 64).

Everything here consumes the types through the **public** Runtime API
(``intentics.runtime``), exactly as an application would. The tests pin the Sprint 64
doctrine: a Constitution is an immutable, versioned RFC-0003 framework that declares
constraints, boundaries, and requirements over a shared identifier vocabulary, plus
optional metadata. Each constraint/boundary carries an OPAQUE rule (concrete syntax
deferred, OQ-1) and every component MAY carry an optional non-negative weight (default
1.0, verifier-scoring only, OQ-9). It is representation only: it evaluates nothing,
renders no verdict/determination/score, and enforces no identifier uniqueness (INV-6 is
a later validation layer's job).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable

import pytest

from intentics.runtime import (
    Constitution,
    ConstitutionBoundary,
    ConstitutionConstraint,
    ConstitutionRequirement,
    ConstitutionWeight,
)

# ---------------------------------------------------------------------------
# ConstitutionConstraint
# ---------------------------------------------------------------------------


def test_constraint_construction_and_defaults() -> None:
    c = ConstitutionConstraint(identifier="c:quorum", rule="votes >= 3")
    assert c.identifier == "c:quorum"
    assert c.rule == "votes >= 3"
    assert c.description == ""
    assert c.weight == ConstitutionWeight(1, 1)
    assert isinstance(c.weight, ConstitutionWeight)


def test_constraint_to_dict_shape() -> None:
    c = ConstitutionConstraint(
        identifier="c:quorum",
        rule="votes >= 3",
        description="quorum",
        weight=ConstitutionWeight(2),
    )
    assert c.to_dict() == {
        "identifier": "c:quorum",
        "description": "quorum",
        "rule": "votes >= 3",
        "weight": {"num": 2, "den": 1},
    }


def test_constraint_empty_identifier_rejected() -> None:
    with pytest.raises(ValueError):
        ConstitutionConstraint(identifier="", rule="r")


def test_constraint_non_str_identifier_rejected() -> None:
    with pytest.raises(TypeError):
        ConstitutionConstraint(identifier=123, rule="r")  # type: ignore[arg-type]


def test_constraint_empty_rule_rejected() -> None:
    with pytest.raises(ValueError):
        ConstitutionConstraint(identifier="c", rule="")


def test_constraint_non_str_rule_rejected() -> None:
    with pytest.raises(TypeError):
        ConstitutionConstraint(identifier="c", rule=object())  # type: ignore[arg-type]


def test_constraint_non_str_description_rejected() -> None:
    with pytest.raises(TypeError):
        ConstitutionConstraint(
            identifier="c", rule="r", description=1  # type: ignore[arg-type]
        )


def test_constraint_is_frozen() -> None:
    c = ConstitutionConstraint(identifier="c", rule="r")
    with pytest.raises((AttributeError, TypeError)):
        c.rule = "other"  # type: ignore[misc]


def test_constraint_equality() -> None:
    a = ConstitutionConstraint(
        identifier="c", rule="r", description="d", weight=ConstitutionWeight(2)
    )
    b = ConstitutionConstraint(
        identifier="c", rule="r", description="d", weight=ConstitutionWeight(2)
    )
    assert a == b
    assert a != ConstitutionConstraint(
        identifier="c", rule="r", weight=ConstitutionWeight(3)
    )


# ---------------------------------------------------------------------------
# ConstitutionBoundary
# ---------------------------------------------------------------------------


def test_boundary_construction_and_defaults() -> None:
    b = ConstitutionBoundary(identifier="b:budget", rule="spend <= cap")
    assert b.identifier == "b:budget"
    assert b.rule == "spend <= cap"
    assert b.description == ""
    assert b.weight == ConstitutionWeight(1, 1)


def test_boundary_to_dict_shape() -> None:
    b = ConstitutionBoundary(
        identifier="b:budget",
        rule="spend <= cap",
        description="cap",
        weight=ConstitutionWeight(1),
    )
    assert b.to_dict() == {
        "identifier": "b:budget",
        "description": "cap",
        "rule": "spend <= cap",
        "weight": {"num": 1, "den": 1},
    }


def test_boundary_has_no_nested_constraints() -> None:
    # Unlike the legacy descriptive ConstitutionalBoundary, an RFC-0003 boundary is a
    # scope limit with its own rule and groups no constraints.
    b = ConstitutionBoundary(identifier="b", rule="r")
    assert not hasattr(b, "constraints")


def test_boundary_empty_identifier_rejected() -> None:
    with pytest.raises(ValueError):
        ConstitutionBoundary(identifier="", rule="r")


def test_boundary_empty_rule_rejected() -> None:
    with pytest.raises(ValueError):
        ConstitutionBoundary(identifier="b", rule="")


def test_boundary_is_frozen() -> None:
    b = ConstitutionBoundary(identifier="b", rule="r")
    with pytest.raises((AttributeError, TypeError)):
        b.identifier = "other"  # type: ignore[misc]


def test_boundary_and_constraint_are_distinct_types() -> None:
    # OQ-8: boundaries and constraints are distinct constructs, not interchangeable,
    # even though they share a field shape.
    c = ConstitutionConstraint(identifier="x", rule="r")
    b = ConstitutionBoundary(identifier="x", rule="r")
    assert c != b  # type: ignore[comparison-overlap]
    assert not isinstance(b, ConstitutionConstraint)
    assert not isinstance(c, ConstitutionBoundary)


# ---------------------------------------------------------------------------
# ConstitutionRequirement
# ---------------------------------------------------------------------------


def test_requirement_construction_and_defaults() -> None:
    r = ConstitutionRequirement(evidence_type="evidence:kyc")
    assert r.evidence_type == "evidence:kyc"
    assert r.weight == ConstitutionWeight(1, 1)


def test_requirement_to_dict_shape() -> None:
    r = ConstitutionRequirement(
        evidence_type="evidence:kyc", weight=ConstitutionWeight(3)
    )
    assert r.to_dict() == {
        "evidence_type": "evidence:kyc",
        "weight": {"num": 3, "den": 1},
    }


def test_requirement_empty_type_rejected() -> None:
    with pytest.raises(ValueError):
        ConstitutionRequirement(evidence_type="")


def test_requirement_non_str_type_rejected() -> None:
    with pytest.raises(TypeError):
        ConstitutionRequirement(evidence_type=None)  # type: ignore[arg-type]


def test_requirement_is_frozen() -> None:
    r = ConstitutionRequirement(evidence_type="t")
    with pytest.raises((AttributeError, TypeError)):
        r.evidence_type = "other"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# ConstitutionWeight (exact-rational weight domain; RFC-0003 §6.5 erratum)
# ---------------------------------------------------------------------------


def test_weight_integer_shorthand_defaults_denominator_one() -> None:
    assert ConstitutionWeight(2) == ConstitutionWeight(2, 1)
    assert ConstitutionWeight(2).to_dict() == {"num": 2, "den": 1}


def test_weight_zero_is_valid() -> None:
    assert ConstitutionWeight(0).to_dict() == {"num": 0, "den": 1}


def test_weight_rejects_negative() -> None:
    with pytest.raises(ValueError):
        ConstitutionWeight(-1)


def test_weight_rejects_non_positive_denominator() -> None:
    with pytest.raises(ValueError):
        ConstitutionWeight(1, 0)


def test_weight_rejects_non_reduced_fraction() -> None:
    with pytest.raises(ValueError):
        ConstitutionWeight(2, 4)


def test_weight_rejects_bool_and_float() -> None:
    with pytest.raises(TypeError):
        ConstitutionWeight(True)
    with pytest.raises(TypeError):
        ConstitutionWeight(1, 2.0)  # type: ignore[arg-type]


def test_weight_is_immutable() -> None:
    w = ConstitutionWeight(1, 2)
    with pytest.raises(dataclasses.FrozenInstanceError):
        w.num = 3  # type: ignore[misc]


def test_weight_round_trips_through_dict() -> None:
    w = ConstitutionWeight(3, 4)
    assert ConstitutionWeight.from_dict(w.to_dict()) == w


def test_weight_from_dict_rejects_unknown_and_non_int() -> None:
    with pytest.raises(ValueError):
        ConstitutionWeight.from_dict({"num": 1, "den": 1, "x": 0})
    with pytest.raises(TypeError):
        ConstitutionWeight.from_dict({"num": 1.0, "den": 1})


# ---------------------------------------------------------------------------
# Component weight validation (a component requires a ConstitutionWeight)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "factory",
    [
        lambda w: ConstitutionConstraint(identifier="c", rule="r", weight=w),
        lambda w: ConstitutionBoundary(identifier="b", rule="r", weight=w),
        lambda w: ConstitutionRequirement(evidence_type="t", weight=w),
    ],
)
@pytest.mark.parametrize("bad", [1, 1.0, "heavy", True, None])
def test_non_weight_value_rejected(
    factory: Callable[[object], object], bad: object
) -> None:
    # The weight domain is the exact-rational ConstitutionWeight; a bare int, a float,
    # a string, a bool, or None is not a weight (RFC-0003 §6.5 erratum).
    with pytest.raises(TypeError):
        factory(bad)


def test_explicit_rational_weight() -> None:
    c = ConstitutionConstraint(
        identifier="c", rule="r", weight=ConstitutionWeight(1, 2)
    )
    assert c.weight == ConstitutionWeight(1, 2)
    assert c.to_dict()["weight"] == {"num": 1, "den": 2}


# ---------------------------------------------------------------------------
# Constitution
# ---------------------------------------------------------------------------


def _full_constitution() -> Constitution:
    return Constitution(
        identifier="const:onboarding",
        version="1.0.0",
        constraints=(ConstitutionConstraint(identifier="c:quorum", rule="votes >= 3"),),
        boundaries=(ConstitutionBoundary(identifier="b:budget", rule="spend <= cap"),),
        requirements=(ConstitutionRequirement(evidence_type="evidence:kyc"),),
        metadata={"author": "gov"},
    )


def test_constitution_minimal_construction() -> None:
    c = Constitution(identifier="const:x", version="1")
    assert c.identifier == "const:x"
    assert c.version == "1"
    assert c.constraints == ()
    assert c.boundaries == ()
    assert c.requirements == ()
    assert dict(c.metadata) == {}


def test_constitution_identity_is_exact_pair() -> None:
    c = Constitution(identifier="const:x", version="2.3.4")
    assert c.identity == ("const:x", "2.3.4")


def test_constitution_to_dict_shape() -> None:
    data = _full_constitution().to_dict()
    assert set(data) == {
        "identifier",
        "version",
        "constraints",
        "boundaries",
        "requirements",
        "metadata",
    }
    assert data["identifier"] == "const:onboarding"
    assert data["version"] == "1.0.0"
    assert data["constraints"] == [
        {
            "identifier": "c:quorum",
            "description": "",
            "rule": "votes >= 3",
            "weight": {"num": 1, "den": 1},
        }
    ]
    assert data["boundaries"][0]["identifier"] == "b:budget"
    assert data["requirements"] == [
        {"evidence_type": "evidence:kyc", "weight": {"num": 1, "den": 1}}
    ]
    assert data["metadata"] == {"author": "gov"}


def test_constitution_empty_identifier_rejected() -> None:
    with pytest.raises(ValueError):
        Constitution(identifier="", version="1")


def test_constitution_empty_version_rejected() -> None:
    with pytest.raises(ValueError):
        Constitution(identifier="c", version="")


def test_constitution_wrong_constraint_type_rejected() -> None:
    # A boundary is not a constraint (distinct types); it must not slip into
    # ``constraints``.
    with pytest.raises(TypeError):
        Constitution(
            identifier="c",
            version="1",
            constraints=(  # type: ignore[arg-type]
                ConstitutionBoundary(identifier="b", rule="r"),
            ),
        )


def test_constitution_wrong_requirement_type_rejected() -> None:
    with pytest.raises(TypeError):
        Constitution(
            identifier="c",
            version="1",
            requirements=(  # type: ignore[arg-type]
                ConstitutionConstraint(identifier="c", rule="r"),
            ),
        )


def test_constitution_non_sequence_constraints_rejected() -> None:
    with pytest.raises(TypeError):
        Constitution(
            identifier="c", version="1", constraints="not a sequence"  # type: ignore[arg-type]
        )


def test_constitution_non_str_metadata_value_rejected() -> None:
    with pytest.raises(TypeError):
        Constitution(
            identifier="c", version="1", metadata={"k": 1}  # type: ignore[dict-item]
        )


def test_constitution_is_frozen() -> None:
    c = Constitution(identifier="c", version="1")
    with pytest.raises((AttributeError, TypeError)):
        c.version = "2"  # type: ignore[misc]


def test_constitution_collections_are_immutable_tuples() -> None:
    c = _full_constitution()
    assert isinstance(c.constraints, tuple)
    assert isinstance(c.boundaries, tuple)
    assert isinstance(c.requirements, tuple)
    with pytest.raises(TypeError):
        c.metadata["x"] = "y"  # type: ignore[index]


def test_constitution_equality_and_determinism() -> None:
    assert _full_constitution() == _full_constitution()
    assert _full_constitution().to_dict() == _full_constitution().to_dict()


# ---------------------------------------------------------------------------
# Represent-only: no uniqueness enforcement, no evaluation surface
# ---------------------------------------------------------------------------


def test_duplicate_identifiers_are_carried_not_rejected() -> None:
    # INV-6 uniqueness is a later validation layer's job; the object model represents
    # duplicates verbatim without raising.
    c = Constitution(
        identifier="c",
        version="1",
        constraints=(
            ConstitutionConstraint(identifier="dup", rule="a"),
            ConstitutionConstraint(identifier="dup", rule="b"),
        ),
        boundaries=(
            ConstitutionBoundary(identifier="dup", rule="x"),
            ConstitutionBoundary(identifier="dup", rule="y"),
        ),
    )
    assert len(c.constraints) == 2
    assert len(c.boundaries) == 2


def test_constitution_has_no_evaluation_or_verdict_surface() -> None:
    c = _full_constitution()
    for forbidden in (
        "evaluate",
        "verdict",
        "granted",
        "not_granted",
        "indeterminate",
        "determination",
        "decision",
        "score",
        "mu",
        "xi",
        "verify",
        "satisfied",
        "violated",
    ):
        assert not hasattr(c, forbidden)


def test_rule_is_carried_verbatim_and_uninterpreted() -> None:
    # An arbitrary, non-grammatical opaque string is accepted unchanged: the model
    # never parses or validates rule syntax (OQ-1 deferred).
    weird = "(( not really a language <<>> $$$ ))"
    c = ConstitutionConstraint(identifier="c", rule=weird)
    assert c.rule == weird


def test_module_imports_no_clock_io_or_evaluator() -> None:
    import intentics.runtime._internal.constitution as m

    for forbidden in (
        "datetime",
        "hashlib",
        "socket",
        "urllib",
        "requests",
        "CRLPrimitiveEvaluator",
        "CRLRuleSetEvaluator",
    ):
        assert forbidden not in vars(m)


def test_only_intended_constitution_layer_symbols_exposed() -> None:
    import intentics.runtime as runtime

    # Constitution* symbols excluding the RFC-0008 ConstitutionPackage* family and the
    # legacy descriptive Constitutional* family: the Sprint 64 object model, the
    # Sprint 66 canonical serializer and content address, the Sprint 69 rule binder, the
    # Sprint 70 predicate evaluator, the Sprint 74a resolver, the Sprint 74b-1
    # requirement-outcome model and Constitution-wide verdict composer, and the Sprint
    # 74b-2 requirement presence/integrity evaluator (input + evaluator).
    symbols = {
        name
        for name in runtime.__all__
        if name.startswith("Constitution")
        and "Package" not in name
        and not name.startswith("Constitutional")
    }
    assert symbols == {
        "Constitution",
        "ConstitutionConstraint",
        "ConstitutionBoundary",
        "ConstitutionRequirement",
        "ConstitutionWeight",
        "ConstitutionCanonicalizer",
        "ConstitutionCanonicalizationError",
        "ConstitutionContentAddress",
        "ConstitutionContentAddresser",
        "ConstitutionContentAddressError",
        "ConstitutionRuleBinder",
        "ConstitutionRuleBindingError",
        "ConstitutionPredicateEvaluator",
        "ConstitutionPredicateEvaluationOutcome",
        "ConstitutionPredicateKind",
        "ConstitutionPredicateEvaluationError",
        "ConstitutionResolution",
        "ConstitutionResolutionReason",
        "ConstitutionResolutionStatus",
        "ConstitutionComponentKind",
        "ConstitutionRequirementOutcome",
        "ConstitutionRequirementStatus",
        "ConstitutionRequirementEvaluationInput",
        "ConstitutionRequirementEvaluationError",
        "ConstitutionVerdict",
        "ConstitutionVerdictComposer",
        "ConstitutionVerdictCompositionError",
        "ConstitutionVerdictFinding",
        "ConstitutionVerdictLabel",
    }
