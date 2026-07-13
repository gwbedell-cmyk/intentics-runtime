"""Tests for the CRL primitive evaluator (Sprint 13, aligned with RFC-0005).

Everything here consumes the evaluator through the **public** Runtime API
(``intentics.runtime``). The tests implement RFC-0005's canonical test vectors
(§23) for the primitive predicates and prove the doctrine: missing facts are
never guessed, type mismatches are never coerced, malformed/unsupported rules
raise rather than produce a verdict, and evaluation is pure.
"""

from __future__ import annotations

from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalRequest,
    CRLEvaluationError,
    CRLEvaluationResult,
    CRLExpression,
    CRLFieldReference,
    CRLLiteral,
    CRLOperator,
    CRLPrimitiveEvaluator,
    CRLResultLabel,
    CRLRule,
    CRLRuleSet,
    CRLSetLiteral,
    CRLValueType,
    EvaluationInputProjector,
)


# Field paths under the RFC-0006 namespaces.
def _meta(key: str) -> str:
    return f"nact.action_specification.metadata.{key}"


FIELD_KYC = "context.evidence.kyc"

GRANTED = CRLResultLabel.GRANTED
NOT_GRANTED = CRLResultLabel.NOT_GRANTED
INDETERMINATE = CRLResultLabel.INDETERMINATE


def _input(
    metadata: dict[str, str] | None = None,
    evidence: dict[str, bool] | None = None,
) -> Any:
    request = ConstitutionalRequest(
        identifier="req-1",
        actor=ConstitutionalActor(identifier="alice"),
        action=ConstitutionalAction(identifier="act"),
        context=ConstitutionalContext(identifier="ctx"),
        metadata=metadata or {},
    )
    observations = {"evidence": evidence} if evidence else None
    return EvaluationInputProjector().project(request, observations=observations)


def _rule(expression: CRLExpression, *, crl_version: str = "1") -> CRLRule:
    return CRLRule(
        crl_version=crl_version,
        rule_id="r-1",
        rule_version="3",
        expression=expression,
    )


def _pred(op: CRLOperator, field: str, value: Any = None) -> CRLExpression:
    return CRLExpression(operator=op, field=field, value=value)


def _lit(value_type: CRLValueType, value: Any) -> CRLLiteral:
    return CRLLiteral(value_type, value)


def _eval(expression: CRLExpression, evaluation_input: Any) -> CRLResultLabel:
    return CRLPrimitiveEvaluator().evaluate(_rule(expression), evaluation_input).result


# ---------------------------------------------------------------------------
# RFC-0005 §23 canonical vectors — equals / not_equals
# ---------------------------------------------------------------------------


def test_t1_equals_granted() -> None:
    inp = _input(metadata={"region": "EU"})
    assert (
        _eval(
            _pred(CRLOperator.EQUALS, _meta("region"), _lit(CRLValueType.STRING, "EU")),
            inp,
        )
        is GRANTED
    )


def test_t2_equals_present_and_different_not_granted() -> None:
    inp = _input(metadata={"region": "US"})
    assert (
        _eval(
            _pred(CRLOperator.EQUALS, _meta("region"), _lit(CRLValueType.STRING, "EU")),
            inp,
        )
        is NOT_GRANTED
    )


def test_t3_equals_missing_indeterminate() -> None:
    inp = _input(metadata={})
    assert (
        _eval(
            _pred(CRLOperator.EQUALS, _meta("region"), _lit(CRLValueType.STRING, "EU")),
            inp,
        )
        is INDETERMINATE
    )


def test_t4_not_equals_present_granted() -> None:
    inp = _input(metadata={"region": "US"})
    assert (
        _eval(
            _pred(
                CRLOperator.NOT_EQUALS, _meta("region"), _lit(CRLValueType.STRING, "EU")
            ),
            inp,
        )
        is GRANTED
    )


# ---------------------------------------------------------------------------
# RFC-0005 §23 — ordering (numeric)
# ---------------------------------------------------------------------------


def test_t5_gte_numeric_granted() -> None:
    inp = _input(metadata={"age": "21"})
    assert (
        _eval(
            _pred(
                CRLOperator.GREATER_THAN_OR_EQUAL,
                _meta("age"),
                _lit(CRLValueType.INTEGER, "18"),
            ),
            inp,
        )
        is GRANTED
    )


def test_t6_gte_numeric_not_granted() -> None:
    inp = _input(metadata={"age": "16"})
    assert (
        _eval(
            _pred(
                CRLOperator.GREATER_THAN_OR_EQUAL,
                _meta("age"),
                _lit(CRLValueType.INTEGER, "18"),
            ),
            inp,
        )
        is NOT_GRANTED
    )


def test_t7_gte_missing_indeterminate() -> None:
    inp = _input(metadata={})
    assert (
        _eval(
            _pred(
                CRLOperator.GREATER_THAN_OR_EQUAL,
                _meta("age"),
                _lit(CRLValueType.INTEGER, "18"),
            ),
            inp,
        )
        is INDETERMINATE
    )


def test_t8_less_than_decimal_granted() -> None:
    inp = _input(metadata={"amount": "10.50"})
    assert (
        _eval(
            _pred(
                CRLOperator.LESS_THAN, _meta("amount"), _lit(CRLValueType.INTEGER, "20")
            ),
            inp,
        )
        is GRANTED
    )


def test_numeric_type_mismatch_is_indeterminate() -> None:
    # A non-numeric field value against a numeric literal: type mismatch → UNKNOWN.
    inp = _input(metadata={"age": "not-a-number"})
    assert (
        _eval(
            _pred(
                CRLOperator.GREATER_THAN_OR_EQUAL,
                _meta("age"),
                _lit(CRLValueType.INTEGER, "18"),
            ),
            inp,
        )
        is INDETERMINATE
    )


def test_cross_numeric_equality() -> None:
    # integer 2 equals decimal 2.0 (RFC-0005 §12).
    inp = _input(metadata={"count": "2"})
    assert (
        _eval(
            _pred(
                CRLOperator.EQUALS, _meta("count"), _lit(CRLValueType.DECIMAL, "2.0")
            ),
            inp,
        )
        is GRANTED
    )


# ---------------------------------------------------------------------------
# RFC-0005 §23 — membership
# ---------------------------------------------------------------------------


def _set(*items: CRLLiteral) -> CRLSetLiteral:
    return CRLSetLiteral(list(items))


def test_t9_in_member_granted() -> None:
    inp = _input(metadata={"region": "EU"})
    s = _set(_lit(CRLValueType.STRING, "EU"), _lit(CRLValueType.STRING, "UK"))
    assert _eval(_pred(CRLOperator.IN, _meta("region"), s), inp) is GRANTED


def test_t10_in_non_member_not_granted() -> None:
    inp = _input(metadata={"region": "US"})
    s = _set(_lit(CRLValueType.STRING, "EU"), _lit(CRLValueType.STRING, "UK"))
    assert _eval(_pred(CRLOperator.IN, _meta("region"), s), inp) is NOT_GRANTED


def test_t11_in_missing_indeterminate() -> None:
    inp = _input(metadata={})
    s = _set(_lit(CRLValueType.STRING, "EU"))
    assert _eval(_pred(CRLOperator.IN, _meta("region"), s), inp) is INDETERMINATE


def test_t12_not_in_non_member_granted() -> None:
    inp = _input(metadata={"region": "US"})
    s = _set(_lit(CRLValueType.STRING, "EU"), _lit(CRLValueType.STRING, "UK"))
    assert _eval(_pred(CRLOperator.NOT_IN, _meta("region"), s), inp) is GRANTED


def test_t27_cross_numeric_membership() -> None:
    inp = _input(metadata={"count": "2"})
    s = _set(_lit(CRLValueType.DECIMAL, "2.0"))
    assert _eval(_pred(CRLOperator.IN, _meta("count"), s), inp) is GRANTED


def test_t28_empty_set_membership() -> None:
    inp = _input(metadata={"region": "EU"})
    assert _eval(_pred(CRLOperator.IN, _meta("region"), _set()), inp) is NOT_GRANTED
    assert _eval(_pred(CRLOperator.NOT_IN, _meta("region"), _set()), inp) is GRANTED


# ---------------------------------------------------------------------------
# RFC-0005 §23 — presence (exists / missing are never UNKNOWN)
# ---------------------------------------------------------------------------


def test_t13_exists_present_granted() -> None:
    inp = _input(evidence={"kyc": True})
    assert _eval(_pred(CRLOperator.EXISTS, FIELD_KYC), inp) is GRANTED


def test_t14_exists_missing_not_granted() -> None:
    inp = _input()
    assert _eval(_pred(CRLOperator.EXISTS, FIELD_KYC), inp) is NOT_GRANTED


def test_t15_missing_absent_granted() -> None:
    inp = _input()
    assert _eval(_pred(CRLOperator.MISSING, FIELD_KYC), inp) is GRANTED


def test_t16_missing_present_not_granted() -> None:
    inp = _input(evidence={"kyc": True})
    assert _eval(_pred(CRLOperator.MISSING, FIELD_KYC), inp) is NOT_GRANTED


def test_equals_boolean_presence_marker() -> None:
    inp = _input(evidence={"kyc": True})
    assert (
        _eval(
            _pred(CRLOperator.EQUALS, FIELD_KYC, _lit(CRLValueType.BOOLEAN, True)), inp
        )
        is GRANTED
    )


def test_boolean_literal_vs_string_field_is_indeterminate() -> None:
    inp = _input(metadata={"region": "EU"})
    assert (
        _eval(
            _pred(
                CRLOperator.EQUALS, _meta("region"), _lit(CRLValueType.BOOLEAN, True)
            ),
            inp,
        )
        is INDETERMINATE
    )


# ---------------------------------------------------------------------------
# RFC-0005 §23 — field-to-field (T25 / T26)
# ---------------------------------------------------------------------------


def test_t25_field_to_field_equal_granted() -> None:
    inp = _input(metadata={"region": "EU", "declared": "EU"})
    expr = _pred(
        CRLOperator.EQUALS, _meta("region"), CRLFieldReference(_meta("declared"))
    )
    assert _eval(expr, inp) is GRANTED


def test_field_to_field_unequal_not_granted() -> None:
    inp = _input(metadata={"region": "EU", "declared": "US"})
    expr = _pred(
        CRLOperator.EQUALS, _meta("region"), CRLFieldReference(_meta("declared"))
    )
    assert _eval(expr, inp) is NOT_GRANTED


def test_t26_field_to_field_operand_missing_indeterminate() -> None:
    inp = _input(metadata={"region": "EU"})
    expr = _pred(
        CRLOperator.EQUALS, _meta("region"), CRLFieldReference(_meta("declared"))
    )
    assert _eval(expr, inp) is INDETERMINATE


def test_field_to_field_ordering_is_unsupported() -> None:
    inp = _input(metadata={"a": "1", "b": "2"})
    expr = _pred(CRLOperator.LESS_THAN, _meta("a"), CRLFieldReference(_meta("b")))
    with pytest.raises(CRLEvaluationError) as exc:
        CRLPrimitiveEvaluator().evaluate(_rule(expr), inp)
    assert exc.value.code == "unsupported"


# ---------------------------------------------------------------------------
# Malformed / unsupported / version
# ---------------------------------------------------------------------------


def test_single_operand_connective_equals_its_child() -> None:
    # RFC-0005 §16: all([X]) == X. A connective root is now supported (Sprint 14).
    inp = _input(evidence={"kyc": True})
    expr = CRLExpression(
        operator=CRLOperator.ALL, operands=[_pred(CRLOperator.EXISTS, FIELD_KYC)]
    )
    assert CRLPrimitiveEvaluator().evaluate(_rule(expr), inp).result is GRANTED


def test_malformed_numeric_literal_fails_clearly() -> None:
    inp = _input(metadata={"age": "21"})
    expr = _pred(
        CRLOperator.GREATER_THAN_OR_EQUAL,
        _meta("age"),
        _lit(CRLValueType.INTEGER, "not-a-number"),
    )
    with pytest.raises(CRLEvaluationError) as exc:
        CRLPrimitiveEvaluator().evaluate(_rule(expr), inp)
    assert exc.value.code == "malformed_rule"


def test_unsupported_crl_version_is_rejected() -> None:
    inp = _input(evidence={"kyc": True})
    expr = _pred(CRLOperator.EXISTS, FIELD_KYC)
    with pytest.raises(CRLEvaluationError) as exc:
        CRLPrimitiveEvaluator().evaluate(_rule(expr, crl_version="2"), inp)
    assert exc.value.code == "unsupported_crl_version"


def test_error_carries_structured_detail() -> None:
    # A field-to-field ordering operand remains unsupported (Sprint 13).
    inp = _input(metadata={"a": "1", "b": "2"})
    expr = _pred(CRLOperator.LESS_THAN, _meta("a"), CRLFieldReference(_meta("b")))
    try:
        CRLPrimitiveEvaluator().evaluate(_rule(expr), inp)
    except CRLEvaluationError as exc:
        assert exc.detail.code == "unsupported"
        assert exc.detail.message
    else:  # pragma: no cover
        pytest.fail("expected CRLEvaluationError")


# ---------------------------------------------------------------------------
# Composition — RFC-0005 §16 (UNKNOWN absorbing), vectors T17-T24
# ---------------------------------------------------------------------------

# Reusable child predicates over an input with metadata {"t": "1"} (no "u" key):
#   P_TRUE evaluates granted, P_FALSE not_granted, P_UNKNOWN indeterminate.
P_TRUE = _pred(CRLOperator.EQUALS, _meta("t"), _lit(CRLValueType.STRING, "1"))
P_FALSE = _pred(CRLOperator.EQUALS, _meta("t"), _lit(CRLValueType.STRING, "2"))
P_UNKNOWN = _pred(CRLOperator.EQUALS, _meta("u"), _lit(CRLValueType.STRING, "1"))


def _all(*children: CRLExpression) -> CRLExpression:
    return CRLExpression(operator=CRLOperator.ALL, operands=list(children))


def _any(*children: CRLExpression) -> CRLExpression:
    return CRLExpression(operator=CRLOperator.ANY, operands=list(children))


def _not(child: CRLExpression) -> CRLExpression:
    return CRLExpression(operator=CRLOperator.NOT, operand=child)


def _cinput() -> Any:
    return _input(metadata={"t": "1"})


def test_all_granted_when_all_children_granted() -> None:  # T19
    assert _eval(_all(P_TRUE, P_TRUE), _cinput()) is GRANTED


def test_all_not_granted_when_a_child_not_granted_and_none_indeterminate() -> (
    None
):  # T20
    assert _eval(_all(P_TRUE, P_FALSE), _cinput()) is NOT_GRANTED


def test_all_indeterminate_when_any_child_indeterminate() -> None:  # T21
    assert _eval(_all(P_FALSE, P_UNKNOWN), _cinput()) is INDETERMINATE


def test_all_indeterminate_dominates_even_over_granted() -> None:
    assert _eval(_all(P_TRUE, P_UNKNOWN), _cinput()) is INDETERMINATE


def test_any_granted_when_a_child_granted_and_none_indeterminate() -> None:  # T22
    assert _eval(_any(P_FALSE, P_TRUE), _cinput()) is GRANTED


def test_any_not_granted_when_all_children_not_granted() -> None:  # T23
    assert _eval(_any(P_FALSE, P_FALSE), _cinput()) is NOT_GRANTED


def test_any_indeterminate_when_no_grant_and_a_child_indeterminate() -> None:
    assert _eval(_any(P_FALSE, P_UNKNOWN), _cinput()) is INDETERMINATE


def test_any_unknown_absorbing_even_with_a_granted_child() -> None:  # T24
    # RFC-0005 §16 / vector T24: any(TRUE, UNKNOWN) = UNKNOWN. UNKNOWN is
    # absorbing — a determinate operand never overrides it. This is the RFC's
    # deliberate departure from classical Kleene OR, and matches the brief's own
    # dominance principle (indeterminate dominates not_granted dominates granted).
    assert _eval(_any(P_TRUE, P_UNKNOWN), _cinput()) is INDETERMINATE


def test_not_granted_becomes_not_granted() -> None:  # T17
    assert _eval(_not(P_TRUE), _cinput()) is NOT_GRANTED


def test_not_not_granted_becomes_granted() -> None:
    assert _eval(_not(P_FALSE), _cinput()) is GRANTED


def test_not_indeterminate_stays_indeterminate() -> None:  # T18
    assert _eval(_not(P_UNKNOWN), _cinput()) is INDETERMINATE


def test_nested_composition_granted() -> None:
    # all(TRUE, any(FALSE, TRUE)) = all(TRUE, TRUE) = granted.
    assert _eval(_all(P_TRUE, _any(P_FALSE, P_TRUE)), _cinput()) is GRANTED


def test_nested_composition_not_granted() -> None:
    # all(TRUE, not(TRUE)) = all(TRUE, FALSE) = not_granted.
    assert _eval(_all(P_TRUE, _not(P_TRUE)), _cinput()) is NOT_GRANTED


def test_nested_composition_indeterminate_dominates() -> None:
    # any(FALSE, not(UNKNOWN)) = any(FALSE, UNKNOWN) = indeterminate.
    assert _eval(_any(P_FALSE, _not(P_UNKNOWN)), _cinput()) is INDETERMINATE


def test_malformed_all_shape_fails_clearly() -> None:
    # The model rejects an empty operand list at construction; the evaluator's
    # own structural check is a defensive backstop (forced here past the model).
    expr = _all(P_TRUE)
    object.__setattr__(expr, "operands", ())
    with pytest.raises(CRLEvaluationError) as exc:
        CRLPrimitiveEvaluator().evaluate(_rule(expr), _cinput())
    assert exc.value.code == "malformed_rule"


def test_malformed_any_shape_fails_clearly() -> None:
    expr = _any(P_TRUE)
    object.__setattr__(expr, "operands", ())
    with pytest.raises(CRLEvaluationError) as exc:
        CRLPrimitiveEvaluator().evaluate(_rule(expr), _cinput())
    assert exc.value.code == "malformed_rule"


def test_malformed_not_shape_fails_clearly() -> None:
    expr = _not(P_TRUE)
    object.__setattr__(expr, "operand", None)
    with pytest.raises(CRLEvaluationError) as exc:
        CRLPrimitiveEvaluator().evaluate(_rule(expr), _cinput())
    assert exc.value.code == "malformed_rule"


def test_model_rejects_malformed_composition_at_construction() -> None:
    # Malformed composition also fails clearly at the model layer (Sprint 9).
    with pytest.raises(ValueError):
        CRLExpression(operator=CRLOperator.ALL, operands=[])
    with pytest.raises(ValueError):
        CRLExpression(operator=CRLOperator.NOT)


def test_composition_does_not_mutate_rule_or_input() -> None:
    inp = _cinput()
    rule = _rule(_all(P_TRUE, _not(P_UNKNOWN)))
    rule_before = rule.to_dict()
    input_before = inp.to_dict()
    CRLPrimitiveEvaluator().evaluate(rule, inp)
    assert rule.to_dict() == rule_before
    assert inp.to_dict() == input_before


# ---------------------------------------------------------------------------
# Closed input only; purity; no mutation
# ---------------------------------------------------------------------------


def test_evaluator_reads_only_the_closed_input() -> None:
    # An RFC-0005-illustrative path outside the nact/context namespaces does not
    # resolve → missing → indeterminate (the evaluator reads only the closed input).
    inp = _input(metadata={"age": "21"})
    expr = _pred(
        CRLOperator.GREATER_THAN_OR_EQUAL,
        "action.subject.age",
        _lit(CRLValueType.INTEGER, "18"),
    )
    assert _eval(expr, inp) is INDETERMINATE


def test_does_not_mutate_rule() -> None:
    inp = _input(metadata={"age": "21"})
    rule = _rule(
        _pred(
            CRLOperator.GREATER_THAN_OR_EQUAL,
            _meta("age"),
            _lit(CRLValueType.INTEGER, "18"),
        )
    )
    before = rule.to_dict()
    CRLPrimitiveEvaluator().evaluate(rule, inp)
    assert rule.to_dict() == before


def test_does_not_mutate_input() -> None:
    inp = _input(metadata={"age": "21"})
    before = inp.to_dict()
    CRLPrimitiveEvaluator().evaluate(
        _rule(_pred(CRLOperator.EXISTS, _meta("age"))), inp
    )
    assert inp.to_dict() == before


def test_evaluation_is_deterministic() -> None:
    inp = _input(metadata={"age": "21"})
    rule = _rule(
        _pred(
            CRLOperator.GREATER_THAN_OR_EQUAL,
            _meta("age"),
            _lit(CRLValueType.INTEGER, "18"),
        )
    )
    r1 = CRLPrimitiveEvaluator().evaluate(rule, inp)
    r2 = CRLPrimitiveEvaluator().evaluate(rule, inp)
    assert r1 == r2


def test_result_has_no_timestamp() -> None:
    # Evaluation reads no clock (RFC-0005 §18): the result carries no timestamp.
    inp = _input(evidence={"kyc": True})
    result = CRLPrimitiveEvaluator().evaluate(
        _rule(_pred(CRLOperator.EXISTS, FIELD_KYC)), inp
    )
    assert not hasattr(result, "created_at")


# ---------------------------------------------------------------------------
# Result structure
# ---------------------------------------------------------------------------


def test_result_structure_and_serialization() -> None:
    inp = _input(evidence={"kyc": True})
    result = CRLPrimitiveEvaluator().evaluate(
        _rule(_pred(CRLOperator.EXISTS, FIELD_KYC)), inp
    )
    assert isinstance(result, CRLEvaluationResult)
    assert result.result is GRANTED
    assert result.rule_id == "r-1"
    assert result.rule_version == "3"
    assert result.trace_id == "req-1"
    data = result.to_dict()
    assert data == {
        "result": "granted",
        "rule_id": "r-1",
        "rule_version": "3",
        "trace_id": "req-1",
    }


def test_indeterminate_result_records_a_reason() -> None:
    inp = _input(metadata={})
    result = CRLPrimitiveEvaluator().evaluate(
        _rule(
            _pred(CRLOperator.EQUALS, _meta("region"), _lit(CRLValueType.STRING, "EU"))
        ),
        inp,
    )
    assert result.result is INDETERMINATE
    assert result.reason is not None
    assert "missing" in result.reason


# ---------------------------------------------------------------------------
# Boundaries: single rule only, no decisioning
# ---------------------------------------------------------------------------


def test_evaluate_rejects_a_rule_set() -> None:
    # The evaluator evaluates one rule, never a rule set.
    inp = _input()
    with pytest.raises(TypeError, match="rule must be a CRLRule"):
        CRLPrimitiveEvaluator().evaluate(CRLRuleSet(), inp)  # type: ignore[arg-type]


def test_evaluate_rejects_non_input() -> None:
    rule = _rule(_pred(CRLOperator.EXISTS, FIELD_KYC))
    with pytest.raises(TypeError, match="must be a ConstitutionalEvaluationInput"):
        CRLPrimitiveEvaluator().evaluate(rule, {"nact": {}, "context": {}})  # type: ignore[arg-type]


FORBIDDEN_METHOD_NAMES = {
    "verify",
    "enforce",
    "score",
    "escalate",
    "allow",
    "deny",
    "grant",
    "decide",
    "compile",
    "evaluate_set",
    "evaluate_constitution",
}


def test_evaluator_exposes_only_evaluate() -> None:
    public_callables = {
        name
        for name in dir(CRLPrimitiveEvaluator)
        if not name.startswith("_") and callable(getattr(CRLPrimitiveEvaluator, name))
    }
    assert public_callables == {"evaluate"}
    assert public_callables.isdisjoint(FORBIDDEN_METHOD_NAMES)


def test_result_holds_no_decision_fields() -> None:
    inp = _input(evidence={"kyc": True})
    result = CRLPrimitiveEvaluator().evaluate(
        _rule(_pred(CRLOperator.EXISTS, FIELD_KYC)), inp
    )
    for attr in ("decision", "allow", "deny", "score", "mu", "xi", "verdict"):
        assert not hasattr(result, attr)


def test_only_three_result_states_exist() -> None:
    # The evaluator can only ever return one of the three RFC-0005 states.
    inp = _input(metadata={"age": "21"}, evidence={"kyc": True})
    seen = {
        _eval(_pred(CRLOperator.EXISTS, FIELD_KYC), inp),
        _eval(_pred(CRLOperator.EXISTS, _meta("nope")), inp),
        _eval(
            _pred(CRLOperator.EQUALS, _meta("age"), _lit(CRLValueType.BOOLEAN, True)),
            inp,
        ),
    }
    assert seen <= {GRANTED, NOT_GRANTED, INDETERMINATE}
