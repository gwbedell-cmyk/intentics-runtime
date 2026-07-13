"""Tests for RFC-0003 Constitution deserialization (Sprint 74a).

``Constitution.from_dict`` (and the component ``from_dict`` classmethods) reconstruct a
typed Constitution from a serialized artifact under a **strict closed schema**: it is
the exact inverse of ``to_dict``, rejects unknown or malformed fields, and reconstructs
structure only - it binds no rule, draws no verdict, and evaluates nothing.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import intentics.runtime._internal.constitution as module
from intentics.runtime import (
    Constitution,
    ConstitutionBoundary,
    ConstitutionConstraint,
    ConstitutionRequirement,
    ConstitutionWeight,
)


def _full() -> Constitution:
    return Constitution(
        identifier="org.example.access",
        version="2.0",
        constraints=[
            ConstitutionConstraint(
                identifier="c1",
                rule="role == admin",
                description="d",
                weight=ConstitutionWeight(2),
            )
        ],
        boundaries=[
            ConstitutionBoundary(
                identifier="b1", rule="scope <= team", weight=ConstitutionWeight(1, 2)
            )
        ],
        requirements=[
            ConstitutionRequirement(evidence_type="kyc", weight=ConstitutionWeight(3))
        ],
        metadata={"a": "1", "z": "26"},
    )


# ---------------------------------------------------------------------------
# Exact round-trips
# ---------------------------------------------------------------------------


def test_minimal_round_trip() -> None:
    c = Constitution(identifier="c", version="1")
    assert Constitution.from_dict(c.to_dict()) == c


def test_full_round_trip() -> None:
    c = _full()
    assert Constitution.from_dict(c.to_dict()) == c


def test_component_round_trips() -> None:
    con = ConstitutionConstraint(
        identifier="c", rule="r", description="d", weight=ConstitutionWeight(5, 2)
    )
    bnd = ConstitutionBoundary(identifier="b", rule="r")
    req = ConstitutionRequirement(evidence_type="t", weight=ConstitutionWeight(0))
    assert ConstitutionConstraint.from_dict(con.to_dict()) == con
    assert ConstitutionBoundary.from_dict(bnd.to_dict()) == bnd
    assert ConstitutionRequirement.from_dict(req.to_dict()) == req


def test_duplicate_identifiers_and_order_preserved() -> None:
    c = Constitution(
        identifier="c",
        version="1",
        constraints=[
            ConstitutionConstraint(identifier="dup", rule="x"),
            ConstitutionConstraint(identifier="dup", rule="y"),
        ],
    )
    restored = Constitution.from_dict(c.to_dict())
    assert [x.identifier for x in restored.constraints] == ["dup", "dup"]
    assert [x.rule for x in restored.constraints] == ["x", "y"]


def test_opaque_rule_preserved_verbatim() -> None:
    rule = 'a && (b || !c) == "x" {json:1}'
    c = Constitution(
        identifier="c",
        version="1",
        constraints=[ConstitutionConstraint(identifier="k", rule=rule)],
    )
    assert Constitution.from_dict(c.to_dict()).constraints[0].rule == rule


# ---------------------------------------------------------------------------
# Defaults for optional fields
# ---------------------------------------------------------------------------


def test_optional_fields_default_when_absent() -> None:
    c = Constitution.from_dict({"identifier": "c", "version": "1"})
    assert c.constraints == ()
    assert c.boundaries == ()
    assert c.requirements == ()
    assert dict(c.metadata) == {}


def test_component_optional_fields_default_when_absent() -> None:
    con = ConstitutionConstraint.from_dict({"identifier": "c", "rule": "r"})
    assert con.description == ""
    assert con.weight == ConstitutionWeight(1, 1)
    req = ConstitutionRequirement.from_dict({"evidence_type": "t"})
    assert req.weight == ConstitutionWeight(1, 1)


# ---------------------------------------------------------------------------
# Strict closed schema: unknown fields rejected
# ---------------------------------------------------------------------------


def test_unknown_constitution_field_rejected() -> None:
    with pytest.raises(ValueError):
        Constitution.from_dict({"identifier": "c", "version": "1", "extra": 1})


def test_unknown_constraint_field_rejected() -> None:
    with pytest.raises(ValueError):
        ConstitutionConstraint.from_dict(
            {"identifier": "c", "rule": "r", "surprise": True}
        )


def test_unknown_weight_field_rejected() -> None:
    with pytest.raises(ValueError):
        ConstitutionWeight.from_dict({"num": 1, "den": 1, "scale": 2})


# ---------------------------------------------------------------------------
# Malformed / missing fields rejected
# ---------------------------------------------------------------------------


def test_missing_required_field_rejected() -> None:
    with pytest.raises(ValueError):
        Constitution.from_dict({"identifier": "c"})  # no version


def test_non_mapping_rejected() -> None:
    with pytest.raises(TypeError):
        Constitution.from_dict([1, 2, 3])  # type: ignore[arg-type]


def test_component_collection_must_be_sequence() -> None:
    with pytest.raises(TypeError):
        Constitution.from_dict(
            {"identifier": "c", "version": "1", "constraints": {"not": "a list"}}
        )


def test_component_item_must_be_mapping() -> None:
    with pytest.raises(TypeError):
        Constitution.from_dict(
            {"identifier": "c", "version": "1", "constraints": ["not a mapping"]}
        )


def test_legacy_float_weight_rejected_on_deserialization() -> None:
    # A legacy serialized ``"weight": 1.0`` is not the exact-rational object form and is
    # rejected, not silently converted (RFC-0003 §6.5 erratum migration boundary).
    with pytest.raises(TypeError):
        ConstitutionConstraint.from_dict(
            {"identifier": "c", "rule": "r", "weight": 1.0}
        )


def test_non_reduced_weight_rejected_on_deserialization() -> None:
    with pytest.raises(ValueError):
        ConstitutionRequirement.from_dict(
            {"evidence_type": "t", "weight": {"num": 2, "den": 4}}
        )


# ---------------------------------------------------------------------------
# Reconstruction is structural only (no evaluation)
# ---------------------------------------------------------------------------


def test_module_deserialization_evaluates_nothing() -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
    for forbidden in (
        "ConstitutionRuleBinder",
        "ConstitutionPredicateEvaluator",
        "CRLPrimitiveEvaluator",
        "eval(",
        "exec(",
        "def verify",
        "def evaluate",
    ):
        assert forbidden not in source
