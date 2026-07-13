"""Tests for the Constitution rule-to-CRL binding adapter (Sprint 69).

The binder converts a Constitution opaque rule string into a typed ``CRLRule`` by
strict-JSON parsing plus delegation to the existing ``CRLRuleLoader``. It answers only
"can this string be represented as a valid CRL rule?" - it evaluates nothing. Per CTO
Decision C1 only ``ConstitutionConstraint.rule`` and ``ConstitutionBoundary.rule`` carry
a bindable rule; ``ConstitutionRequirement`` (RFC-0003 §3.4) carries none.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

import intentics.runtime._internal.constitution_rule_binding as binding_module
from intentics.runtime import (
    ConstitutionBoundary,
    ConstitutionConstraint,
    ConstitutionRequirement,
    ConstitutionRuleBinder,
    ConstitutionRuleBindingError,
    CRLExpression,
    CRLFieldReference,
    CRLLiteral,
    CRLOperator,
    CRLRule,
    CRLSetLiteral,
    CRLValueType,
)


def _rule_dict(expression: dict[str, object], **over: object) -> dict[str, object]:
    data: dict[str, object] = {
        "crl_version": "crl/1",
        "rule_id": "r-1",
        "rule_version": "1",
        "expression": expression,
    }
    data.update(over)
    return data


def _rule_json(expression: dict[str, object], **over: object) -> str:
    return json.dumps(_rule_dict(expression, **over))


_STRING_VALUE: dict[str, object] = {"type": "string", "literal": "open"}
_INT_VALUE: dict[str, object] = {"type": "integer", "literal": "5"}
_SET_VALUE: dict[str, object] = {
    "type": "set",
    "items": [{"type": "string", "literal": "a"}],
}

# One well-formed expression per supported primitive operator (RFC-0005 §13).
_PRIMITIVE_EXPRESSIONS: dict[str, dict[str, object]] = {
    "equals": {"op": "equals", "field": "nact.action", "value": _STRING_VALUE},
    "not_equals": {"op": "not_equals", "field": "nact.action", "value": _STRING_VALUE},
    "greater_than": {"op": "greater_than", "field": "ctx.n", "value": _INT_VALUE},
    "greater_than_or_equal": {
        "op": "greater_than_or_equal",
        "field": "ctx.n",
        "value": _INT_VALUE,
    },
    "less_than": {"op": "less_than", "field": "ctx.n", "value": _INT_VALUE},
    "less_than_or_equal": {
        "op": "less_than_or_equal",
        "field": "ctx.n",
        "value": _INT_VALUE,
    },
    "in": {"op": "in", "field": "ctx.role", "value": _SET_VALUE},
    "not_in": {"op": "not_in", "field": "ctx.role", "value": _SET_VALUE},
    "exists": {"op": "exists", "field": "nact.issuer"},
    "missing": {"op": "missing", "field": "nact.issuer"},
}


def _binder() -> ConstitutionRuleBinder:
    return ConstitutionRuleBinder()


# ---------------------------------------------------------------------------
# Valid primitive rules
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("op", sorted(_PRIMITIVE_EXPRESSIONS))
def test_binds_each_primitive_operator(op: str) -> None:
    rule = _binder().bind(_rule_json(_PRIMITIVE_EXPRESSIONS[op]))
    assert isinstance(rule, CRLRule)
    assert rule.expression.operator is CRLOperator(op)


def test_exact_field_preservation() -> None:
    rule = _binder().bind(
        _rule_json(
            {"op": "equals", "field": "nact.action", "value": _STRING_VALUE},
            crl_version="crl/2",
            rule_id="my-rule",
            rule_version="7",
        )
    )
    assert rule.crl_version == "crl/2"
    assert rule.rule_id == "my-rule"
    assert rule.rule_version == "7"
    assert rule.expression.field == "nact.action"


def test_scalar_literal_value_preserved() -> None:
    rule = _binder().bind(_rule_json(_PRIMITIVE_EXPRESSIONS["equals"]))
    value = rule.expression.value
    assert isinstance(value, CRLLiteral)
    assert value.value_type is CRLValueType.STRING
    assert value.value == "open"


def test_set_literal_value_preserved() -> None:
    rule = _binder().bind(_rule_json(_PRIMITIVE_EXPRESSIONS["in"]))
    value = rule.expression.value
    assert isinstance(value, CRLSetLiteral)
    assert tuple(item.value for item in value.items) == ("a",)


def test_field_reference_value_preserved() -> None:
    rule = _binder().bind(
        _rule_json({"op": "equals", "field": "a.b", "value": {"field": "c.d"}})
    )
    value = rule.expression.value
    assert isinstance(value, CRLFieldReference)
    assert value.path == "c.d"


def test_equal_json_binds_to_equal_crl_objects() -> None:
    text = _rule_json(_PRIMITIVE_EXPRESSIONS["equals"])
    assert _binder().bind(text) == _binder().bind(text)


def test_binding_is_deterministic_and_input_preserved() -> None:
    text = _rule_json(_PRIMITIVE_EXPRESSIONS["exists"])
    original = str(text)
    first = _binder().bind(text)
    second = _binder().bind(text)
    assert first == second
    assert text == original  # binder never mutates its input


# ---------------------------------------------------------------------------
# Valid composition rules
# ---------------------------------------------------------------------------


def test_binds_all_connective_and_preserves_child_order() -> None:
    expr: dict[str, object] = {
        "op": "all",
        "operands": [
            _PRIMITIVE_EXPRESSIONS["exists"],
            _PRIMITIVE_EXPRESSIONS["equals"],
            _PRIMITIVE_EXPRESSIONS["missing"],
        ],
    }
    rule = _binder().bind(_rule_json(expr))
    assert rule.expression.operator is CRLOperator.ALL
    ops = tuple(child.operator for child in rule.expression.operands)
    assert ops == (CRLOperator.EXISTS, CRLOperator.EQUALS, CRLOperator.MISSING)


def test_binds_any_connective() -> None:
    expr: dict[str, object] = {
        "op": "any",
        "operands": [_PRIMITIVE_EXPRESSIONS["exists"]],
    }
    rule = _binder().bind(_rule_json(expr))
    assert rule.expression.operator is CRLOperator.ANY


def test_binds_not_connective_over_nested_rule() -> None:
    expr: dict[str, object] = {"op": "not", "operand": _PRIMITIVE_EXPRESSIONS["equals"]}
    rule = _binder().bind(_rule_json(expr))
    assert rule.expression.operator is CRLOperator.NOT
    assert rule.expression.operand is not None
    assert rule.expression.operand.operator is CRLOperator.EQUALS


def test_nested_composition_is_deterministic() -> None:
    expr: dict[str, object] = {
        "op": "all",
        "operands": [
            {"op": "any", "operands": [_PRIMITIVE_EXPRESSIONS["exists"]]},
            {"op": "not", "operand": _PRIMITIVE_EXPRESSIONS["missing"]},
        ],
    }
    text = _rule_json(expr)
    assert _binder().bind(text) == _binder().bind(text)


def test_child_operands_are_immutable_tuple() -> None:
    expr: dict[str, object] = {
        "op": "any",
        "operands": [_PRIMITIVE_EXPRESSIONS["exists"]],
    }
    rule = _binder().bind(_rule_json(expr))
    assert isinstance(rule.expression.operands, tuple)


# ---------------------------------------------------------------------------
# JSON handling
# ---------------------------------------------------------------------------


def test_insignificant_whitespace_accepted() -> None:
    text = "  \n\t" + _rule_json(_PRIMITIVE_EXPRESSIONS["exists"]) + "\n "
    assert isinstance(_binder().bind(text), CRLRule)


def test_reordered_object_keys_bind_to_equivalent_object() -> None:
    a = json.dumps(
        {
            "crl_version": "crl/1",
            "rule_id": "r-1",
            "rule_version": "1",
            "expression": {"op": "exists", "field": "x"},
        }
    )
    b = json.dumps(
        {
            "expression": {"field": "x", "op": "exists"},
            "rule_version": "1",
            "rule_id": "r-1",
            "crl_version": "crl/1",
        }
    )
    assert _binder().bind(a) == _binder().bind(b)


def test_malformed_json_rejected() -> None:
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind('{"crl_version": ')
    assert exc.value.code == "malformed_rule_json"


def test_trailing_content_rejected() -> None:
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(_rule_json(_PRIMITIVE_EXPRESSIONS["exists"]) + " trailing")
    assert exc.value.code == "malformed_rule_json"


def test_duplicate_object_keys_rejected() -> None:
    text = (
        '{"crl_version": "crl/1", "rule_id": "r-1", "rule_id": "r-2",'
        ' "rule_version": "1", "expression": {"op": "exists", "field": "x"}}'
    )
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(text)
    assert exc.value.code == "duplicate_json_key"


def test_nested_duplicate_object_keys_rejected() -> None:
    # Duplicate keys are rejected at any nesting depth, not only at the top level.
    text = (
        '{"crl_version": "crl/1", "rule_id": "r-1", "rule_version": "1",'
        ' "expression": {"op": "exists", "op": "missing", "field": "x"}}'
    )
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(text)
    assert exc.value.code == "duplicate_json_key"


@pytest.mark.parametrize("payload", ["[]", '"hello"', "5", "true", "null"])
def test_non_object_top_level_rejected(payload: str) -> None:
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(payload)
    assert exc.value.code == "unsupported_rule_shape"


@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity"])
def test_non_finite_number_token_rejected(token: str) -> None:
    text = (
        '{"crl_version": "crl/1", "rule_id": "r-1", "rule_version": "1",'
        ' "expression": {"op": "equals", "field": "x",'
        ' "value": {"type": "decimal", "literal": ' + token + "}}}"
    )
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(text)
    assert exc.value.code == "malformed_rule_json"


def test_overflow_float_rejected_as_non_finite() -> None:
    text = (
        '{"crl_version": "crl/1", "rule_id": "r-1", "rule_version": "1",'
        ' "expression": {"op": "equals", "field": "x",'
        ' "value": {"type": "decimal", "literal": 1e999}}}'
    )
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(text)
    assert exc.value.code == "malformed_rule_json"


def test_empty_string_rejected() -> None:
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind("")
    assert exc.value.code == "invalid_rule"


def test_whitespace_only_string_rejected() -> None:
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind("   \n\t ")
    assert exc.value.code == "invalid_rule"


def test_non_string_input_rejected() -> None:
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(123)  # type: ignore[arg-type]
    assert exc.value.code == "invalid_rule"


# ---------------------------------------------------------------------------
# CRL validation (valid JSON that is not a valid CRL rule)
# ---------------------------------------------------------------------------


def test_unknown_operator_rejected() -> None:
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(_rule_json({"op": "sometimes", "field": "x"}))
    assert exc.value.code == "invalid_crl_rule"
    assert exc.value.detail.details.get("cause") == "invalid_rule"


def test_missing_required_field_rejected() -> None:
    text = json.dumps({"crl_version": "crl/1", "rule_id": "r-1", "rule_version": "1"})
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(text)
    assert exc.value.code == "invalid_crl_rule"
    assert exc.value.detail.details.get("cause") == "missing_field"


def test_unexpected_top_level_field_rejected() -> None:
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(_rule_json(_PRIMITIVE_EXPRESSIONS["exists"], surprise=1))
    assert exc.value.code == "invalid_crl_rule"
    assert exc.value.detail.details.get("cause") == "unknown_field"


def test_unexpected_expression_field_rejected() -> None:
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(
            _rule_json({"op": "exists", "field": "x", "value": _STRING_VALUE})
        )
    assert exc.value.code == "invalid_crl_rule"


def test_invalid_literal_value_rejected() -> None:
    # A boolean literal whose value is not a bool is an invalid CRL literal.
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(
            _rule_json(
                {
                    "op": "equals",
                    "field": "x",
                    "value": {"type": "boolean", "literal": "yes"},
                }
            )
        )
    assert exc.value.code == "invalid_crl_rule"


def test_invalid_path_expression_rejected() -> None:
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(_rule_json({"op": "exists", "field": ""}))
    assert exc.value.code == "invalid_crl_rule"


def test_invalid_composition_shape_rejected() -> None:
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(_rule_json({"op": "all", "operands": []}))
    assert exc.value.code == "invalid_crl_rule"


def test_invalid_child_rule_rejected() -> None:
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(
            _rule_json({"op": "any", "operands": [{"op": "nope", "field": "x"}]})
        )
    assert exc.value.code == "invalid_crl_rule"


def test_unsupported_rule_set_representation_rejected() -> None:
    # A rule-set document (a collection) is not a single CRLRule.
    text = json.dumps({"rules": [_rule_dict(_PRIMITIVE_EXPRESSIONS["exists"])]})
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(text)
    assert exc.value.code == "invalid_crl_rule"


def test_nested_non_mapping_value_rejected() -> None:
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(_rule_json({"op": "equals", "field": "x", "value": [1, 2]}))
    assert exc.value.code == "invalid_crl_rule"


# ---------------------------------------------------------------------------
# Constitution integration (CTO Decision C1)
# ---------------------------------------------------------------------------


def test_binds_constitution_constraint_rule() -> None:
    constraint = ConstitutionConstraint(
        identifier="c1", rule=_rule_json(_PRIMITIVE_EXPRESSIONS["exists"])
    )
    assert isinstance(_binder().bind(constraint.rule), CRLRule)


def test_binds_constitution_boundary_rule() -> None:
    boundary = ConstitutionBoundary(
        identifier="b1", rule=_rule_json(_PRIMITIVE_EXPRESSIONS["equals"])
    )
    assert isinstance(_binder().bind(boundary.rule), CRLRule)


def test_requirement_has_no_bindable_rule() -> None:
    requirement = ConstitutionRequirement(evidence_type="kyc")
    assert not hasattr(requirement, "rule")
    assert "rule" not in {f.name for f in dataclasses.fields(ConstitutionRequirement)}


def test_binding_does_not_mutate_the_constitution_component() -> None:
    constraint = ConstitutionConstraint(
        identifier="c1", rule=_rule_json(_PRIMITIVE_EXPRESSIONS["exists"])
    )
    before = constraint.to_dict()
    _binder().bind(constraint.rule)
    assert constraint.to_dict() == before


def test_sprint_64_constitution_schema_unchanged() -> None:
    assert [f.name for f in dataclasses.fields(ConstitutionConstraint)] == [
        "identifier",
        "rule",
        "description",
        "weight",
    ]
    assert [f.name for f in dataclasses.fields(ConstitutionBoundary)] == [
        "identifier",
        "rule",
        "description",
        "weight",
    ]
    assert [f.name for f in dataclasses.fields(ConstitutionRequirement)] == [
        "evidence_type",
        "weight",
    ]


# ---------------------------------------------------------------------------
# Determinism and immutability
# ---------------------------------------------------------------------------


def test_bound_rule_is_immutable() -> None:
    rule = _binder().bind(_rule_json(_PRIMITIVE_EXPRESSIONS["exists"]))
    with pytest.raises(dataclasses.FrozenInstanceError):
        rule.rule_id = "changed"  # type: ignore[misc]


def test_bound_expression_matches_direct_model_construction() -> None:
    rule = _binder().bind(_rule_json(_PRIMITIVE_EXPRESSIONS["exists"]))
    expected = CRLExpression(operator=CRLOperator.EXISTS, field="nact.issuer")
    assert rule.expression == expected


# ---------------------------------------------------------------------------
# Security boundaries
# ---------------------------------------------------------------------------


def test_module_contains_no_dynamic_execution_surface() -> None:
    source = Path(binding_module.__file__).read_text(encoding="utf-8")
    for forbidden in (
        "eval(",
        "exec(",
        "__import__",
        "importlib",
        "compile(",
        "pickle",
        "yaml",
        "subprocess",
        "os.system",
        "socket",
        "urllib",
        "marshal",
    ):
        assert forbidden not in source


def test_rule_naming_a_python_object_is_treated_as_inert_data() -> None:
    # A payload attempting object injection is just unknown data - never constructed.
    text = _rule_json(
        _PRIMITIVE_EXPRESSIONS["exists"],
        **{"py/object": "os.system"},
    )
    with pytest.raises(ConstitutionRuleBindingError) as exc:
        _binder().bind(text)
    assert exc.value.code == "invalid_crl_rule"


def test_binder_exposes_no_evaluation_surface() -> None:
    binder = _binder()
    for forbidden in ("evaluate", "eval", "run", "execute", "decide", "verify"):
        assert not hasattr(binder, forbidden)


def test_binder_does_not_import_constitution_layer() -> None:
    # Dependency direction: the binder depends on CRL, not on the Constitution layer.
    source = Path(binding_module.__file__).read_text(encoding="utf-8")
    assert "_internal.constitution import" not in source
    assert "_internal.constitution_" not in source
