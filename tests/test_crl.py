"""Tests for the CRL rule object model (Sprint 9, aligned with RFC-0005).

Everything here consumes the CRL rule model through the **public** Runtime API
(``intentics.runtime``), exactly as a future Runtime module would. The tests
prove that CRL rules and expressions are constructible, structurally validated,
and serializable — and that they are purely descriptive: they parse nothing,
evaluate nothing, and decide nothing.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError, fields
from typing import Any

import pytest

from intentics.runtime import (
    CRLExpression,
    CRLFieldReference,
    CRLLiteral,
    CRLOperator,
    CRLResultLabel,
    CRLRule,
    CRLSetLiteral,
    CRLValueType,
)


def _construct(cls: Any, **kwargs: Any) -> Any:
    """Call ``cls`` with ``Any``-typed args (for intentionally-invalid inputs)."""
    return cls(**kwargs)


def _age_predicate() -> CRLExpression:
    return CRLExpression(
        operator=CRLOperator.GREATER_THAN_OR_EQUAL,
        field="action.subject.age",
        value=CRLLiteral(CRLValueType.INTEGER, "18"),
    )


def _rule(**overrides: Any) -> Any:
    kwargs: dict[str, Any] = {
        "crl_version": "1",
        "rule_id": "min-age",
        "rule_version": "1",
        "expression": _age_predicate(),
    }
    kwargs.update(overrides)
    return _construct(CRLRule, **kwargs)


# ---------------------------------------------------------------------------
# Valid construction
# ---------------------------------------------------------------------------


def test_valid_rule_construction() -> None:
    rule = _rule()
    assert rule.crl_version == "1"
    assert rule.rule_id == "min-age"
    assert rule.rule_version == "1"
    assert rule.expression.operator is CRLOperator.GREATER_THAN_OR_EQUAL


def test_valid_comparison_expression() -> None:
    expr = _age_predicate()
    assert expr.field == "action.subject.age"
    assert isinstance(expr.value, CRLLiteral)


def test_valid_membership_expression() -> None:
    expr = CRLExpression(
        operator=CRLOperator.IN,
        field="action.region",
        value=CRLSetLiteral(
            [
                CRLLiteral(CRLValueType.STRING, "EU"),
                CRLLiteral(CRLValueType.STRING, "UK"),
            ]
        ),
    )
    assert isinstance(expr.value, CRLSetLiteral)
    assert len(expr.value.items) == 2


def test_valid_presence_expression() -> None:
    expr = CRLExpression(operator=CRLOperator.EXISTS, field="evidence.kyc")
    assert expr.value is None


def test_valid_connective_all_expression() -> None:
    expr = CRLExpression(
        operator=CRLOperator.ALL,
        operands=[_age_predicate(), CRLExpression(CRLOperator.EXISTS, field="e")],
    )
    assert len(expr.operands) == 2


def test_valid_not_expression() -> None:
    expr = CRLExpression(operator=CRLOperator.NOT, operand=_age_predicate())
    assert expr.operand is not None


def test_valid_field_to_field_expression() -> None:
    expr = CRLExpression(
        operator=CRLOperator.EQUALS,
        field="action.region",
        value=CRLFieldReference("action.subject.declared_region"),
    )
    assert isinstance(expr.value, CRLFieldReference)


def test_single_operand_connective_is_allowed() -> None:
    expr = CRLExpression(operator=CRLOperator.ANY, operands=[_age_predicate()])
    assert len(expr.operands) == 1


def test_empty_set_literal_is_allowed() -> None:
    expr = CRLExpression(operator=CRLOperator.IN, field="f", value=CRLSetLiteral([]))
    assert isinstance(expr.value, CRLSetLiteral)
    assert expr.value.items == ()


# ---------------------------------------------------------------------------
# Supported operator names are accepted; unsupported fail clearly
# ---------------------------------------------------------------------------

SUPPORTED_OPERATOR_NAMES = [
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


@pytest.mark.parametrize("name", SUPPORTED_OPERATOR_NAMES)
def test_supported_operator_names_are_accepted(name: str) -> None:
    assert CRLOperator(name).value == name


def test_operator_set_is_exactly_rfc0005() -> None:
    assert {op.value for op in CRLOperator} == set(SUPPORTED_OPERATOR_NAMES)


def test_unsupported_operator_name_fails_clearly() -> None:
    with pytest.raises(ValueError, match="unrecognized CRL operator: 'blort'"):
        CRLExpression.from_dict({"op": "blort", "field": "f"})


def test_non_operator_type_fails_clearly() -> None:
    with pytest.raises(TypeError, match="operator must be a CRLOperator"):
        _construct(CRLExpression, operator="equals", field="f")


# ---------------------------------------------------------------------------
# Structural validation of rule metadata / identifiers
# ---------------------------------------------------------------------------


def test_missing_crl_version_fails_clearly() -> None:
    with pytest.raises(ValueError, match="crl_version must be a non-empty str"):
        _rule(crl_version="")


def test_missing_rule_id_fails_clearly() -> None:
    with pytest.raises(ValueError, match="rule_id must be a non-empty str"):
        _rule(rule_id="")


def test_missing_rule_version_fails_clearly() -> None:
    with pytest.raises(ValueError, match="rule_version must be a non-empty str"):
        _rule(rule_version="")


def test_non_expression_fails_clearly() -> None:
    with pytest.raises(TypeError, match="expression must be a CRLExpression"):
        _rule(expression="not-an-expression")


def test_invalid_metadata_fails_clearly() -> None:
    with pytest.raises(TypeError, match="values must be str"):
        _rule(metadata={"k": 1})


def test_valid_metadata_is_accepted() -> None:
    rule = _rule(metadata={"category": "eligibility"})
    assert rule.metadata == {"category": "eligibility"}


# ---------------------------------------------------------------------------
# Structural validation of expression shape (RFC-0005 §10, §17)
# ---------------------------------------------------------------------------


def test_comparison_requires_field() -> None:
    with pytest.raises(ValueError, match="requires a 'field'"):
        _construct(
            CRLExpression,
            operator=CRLOperator.EQUALS,
            value=CRLLiteral(CRLValueType.STRING, "x"),
        )


def test_comparison_requires_value() -> None:
    with pytest.raises(ValueError, match="requires a 'value'"):
        _construct(CRLExpression, operator=CRLOperator.EQUALS, field="f")


def test_presence_must_not_have_value() -> None:
    with pytest.raises(ValueError, match="must not carry a 'value'"):
        _construct(
            CRLExpression,
            operator=CRLOperator.EXISTS,
            field="f",
            value=CRLLiteral(CRLValueType.STRING, "x"),
        )


def test_membership_requires_set_literal() -> None:
    with pytest.raises(ValueError, match="requires a set-literal 'value'"):
        _construct(
            CRLExpression,
            operator=CRLOperator.IN,
            field="f",
            value=CRLLiteral(CRLValueType.STRING, "x"),
        )


def test_comparison_rejects_set_literal() -> None:
    with pytest.raises(ValueError, match="must not carry a set-literal 'value'"):
        _construct(
            CRLExpression,
            operator=CRLOperator.EQUALS,
            field="f",
            value=CRLSetLiteral([CRLLiteral(CRLValueType.STRING, "x")]),
        )


def test_ordering_over_boolean_fails_clearly() -> None:
    with pytest.raises(ValueError, match="cannot compare a boolean literal"):
        _construct(
            CRLExpression,
            operator=CRLOperator.GREATER_THAN,
            field="f",
            value=CRLLiteral(CRLValueType.BOOLEAN, True),
        )


def test_nary_connective_requires_operands() -> None:
    with pytest.raises(ValueError, match="requires at least one operand"):
        _construct(CRLExpression, operator=CRLOperator.ALL, operands=[])


def test_not_requires_exactly_one_operand() -> None:
    with pytest.raises(ValueError, match="requires exactly one 'operand'"):
        _construct(CRLExpression, operator=CRLOperator.NOT)


def test_connective_must_not_carry_field() -> None:
    with pytest.raises(ValueError, match="must not carry a 'field'"):
        _construct(
            CRLExpression,
            operator=CRLOperator.ALL,
            field="f",
            operands=[_age_predicate()],
        )


# ---------------------------------------------------------------------------
# Literal / operand validation
# ---------------------------------------------------------------------------


def test_boolean_literal_requires_bool_value() -> None:
    with pytest.raises(TypeError, match="boolean literal's value must be a bool"):
        _construct(CRLLiteral, value_type=CRLValueType.BOOLEAN, value="true")


def test_numeric_literal_must_be_non_empty_str() -> None:
    with pytest.raises(ValueError, match="integer literal must be a non-empty str"):
        _construct(CRLLiteral, value_type=CRLValueType.INTEGER, value="")


def test_string_literal_may_be_empty() -> None:
    assert CRLLiteral(CRLValueType.STRING, "").value == ""


def test_unrecognized_value_type_fails_clearly() -> None:
    with pytest.raises(ValueError, match="unrecognized CRL value type: 'money'"):
        CRLLiteral.from_dict({"type": "money", "literal": "1"})


def test_field_reference_requires_path() -> None:
    with pytest.raises(ValueError, match="path must be a non-empty str"):
        _construct(CRLFieldReference, path="")


# ---------------------------------------------------------------------------
# Serialization round-trips (RFC-0005 §21)
# ---------------------------------------------------------------------------


def _round_trips(expr: CRLExpression) -> bool:
    return CRLExpression.from_dict(expr.to_dict()) == expr


def test_comparison_round_trips() -> None:
    assert _round_trips(_age_predicate())


def test_membership_round_trips() -> None:
    expr = CRLExpression(
        operator=CRLOperator.NOT_IN,
        field="action.region",
        value=CRLSetLiteral([CRLLiteral(CRLValueType.STRING, "US")]),
    )
    assert _round_trips(expr)


def test_presence_round_trips() -> None:
    assert _round_trips(CRLExpression(CRLOperator.MISSING, field="evidence.kyc"))


def test_field_to_field_round_trips() -> None:
    expr = CRLExpression(
        operator=CRLOperator.EQUALS,
        field="a",
        value=CRLFieldReference("b"),
    )
    assert _round_trips(expr)


def test_nested_connective_round_trips() -> None:
    expr = CRLExpression(
        operator=CRLOperator.ALL,
        operands=[
            _age_predicate(),
            CRLExpression(
                CRLOperator.NOT, operand=CRLExpression(CRLOperator.EXISTS, field="x")
            ),
        ],
    )
    assert _round_trips(expr)


def test_rule_round_trips_with_metadata() -> None:
    rule = _rule(metadata={"category": "eligibility"})
    assert CRLRule.from_dict(rule.to_dict()) == rule


def test_rule_to_dict_omits_empty_metadata() -> None:
    assert "metadata" not in _rule().to_dict()


def test_rule_from_dict_reports_missing_required_field() -> None:
    with pytest.raises(ValueError, match="requires field 'expression'"):
        CRLRule.from_dict({"crl_version": "1", "rule_id": "r", "rule_version": "1"})


# ---------------------------------------------------------------------------
# Immutability
# ---------------------------------------------------------------------------


def test_rule_is_frozen() -> None:
    rule = CRLRule(
        crl_version="1", rule_id="r", rule_version="1", expression=_age_predicate()
    )
    with pytest.raises(FrozenInstanceError):
        rule.rule_id = "other"  # type: ignore[misc]


def test_expression_is_frozen() -> None:
    expr = _age_predicate()
    with pytest.raises(FrozenInstanceError):
        expr.field = "other"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Result labels exist structurally but are never produced
# ---------------------------------------------------------------------------


def test_result_labels_exist_structurally() -> None:
    assert {label.value for label in CRLResultLabel} == {
        "granted",
        "not_granted",
        "indeterminate",
    }


# ---------------------------------------------------------------------------
# The CRL rule model is descriptive: it evaluates and decides nothing
# ---------------------------------------------------------------------------


def test_rule_has_only_descriptive_fields() -> None:
    """A rule names a versioned expression; it holds no result/outcome field."""
    field_names = {f.name for f in fields(CRLRule)}
    assert field_names == {
        "crl_version",
        "rule_id",
        "rule_version",
        "expression",
        "metadata",
    }


def test_expression_has_only_descriptive_fields() -> None:
    field_names = {f.name for f in fields(CRLExpression)}
    assert field_names == {"operator", "field", "value", "operands", "operand"}


ALLOWED_PUBLIC_METHODS = {"to_dict", "from_dict"}

FORBIDDEN_METHOD_NAMES = {
    "parse",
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
    "run",
    "resolve",
    "infer",
}

CRL_DATACLASSES = [
    CRLRule,
    CRLExpression,
    CRLLiteral,
    CRLSetLiteral,
    CRLFieldReference,
]

CRL_ENUMS = [CRLOperator, CRLValueType, CRLResultLabel]


@pytest.mark.parametrize("cls", CRL_DATACLASSES)
def test_crl_dataclasses_expose_no_evaluation_behavior(cls: type) -> None:
    """No CRL model object parses, compiles, evaluates, or decides anything."""
    public_callables = {
        name
        for name in dir(cls)
        if not name.startswith("_") and callable(getattr(cls, name))
    }
    assert public_callables <= ALLOWED_PUBLIC_METHODS
    assert public_callables.isdisjoint(FORBIDDEN_METHOD_NAMES)


@pytest.mark.parametrize("cls", CRL_ENUMS)
def test_crl_enums_expose_no_evaluation_behavior(cls: type) -> None:
    """The CRL enums are pure vocabularies; they produce no result."""
    public_names = {name for name in dir(cls) if not name.startswith("_")}
    assert public_names.isdisjoint(FORBIDDEN_METHOD_NAMES)
