"""Tests for the CRL rule loader (Sprint 10, aligned with RFC-0005).

Everything here consumes the loader through the **public** Runtime API
(``intentics.runtime``). The tests prove that valid serialized rule data loads
into a typed ``CRLRule``, that invalid data fails with clear structured errors,
that unknown fields are rejected per RFC-0005 §17, and that the loader is an
admission path only — it evaluates and decides nothing.
"""

from __future__ import annotations

from typing import Any

import pytest

from intentics.runtime import (
    CRLRule,
    CRLRuleLoader,
    CRLRuleLoadError,
)


def _valid_rule_dict(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "crl_version": "1",
        "rule_id": "min-age",
        "rule_version": "1",
        "expression": {
            "op": "greater_than_or_equal",
            "field": "action.subject.age",
            "value": {"type": "integer", "literal": "18"},
        },
    }
    data.update(overrides)
    return data


def _expression_for(op: str) -> dict[str, Any]:
    """A minimal well-formed serialized expression for each RFC-0005 operator."""
    if op in {"exists", "missing"}:
        return {"op": op, "field": "evidence.kyc"}
    if op in {"in", "not_in"}:
        return {
            "op": op,
            "field": "action.region",
            "value": {"type": "set", "items": [{"type": "string", "literal": "EU"}]},
        }
    if op in {"all", "any"}:
        return {"op": op, "operands": [{"op": "exists", "field": "e"}]}
    if op == "not":
        return {"op": op, "operand": {"op": "exists", "field": "e"}}
    # comparison operators
    return {"op": op, "field": "f", "value": {"type": "integer", "literal": "1"}}


ALL_OPERATOR_NAMES = [
    "equals",
    "not_equals",
    "greater_than",
    "greater_than_or_equal",
    "less_than",
    "less_than_or_equal",
    "in",
    "not_in",
    "exists",
    "missing",
    "all",
    "any",
    "not",
]


# ---------------------------------------------------------------------------
# Valid loading
# ---------------------------------------------------------------------------


def test_valid_rule_loads_into_crl_rule() -> None:
    rule = CRLRuleLoader().load(_valid_rule_dict())
    assert isinstance(rule, CRLRule)
    assert rule.rule_id == "min-age"
    assert rule.expression.field == "action.subject.age"


def test_loaded_rule_round_trips_with_model() -> None:
    data = _valid_rule_dict(metadata={"category": "eligibility"})
    rule = CRLRuleLoader().load(data)
    assert rule == CRLRule.from_dict(data)
    assert CRLRuleLoader().load(rule.to_dict()) == rule


@pytest.mark.parametrize("op", ALL_OPERATOR_NAMES)
def test_all_supported_operators_load_structurally(op: str) -> None:
    rule = CRLRuleLoader().load(_valid_rule_dict(expression=_expression_for(op)))
    assert rule.expression.operator.value == op


def test_valid_metadata_loads() -> None:
    rule = CRLRuleLoader().load(_valid_rule_dict(metadata={"owner": "legal"}))
    assert rule.metadata == {"owner": "legal"}


# ---------------------------------------------------------------------------
# Missing required fields
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("field", ["rule_id", "rule_version", "expression"])
def test_missing_required_field_fails_clearly(field: str) -> None:
    data = _valid_rule_dict()
    del data[field]
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load(data)
    assert exc.value.code == "missing_field"
    assert field in str(exc.value)


def test_missing_crl_version_fails_clearly() -> None:
    data = _valid_rule_dict()
    del data["crl_version"]
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load(data)
    assert exc.value.code == "missing_field"


# ---------------------------------------------------------------------------
# Invalid structure
# ---------------------------------------------------------------------------


def test_non_mapping_fails_clearly() -> None:
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load(["not", "a", "mapping"])
    assert exc.value.code == "not_a_mapping"


def test_unsupported_operator_fails_clearly() -> None:
    data = _valid_rule_dict(expression={"op": "blort", "field": "f"})
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load(data)
    assert exc.value.code == "invalid_rule"
    assert "unrecognized CRL operator" in str(exc.value)


def test_invalid_operand_fails_clearly() -> None:
    # membership requires a set literal, not a scalar literal
    data = _valid_rule_dict(
        expression={
            "op": "in",
            "field": "f",
            "value": {"type": "string", "literal": "x"},
        }
    )
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load(data)
    assert exc.value.code == "invalid_rule"
    assert "set-literal" in str(exc.value)


def test_invalid_expression_structure_fails_clearly() -> None:
    # 'not' requires exactly one operand
    data = _valid_rule_dict(expression={"op": "not"})
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load(data)
    assert exc.value.code == "invalid_rule"


def test_invalid_metadata_fails_clearly() -> None:
    data = _valid_rule_dict(metadata={"k": 1})
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load(data)
    assert exc.value.code == "invalid_rule"


# ---------------------------------------------------------------------------
# Unknown-field policy: reject (RFC-0005 §17)
# ---------------------------------------------------------------------------


def test_unknown_top_level_field_is_rejected() -> None:
    data = _valid_rule_dict(priority="high")
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load(data)
    assert exc.value.code == "unknown_field"
    assert "priority" in str(exc.value)


def test_unknown_expression_field_is_rejected() -> None:
    data = _valid_rule_dict(
        expression={
            "op": "exists",
            "field": "f",
            "comment": "extraneous",
        }
    )
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load(data)
    assert exc.value.code == "unknown_field"
    assert "comment" in str(exc.value)


def test_misplaced_known_field_is_rejected() -> None:
    # 'operands' is a known key, but not on a predicate — RFC-0005 §17 rejects it
    # rather than silently dropping it (which bare construction would do).
    data = _valid_rule_dict(
        expression={
            "op": "exists",
            "field": "f",
            "operands": [{"op": "exists", "field": "g"}],
        }
    )
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load(data)
    assert exc.value.code == "unknown_field"
    assert "operands" in str(exc.value)


def test_unknown_operand_field_is_rejected() -> None:
    data = _valid_rule_dict(
        expression={
            "op": "equals",
            "field": "f",
            "value": {"type": "string", "literal": "x", "extra": "no"},
        }
    )
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load(data)
    assert exc.value.code == "unknown_field"
    assert "extra" in str(exc.value)


def test_unknown_field_nested_in_connective_is_rejected() -> None:
    data = _valid_rule_dict(
        expression={
            "op": "all",
            "operands": [{"op": "exists", "field": "f", "bogus": 1}],
        }
    )
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load(data)
    assert exc.value.code == "unknown_field"
    assert "bogus" in str(exc.value)


# ---------------------------------------------------------------------------
# JSON string loading
# ---------------------------------------------------------------------------


def test_valid_json_loads() -> None:
    import json

    rule = CRLRuleLoader().load_json(json.dumps(_valid_rule_dict()))
    assert isinstance(rule, CRLRule)
    assert rule.rule_id == "min-age"


def test_malformed_json_fails_clearly() -> None:
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load_json("{not valid json")
    assert exc.value.code == "malformed_json"


def test_json_non_object_is_rejected() -> None:
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load_json("[1, 2, 3]")
    assert exc.value.code == "not_a_mapping"


def test_load_json_requires_str() -> None:
    with pytest.raises(CRLRuleLoadError) as exc:
        CRLRuleLoader().load_json(123)  # type: ignore[arg-type]
    assert exc.value.code == "not_a_mapping"


# ---------------------------------------------------------------------------
# Structured error shape
# ---------------------------------------------------------------------------


def test_load_error_carries_structured_detail() -> None:
    try:
        CRLRuleLoader().load(_valid_rule_dict(priority="high"))
    except CRLRuleLoadError as exc:
        assert exc.detail.code == "unknown_field"
        assert exc.detail.message
        assert exc.detail.details["unknown"] == "priority"
        assert exc.detail.to_dict()["code"] == "unknown_field"
    else:  # pragma: no cover - the load must raise
        pytest.fail("expected CRLRuleLoadError")


# ---------------------------------------------------------------------------
# The loader is an admission path: it evaluates and decides nothing
# ---------------------------------------------------------------------------

FORBIDDEN_METHOD_NAMES = {
    "compile",
    "evaluate",
    "verify",
    "execute",
    "score",
    "judge",
    "enforce",
    "escalate",
    "allow",
    "deny",
    "grant",
    "decide",
    "apply",
}


def test_loader_exposes_only_admission_methods() -> None:
    public_callables = {
        name
        for name in dir(CRLRuleLoader)
        if not name.startswith("_") and callable(getattr(CRLRuleLoader, name))
    }
    assert public_callables == {"load", "load_json"}
    assert public_callables.isdisjoint(FORBIDDEN_METHOD_NAMES)


def test_loader_returns_a_descriptive_rule_not_a_decision() -> None:
    rule = CRLRuleLoader().load(_valid_rule_dict())
    # The loader yields the Sprint 9 descriptive model; it holds no outcome.
    assert isinstance(rule, CRLRule)
    assert not hasattr(rule, "result")
    assert not hasattr(rule, "decision")
