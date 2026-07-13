"""Tests for the CRL rule set evaluator (Sprint 15).

Everything here consumes the evaluator through the **public** Runtime API
(``intentics.runtime``). The tests prove the Sprint 15 doctrine: a rule set is
evaluated as a *collection* of independent rules — each rule keeps its own
RFC-0005 verdict or its own structured error (collect-all-errors), outcomes
preserve insertion order, a malformed/unsupported rule is never converted into a
verdict, evaluation is pure, and nothing is aggregated into a decision.
"""

from __future__ import annotations

from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalRequest,
    CRLEvaluationResult,
    CRLExpression,
    CRLLiteral,
    CRLOperator,
    CRLPrimitiveEvaluator,
    CRLResultLabel,
    CRLRule,
    CRLRuleEvaluationOutcome,
    CRLRuleSet,
    CRLRuleSetEvaluationResult,
    CRLRuleSetEvaluator,
    CRLValueType,
    EvaluationInputProjector,
    RuntimeErrorDetail,
)

GRANTED = CRLResultLabel.GRANTED
NOT_GRANTED = CRLResultLabel.NOT_GRANTED
INDETERMINATE = CRLResultLabel.INDETERMINATE


def _meta(key: str) -> str:
    return f"nact.action_specification.metadata.{key}"


def _input(metadata: dict[str, str] | None = None) -> Any:
    request = ConstitutionalRequest(
        identifier="req-1",
        actor=ConstitutionalActor(identifier="alice"),
        action=ConstitutionalAction(identifier="act"),
        context=ConstitutionalContext(identifier="ctx"),
        metadata=metadata or {},
    )
    return EvaluationInputProjector().project(request)


def _pred(op: CRLOperator, field: str, value: Any = None) -> CRLExpression:
    return CRLExpression(operator=op, field=field, value=value)


def _lit(value_type: CRLValueType, value: Any) -> CRLLiteral:
    return CRLLiteral(value_type, value)


def _rule(
    rule_id: str,
    expression: CRLExpression,
    *,
    rule_version: str = "1",
    crl_version: str = "1",
) -> CRLRule:
    return CRLRule(
        crl_version=crl_version,
        rule_id=rule_id,
        rule_version=rule_version,
        expression=expression,
    )


# Rule builders that yield each RFC-0005 verdict against an input with a "region"
# metadata field, plus rules that fail at evaluation.
def _granted_rule(rule_id: str = "granted") -> CRLRule:
    return _rule(
        rule_id,
        _pred(CRLOperator.EQUALS, _meta("region"), _lit(CRLValueType.STRING, "EU")),
    )


def _not_granted_rule(rule_id: str = "not-granted") -> CRLRule:
    return _rule(
        rule_id,
        _pred(CRLOperator.EQUALS, _meta("region"), _lit(CRLValueType.STRING, "US")),
    )


def _indeterminate_rule(rule_id: str = "indeterminate") -> CRLRule:
    return _rule(
        rule_id,
        _pred(CRLOperator.EQUALS, _meta("absent"), _lit(CRLValueType.STRING, "x")),
    )


def _malformed_rule(rule_id: str = "malformed") -> CRLRule:
    # A numeric literal that is not a valid number → malformed_rule at evaluation.
    # The field ("region") must be present so evaluation reaches the bad literal
    # rather than short-circuiting on a missing field (Sprint 13 semantics).
    return _rule(
        rule_id,
        _pred(
            CRLOperator.GREATER_THAN_OR_EQUAL,
            _meta("region"),
            _lit(CRLValueType.INTEGER, "NaN?"),
        ),
    )


def _unsupported_version_rule(rule_id: str = "bad-version") -> CRLRule:
    return _rule(rule_id, _pred(CRLOperator.EXISTS, _meta("region")), crl_version="2")


def _eu_input() -> Any:
    return _input(metadata={"region": "EU"})


# ---------------------------------------------------------------------------
# Shape, ordering, and the three verdicts
# ---------------------------------------------------------------------------


def test_empty_set_yields_empty_outcomes() -> None:
    result = CRLRuleSetEvaluator().evaluate(CRLRuleSet(), _eu_input())
    assert isinstance(result, CRLRuleSetEvaluationResult)
    assert result.outcomes == ()
    assert len(result) == 0
    assert result.trace_id == "req-1"


def test_single_rule_set() -> None:
    rule_set = CRLRuleSet([_granted_rule()])
    result = CRLRuleSetEvaluator().evaluate(rule_set, _eu_input())
    assert len(result.outcomes) == 1
    outcome = result.outcomes[0]
    assert outcome.succeeded
    assert outcome.rule_id == "granted"
    assert outcome.result is not None and outcome.result.result is GRANTED


def test_multiple_rules_preserve_each_verdict() -> None:
    rule_set = CRLRuleSet([_granted_rule(), _not_granted_rule(), _indeterminate_rule()])
    result = CRLRuleSetEvaluator().evaluate(rule_set, _eu_input())
    verdicts = [o.result.result for o in result.outcomes if o.result is not None]
    assert verdicts == [GRANTED, NOT_GRANTED, INDETERMINATE]


def test_outcomes_follow_insertion_order() -> None:
    rule_set = CRLRuleSet(
        [_rule(f"r{i}", _pred(CRLOperator.EXISTS, _meta("region"))) for i in range(5)]
    )
    result = CRLRuleSetEvaluator().evaluate(rule_set, _eu_input())
    assert [o.rule_id for o in result.outcomes] == ["r0", "r1", "r2", "r3", "r4"]
    # Ordering matches the rule set's own listing order.
    assert [o.rule_id for o in result.outcomes] == list(rule_set.identifiers())


# ---------------------------------------------------------------------------
# Collect-all-errors; errors are not verdicts
# ---------------------------------------------------------------------------


def test_malformed_rule_is_captured_as_error_not_verdict() -> None:
    rule_set = CRLRuleSet([_malformed_rule()])
    result = CRLRuleSetEvaluator().evaluate(rule_set, _eu_input())
    outcome = result.outcomes[0]
    assert not outcome.succeeded
    assert outcome.result is None
    assert isinstance(outcome.error, RuntimeErrorDetail)
    assert outcome.error.code == "malformed_rule"


def test_unsupported_version_rule_is_captured_as_error() -> None:
    rule_set = CRLRuleSet([_unsupported_version_rule()])
    result = CRLRuleSetEvaluator().evaluate(rule_set, _eu_input())
    outcome = result.outcomes[0]
    assert outcome.result is None
    assert outcome.error is not None
    assert outcome.error.code == "unsupported_crl_version"


def test_error_is_never_converted_to_indeterminate() -> None:
    rule_set = CRLRuleSet([_malformed_rule()])
    result = CRLRuleSetEvaluator().evaluate(rule_set, _eu_input())
    outcome = result.outcomes[0]
    # An error outcome carries no verdict at all — not indeterminate.
    assert outcome.result is None
    assert outcome.error is not None


def test_collect_all_errors_continues_past_a_bad_rule() -> None:
    rule_set = CRLRuleSet(
        [
            _granted_rule("a"),
            _malformed_rule("b"),
            _indeterminate_rule("c"),
            _unsupported_version_rule("d"),
            _not_granted_rule("e"),
        ]
    )
    result = CRLRuleSetEvaluator().evaluate(rule_set, _eu_input())
    assert [o.rule_id for o in result.outcomes] == ["a", "b", "c", "d", "e"]
    assert result.outcomes[0].result is not None
    assert result.outcomes[0].result.result is GRANTED
    assert result.outcomes[1].error is not None
    assert result.outcomes[2].result is not None
    assert result.outcomes[2].result.result is INDETERMINATE
    assert result.outcomes[3].error is not None
    assert result.outcomes[4].result is not None
    assert result.outcomes[4].result.result is NOT_GRANTED


# ---------------------------------------------------------------------------
# Uses the single-rule evaluator (Sprints 13-14) faithfully
# ---------------------------------------------------------------------------


def test_matches_single_rule_evaluator_result() -> None:
    inp = _eu_input()
    rule = _granted_rule()
    set_outcome = CRLRuleSetEvaluator().evaluate(CRLRuleSet([rule]), inp).outcomes[0]
    direct = CRLPrimitiveEvaluator().evaluate(rule, inp)
    # The rule-set outcome carries the very result the single-rule evaluator gives.
    assert set_outcome.result == direct
    assert isinstance(set_outcome.result, CRLEvaluationResult)


def test_type_mismatch_stays_indeterminate_through_the_set() -> None:
    # Sprint 13 semantics: numeric literal vs non-numeric field → indeterminate.
    inp = _input(metadata={"age": "not-a-number"})
    rule = _rule(
        "age-check",
        _pred(
            CRLOperator.GREATER_THAN_OR_EQUAL,
            _meta("age"),
            _lit(CRLValueType.INTEGER, "18"),
        ),
    )
    outcome = CRLRuleSetEvaluator().evaluate(CRLRuleSet([rule]), inp).outcomes[0]
    assert outcome.result is not None and outcome.result.result is INDETERMINATE


def test_sprint14_unknown_absorbing_composition_intact_through_the_set() -> None:
    # any(granted, indeterminate) = indeterminate (RFC-0005 §16, vector T24).
    inp = _eu_input()
    composed = CRLExpression(
        operator=CRLOperator.ANY,
        operands=[
            _pred(CRLOperator.EQUALS, _meta("region"), _lit(CRLValueType.STRING, "EU")),
            _pred(CRLOperator.EQUALS, _meta("absent"), _lit(CRLValueType.STRING, "x")),
        ],
    )
    rule = _rule("composed", composed)
    outcome = CRLRuleSetEvaluator().evaluate(CRLRuleSet([rule]), inp).outcomes[0]
    assert outcome.result is not None and outcome.result.result is INDETERMINATE


def test_result_trace_id_comes_from_the_closed_input() -> None:
    inp = _eu_input()
    result = CRLRuleSetEvaluator().evaluate(CRLRuleSet([_granted_rule()]), inp)
    assert result.trace_id == inp.trace_id


# ---------------------------------------------------------------------------
# Purity — no mutation of the set, the rules, or the input
# ---------------------------------------------------------------------------


def test_does_not_mutate_rule_set() -> None:
    rule_set = CRLRuleSet([_granted_rule(), _not_granted_rule()])
    ids_before = rule_set.identifiers()
    len_before = len(rule_set)
    CRLRuleSetEvaluator().evaluate(rule_set, _eu_input())
    assert rule_set.identifiers() == ids_before
    assert len(rule_set) == len_before


def test_does_not_mutate_rules() -> None:
    rule = _granted_rule()
    before = rule.to_dict()
    CRLRuleSetEvaluator().evaluate(CRLRuleSet([rule]), _eu_input())
    assert rule.to_dict() == before


def test_does_not_mutate_evaluation_input() -> None:
    inp = _eu_input()
    before = inp.to_dict()
    rule_set = CRLRuleSet([_granted_rule(), _malformed_rule(), _indeterminate_rule()])
    CRLRuleSetEvaluator().evaluate(rule_set, inp)
    assert inp.to_dict() == before


def test_evaluation_is_deterministic() -> None:
    rule_set = CRLRuleSet([_granted_rule(), _malformed_rule(), _indeterminate_rule()])
    inp = _eu_input()
    first = CRLRuleSetEvaluator().evaluate(rule_set, inp).to_dict()
    second = CRLRuleSetEvaluator().evaluate(rule_set, inp).to_dict()
    assert first == second


# ---------------------------------------------------------------------------
# Boundaries — collection only, no decision, no timestamp
# ---------------------------------------------------------------------------


def test_result_carries_no_timestamp() -> None:
    result = CRLRuleSetEvaluator().evaluate(CRLRuleSet([_granted_rule()]), _eu_input())
    assert not hasattr(result, "created_at")
    assert not hasattr(result, "timestamp")


def test_result_has_no_aggregate_or_decision_surface() -> None:
    result = CRLRuleSetEvaluator().evaluate(CRLRuleSet([_granted_rule()]), _eu_input())
    for forbidden in (
        "decision",
        "verdict",
        "allowed",
        "denied",
        "authorized",
        "score",
        "outcome",  # singular aggregate
        "summary",
    ):
        assert not hasattr(result, forbidden)


def test_evaluator_has_no_decision_or_enforcement_methods() -> None:
    evaluator = CRLRuleSetEvaluator()
    for forbidden in (
        "decide",
        "verify",
        "enforce",
        "score",
        "escalate",
        "allow",
        "deny",
        "authorize",
    ):
        assert not hasattr(evaluator, forbidden)


def test_rejects_non_rule_set() -> None:
    with pytest.raises(TypeError):
        CRLRuleSetEvaluator().evaluate([_granted_rule()], _eu_input())  # type: ignore[arg-type]


def test_rejects_non_evaluation_input() -> None:
    with pytest.raises(TypeError):
        CRLRuleSetEvaluator().evaluate(CRLRuleSet([_granted_rule()]), {"trace_id": "x"})  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Per-rule outcome invariants and serialization
# ---------------------------------------------------------------------------


def test_outcome_requires_exactly_one_of_result_or_error() -> None:
    with pytest.raises(ValueError):
        CRLRuleEvaluationOutcome(rule_id="r", rule_version="1")  # neither
    good = CRLPrimitiveEvaluator().evaluate(_granted_rule("r"), _eu_input())
    with pytest.raises(ValueError):
        CRLRuleEvaluationOutcome(
            rule_id="r",
            rule_version="1",
            result=good,
            error=RuntimeErrorDetail(code="x", message="y"),
        )  # both


def test_outcome_result_identity_must_match() -> None:
    good = CRLPrimitiveEvaluator().evaluate(_granted_rule("granted"), _eu_input())
    with pytest.raises(ValueError):
        CRLRuleEvaluationOutcome(rule_id="mismatch", rule_version="1", result=good)


def test_result_to_dict_round_trip_structure() -> None:
    rule_set = CRLRuleSet([_granted_rule("a"), _malformed_rule("b")])
    data = CRLRuleSetEvaluator().evaluate(rule_set, _eu_input()).to_dict()
    assert data["trace_id"] == "req-1"
    assert [o["rule_id"] for o in data["outcomes"]] == ["a", "b"]
    assert data["outcomes"][0]["result"]["result"] == "granted"
    assert data["outcomes"][0]["error"] is None
    assert data["outcomes"][1]["result"] is None
    assert data["outcomes"][1]["error"]["code"] == "malformed_rule"
