"""Tests for Constitution predicate evaluation (Sprint 70).

The evaluator binds a `ConstitutionConstraint` or `ConstitutionBoundary` rule through
the Sprint 69 binder and evaluates it with the existing RFC-0005 CRL evaluator over a
closed RFC-0006 input, returning an immutable single-predicate outcome. Per CTO
Decision C1 / RFC-0003 §3.4 a `ConstitutionRequirement` is rejected
(`unsupported_rule_kind`) before any binding: it carries no CRL rule.
"""

from __future__ import annotations

import dataclasses
import json
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import pytest

import intentics.runtime._internal.constitution_predicate_evaluation as module
from intentics.runtime import (
    ConstitutionalEvaluationInput,
    ConstitutionBoundary,
    ConstitutionConstraint,
    ConstitutionPredicateEvaluationError,
    ConstitutionPredicateEvaluationOutcome,
    ConstitutionPredicateEvaluator,
    ConstitutionPredicateKind,
    ConstitutionRequirement,
    ConstitutionWeight,
    CRLResultLabel,
)


def _rule(expression: dict[str, object], *, crl_version: str = "1") -> str:
    return json.dumps(
        {
            "crl_version": crl_version,
            "rule_id": "r-1",
            "rule_version": "1",
            "expression": expression,
        }
    )


_EXISTS: dict[str, object] = {"op": "exists", "field": "nact.issuer"}
_EQ_OPEN: dict[str, object] = {
    "op": "equals",
    "field": "nact.action",
    "value": {"type": "string", "literal": "open"},
}
_COMPOSITION: dict[str, object] = {
    "op": "all",
    "operands": [
        {"op": "exists", "field": "nact.a"},
        {
            "op": "equals",
            "field": "nact.b",
            "value": {"type": "string", "literal": "x"},
        },
    ],
}


def _input(
    nact: dict[str, object] | None = None, context: dict[str, object] | None = None
) -> ConstitutionalEvaluationInput:
    return ConstitutionalEvaluationInput(
        nact=nact if nact is not None else {},
        context=context if context is not None else {},
        request_identifier="req-1",
        trace_id="trace-1",
        created_at=datetime(2026, 7, 12, tzinfo=timezone.utc),
    )


def _evaluator() -> ConstitutionPredicateEvaluator:
    return ConstitutionPredicateEvaluator()


def _swap(obj: object, name: str, value: object) -> None:
    """Replace a private collaborator with a test spy (dynamic name; no B010)."""
    setattr(obj, name, value)


_W1 = ConstitutionWeight(1)


def _constraint(
    rule: str,
    *,
    identifier: str = "c1",
    weight: ConstitutionWeight = _W1,
) -> ConstitutionConstraint:
    return ConstitutionConstraint(identifier=identifier, rule=rule, weight=weight)


def _boundary(
    rule: str,
    *,
    identifier: str = "b1",
    weight: ConstitutionWeight = _W1,
) -> ConstitutionBoundary:
    return ConstitutionBoundary(identifier=identifier, rule=rule, weight=weight)


# ---------------------------------------------------------------------------
# Constraint evaluation
# ---------------------------------------------------------------------------


def test_constraint_positive_outcome_is_granted() -> None:
    outcome = _evaluator().evaluate(
        _constraint(_rule(_EXISTS)), _input({"issuer": "k"})
    )
    assert outcome.kind is ConstitutionPredicateKind.CONSTRAINT
    assert outcome.result is CRLResultLabel.GRANTED
    assert outcome.error is None
    assert outcome.evaluated is True


def test_constraint_negative_outcome_is_not_granted() -> None:
    outcome = _evaluator().evaluate(
        _constraint(_rule(_EQ_OPEN)), _input({"action": "close"})
    )
    assert outcome.result is CRLResultLabel.NOT_GRANTED


def test_constraint_missing_fact_is_indeterminate_with_reason() -> None:
    outcome = _evaluator().evaluate(_constraint(_rule(_EQ_OPEN)), _input({}))
    assert outcome.result is CRLResultLabel.INDETERMINATE
    assert outcome.reason is not None


def test_constraint_composition_rule_evaluates() -> None:
    outcome = _evaluator().evaluate(
        _constraint(_rule(_COMPOSITION)), _input({"a": 1, "b": "x"})
    )
    assert outcome.result is CRLResultLabel.GRANTED


def test_constraint_malformed_rule_is_binding_failure() -> None:
    outcome = _evaluator().evaluate(_constraint("{not json"), _input())
    assert outcome.result is None
    assert outcome.error is not None
    assert outcome.error.code == "rule_binding_failed"
    assert outcome.error.details.get("cause") == "malformed_rule_json"


def test_constraint_unsupported_crl_rule_is_binding_failure() -> None:
    outcome = _evaluator().evaluate(
        _constraint(_rule({"op": "nope", "field": "x"})), _input()
    )
    assert outcome.error is not None
    assert outcome.error.code == "rule_binding_failed"
    assert outcome.error.details.get("cause") == "invalid_crl_rule"


def test_constraint_bad_crl_version_is_crl_evaluation_failure() -> None:
    # Binds fine (the binder does not check version) but the evaluator rejects it.
    outcome = _evaluator().evaluate(
        _constraint(_rule(_EXISTS, crl_version="2")), _input({"issuer": "k"})
    )
    assert outcome.error is not None
    assert outcome.error.code == "crl_evaluation_failed"
    assert outcome.error.details.get("cause") == "unsupported_crl_version"


def test_constraint_evaluation_does_not_mutate_inputs() -> None:
    constraint = _constraint(_rule(_EXISTS))
    evaluation_input = _input({"issuer": "k"})
    before_c = constraint.to_dict()
    before_i = evaluation_input.to_dict()
    _evaluator().evaluate(constraint, evaluation_input)
    assert constraint.to_dict() == before_c
    assert evaluation_input.to_dict() == before_i


def test_constraint_evaluation_is_deterministic() -> None:
    constraint = _constraint(_rule(_EQ_OPEN))
    evaluation_input = _input({"action": "open"})
    first = _evaluator().evaluate(constraint, evaluation_input)
    second = _evaluator().evaluate(constraint, evaluation_input)
    assert first == second


# ---------------------------------------------------------------------------
# Boundary evaluation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "rule,nact,expected",
    [
        (_rule(_EXISTS), {"issuer": "k"}, CRLResultLabel.GRANTED),
        (_rule(_EQ_OPEN), {"action": "close"}, CRLResultLabel.NOT_GRANTED),
        (_rule(_EQ_OPEN), {}, CRLResultLabel.INDETERMINATE),
    ],
)
def test_boundary_primitive_outcomes(
    rule: str, nact: dict[str, object], expected: CRLResultLabel
) -> None:
    outcome = _evaluator().evaluate(_boundary(rule), _input(nact))
    assert outcome.kind is ConstitutionPredicateKind.BOUNDARY
    assert outcome.result is expected


def test_boundary_composition_rule_evaluates() -> None:
    outcome = _evaluator().evaluate(
        _boundary(_rule(_COMPOSITION)), _input({"a": 1, "b": "x"})
    )
    assert outcome.result is CRLResultLabel.GRANTED


def test_boundary_malformed_rule_is_binding_failure() -> None:
    outcome = _evaluator().evaluate(_boundary("   "), _input())
    assert outcome.error is not None
    assert outcome.error.code == "rule_binding_failed"


def test_boundary_identity_is_preserved() -> None:
    outcome = _evaluator().evaluate(
        _boundary(_rule(_EXISTS), identifier="cap-1"), _input({"issuer": "k"})
    )
    assert outcome.kind is ConstitutionPredicateKind.BOUNDARY
    assert outcome.identifier == "cap-1"


def test_boundary_evaluation_does_not_mutate_inputs() -> None:
    boundary = _boundary(_rule(_EXISTS))
    evaluation_input = _input({"issuer": "k"})
    before = boundary.to_dict()
    _evaluator().evaluate(boundary, evaluation_input)
    assert boundary.to_dict() == before


def test_boundary_evaluation_is_deterministic() -> None:
    boundary = _boundary(_rule(_EXISTS))
    evaluation_input = _input({"issuer": "k"})
    assert _evaluator().evaluate(boundary, evaluation_input) == _evaluator().evaluate(
        boundary, evaluation_input
    )


# ---------------------------------------------------------------------------
# Requirement rejection (replaces the impossible requirement-evaluation block)
# ---------------------------------------------------------------------------


def test_requirement_is_rejected_with_unsupported_rule_kind() -> None:
    with pytest.raises(ConstitutionPredicateEvaluationError) as exc:
        _evaluator().evaluate(ConstitutionRequirement(evidence_type="kyc"), _input())  # type: ignore[arg-type]
    assert exc.value.code == "unsupported_rule_kind"


def test_requirement_rejection_is_deterministic() -> None:
    requirement = ConstitutionRequirement(evidence_type="kyc")
    codes = []
    for _ in range(3):
        with pytest.raises(ConstitutionPredicateEvaluationError) as exc:
            _evaluator().evaluate(requirement, _input())  # type: ignore[arg-type]
        codes.append(exc.value.code)
    assert codes == ["unsupported_rule_kind"] * 3


def test_requirement_rejection_never_calls_binder_or_crl_evaluator() -> None:
    evaluator = _evaluator()
    binder_spy = mock.MagicMock(wraps=evaluator._binder)
    crl_spy = mock.MagicMock(wraps=evaluator._evaluator)
    _swap(evaluator, "_binder", binder_spy)
    _swap(evaluator, "_evaluator", crl_spy)
    with pytest.raises(ConstitutionPredicateEvaluationError):
        evaluator.evaluate(ConstitutionRequirement(evidence_type="kyc"), _input())  # type: ignore[arg-type]
    binder_spy.bind.assert_not_called()
    crl_spy.evaluate.assert_not_called()


def test_requirement_has_no_rule_field_and_is_unchanged() -> None:
    requirement = ConstitutionRequirement(evidence_type="kyc")
    before = requirement.to_dict()
    assert not hasattr(requirement, "rule")
    assert "rule" not in {f.name for f in dataclasses.fields(ConstitutionRequirement)}
    with pytest.raises(ConstitutionPredicateEvaluationError):
        _evaluator().evaluate(requirement, _input())  # type: ignore[arg-type]
    assert requirement.to_dict() == before


def test_predicate_kind_is_a_closed_two_member_vocabulary() -> None:
    assert {k.value for k in ConstitutionPredicateKind} == {"constraint", "boundary"}


def test_arbitrary_object_is_rejected_with_unsupported_rule_kind() -> None:
    with pytest.raises(ConstitutionPredicateEvaluationError) as exc:
        _evaluator().evaluate(object(), _input())  # type: ignore[arg-type]
    assert exc.value.code == "unsupported_rule_kind"


def test_invalid_evaluation_input_is_rejected() -> None:
    with pytest.raises(ConstitutionPredicateEvaluationError) as exc:
        _evaluator().evaluate(_constraint(_rule(_EXISTS)), object())  # type: ignore[arg-type]
    assert exc.value.code == "invalid_evaluation_input"


# ---------------------------------------------------------------------------
# Binding integration (Sprint 69 binder is the sole binding path)
# ---------------------------------------------------------------------------


def test_binder_is_reused_and_receives_the_rule_string() -> None:
    evaluator = _evaluator()
    binder_spy = mock.MagicMock(wraps=evaluator._binder)
    _swap(evaluator, "_binder", binder_spy)
    rule = _rule(_EXISTS)
    evaluator.evaluate(_constraint(rule), _input({"issuer": "k"}))
    binder_spy.bind.assert_called_once_with(rule)


def test_module_has_no_independent_json_parsing_path() -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
    assert "import json" not in source
    assert "json.loads" not in source
    assert "ConstitutionRuleBinder" in source  # the Sprint 69 binder is the only path


def test_duplicate_key_rejection_flows_through_binding() -> None:
    rule = (
        '{"crl_version": "1", "rule_id": "r-1", "rule_id": "dup",'
        ' "rule_version": "1", "expression": {"op": "exists", "field": "nact.x"}}'
    )
    outcome = _evaluator().evaluate(_constraint(rule), _input())
    assert outcome.error is not None
    assert outcome.error.details.get("cause") == "duplicate_json_key"


def test_unknown_discriminator_fails_closed_through_binding() -> None:
    outcome = _evaluator().evaluate(
        _constraint(_rule({"op": "definitely_not_an_op", "field": "x"})), _input()
    )
    assert outcome.error is not None
    assert outcome.error.details.get("cause") == "invalid_crl_rule"


def test_binding_failure_never_reaches_the_crl_evaluator() -> None:
    evaluator = _evaluator()
    crl_spy = mock.MagicMock(wraps=evaluator._evaluator)
    _swap(evaluator, "_evaluator", crl_spy)
    outcome = evaluator.evaluate(_constraint("{bad json"), _input())
    assert outcome.error is not None
    assert outcome.error.code == "rule_binding_failed"
    crl_spy.evaluate.assert_not_called()


def test_valid_rule_reaches_the_crl_evaluator_exactly_once() -> None:
    evaluator = _evaluator()
    crl_spy = mock.MagicMock(wraps=evaluator._evaluator)
    _swap(evaluator, "_evaluator", crl_spy)
    evaluator.evaluate(_constraint(_rule(_EXISTS)), _input({"issuer": "k"}))
    assert crl_spy.evaluate.call_count == 1


# ---------------------------------------------------------------------------
# CRL evaluation reuse
# ---------------------------------------------------------------------------


def test_outcome_matches_direct_crl_evaluation() -> None:
    from intentics.runtime._internal.constitution_rule_binding import (
        ConstitutionRuleBinder,
    )
    from intentics.runtime._internal.evaluator import CRLPrimitiveEvaluator

    rule = _rule(_EQ_OPEN)
    evaluation_input = _input({"action": "open"})
    direct = CRLPrimitiveEvaluator().evaluate(
        ConstitutionRuleBinder().bind(rule), evaluation_input
    )
    outcome = _evaluator().evaluate(_constraint(rule), evaluation_input)
    assert outcome.result is direct.result
    assert outcome.reason == (
        direct.reason if direct.result.value != "granted" else None
    )


def test_indeterminate_from_unknown_root_is_preserved() -> None:
    outcome = _evaluator().evaluate(
        _constraint(_rule({"op": "exists", "field": "nowhere.x"})), _input()
    )
    # An unresolved root is missing -> exists is False (presence is total, not UNKNOWN).
    assert outcome.result is CRLResultLabel.NOT_GRANTED


def test_context_namespace_is_resolvable() -> None:
    rule = _rule({"op": "exists", "field": "context.verification_time"})
    outcome = _evaluator().evaluate(
        _constraint(rule), _input(context={"verification_time": "2026-07-12T00:00:00Z"})
    )
    assert outcome.result is CRLResultLabel.GRANTED


# ---------------------------------------------------------------------------
# Weight isolation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "weight",
    [ConstitutionWeight(1, 1), ConstitutionWeight(0, 1), ConstitutionWeight(7, 2)],
)
def test_weight_does_not_affect_result(weight: ConstitutionWeight) -> None:
    outcome = _evaluator().evaluate(
        _constraint(_rule(_EXISTS), weight=weight), _input({"issuer": "k"})
    )
    assert outcome.result is CRLResultLabel.GRANTED
    assert outcome.weight == weight


def test_differing_weights_yield_equal_crl_results() -> None:
    ev = _evaluator()
    evaluation_input = _input({"action": "open"})
    a = ev.evaluate(
        _constraint(_rule(_EQ_OPEN), weight=ConstitutionWeight(1)), evaluation_input
    )
    b = ev.evaluate(
        _constraint(_rule(_EQ_OPEN), weight=ConstitutionWeight(99)), evaluation_input
    )
    assert a.result is b.result
    assert a.reason == b.reason


def test_outcome_carries_no_score_fields() -> None:
    outcome = _evaluator().evaluate(
        _constraint(_rule(_EXISTS)), _input({"issuer": "k"})
    )
    keys = set(outcome.to_dict())
    for forbidden in ("mu", "xi", "μ", "ξ", "score"):
        assert forbidden not in keys
        assert not hasattr(outcome, forbidden)


# ---------------------------------------------------------------------------
# Result semantics
# ---------------------------------------------------------------------------


def test_outcome_preserves_kind_and_identifier() -> None:
    c = _evaluator().evaluate(
        _constraint(_rule(_EXISTS), identifier="con-9"), _input({"issuer": "k"})
    )
    b = _evaluator().evaluate(
        _boundary(_rule(_EXISTS), identifier="bnd-9"), _input({"issuer": "k"})
    )
    assert (c.kind, c.identifier) == (ConstitutionPredicateKind.CONSTRAINT, "con-9")
    assert (b.kind, b.identifier) == (ConstitutionPredicateKind.BOUNDARY, "bnd-9")


def test_to_dict_is_deterministic_and_serializes_success_and_failure() -> None:
    ok = _evaluator().evaluate(_constraint(_rule(_EXISTS)), _input({"issuer": "k"}))
    assert ok.to_dict() == {
        "kind": "constraint",
        "identifier": "c1",
        "weight": {"num": 1, "den": 1},
        "result": "granted",
    }
    bad = _evaluator().evaluate(_constraint("{bad"), _input())
    dumped = bad.to_dict()
    assert dumped["kind"] == "constraint"
    assert "result" not in dumped
    assert dumped["error"]["code"] == "rule_binding_failed"


def test_outcome_has_no_aggregate_or_verdict_surface() -> None:
    outcome = _evaluator().evaluate(
        _constraint(_rule(_EXISTS)), _input({"issuer": "k"})
    )
    for forbidden in (
        "constitution_status",
        "verdict",
        "legitimacy",
        "authorized",
        "satisfied",
    ):
        assert not hasattr(outcome, forbidden)


def test_exactly_one_of_result_or_error_is_enforced() -> None:
    from intentics.runtime import RuntimeErrorDetail

    # Both set -> rejected.
    with pytest.raises(ValueError):
        ConstitutionPredicateEvaluationOutcome(
            kind=ConstitutionPredicateKind.CONSTRAINT,
            identifier="c1",
            weight=ConstitutionWeight(1, 1),
            result=CRLResultLabel.GRANTED,
            error=RuntimeErrorDetail(code="x", message="y"),
        )
    # Neither set -> rejected.
    with pytest.raises(ValueError):
        ConstitutionPredicateEvaluationOutcome(
            kind=ConstitutionPredicateKind.CONSTRAINT,
            identifier="c1",
            weight=ConstitutionWeight(1, 1),
        )


# ---------------------------------------------------------------------------
# Security boundaries
# ---------------------------------------------------------------------------


def test_module_contains_no_dynamic_execution_surface() -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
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


def test_module_introduces_no_verifier_or_scoring_surface() -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
    for forbidden in (
        "LegitimacyContext",
        "VerificationResult",
        "VerificationInput",
        "Verifier",
        "def mu",
        "def xi",
    ):
        assert forbidden not in source


def test_evaluator_exposes_no_execution_surface() -> None:
    evaluator = _evaluator()
    for forbidden in ("authorize", "execute", "score", "verify", "decide", "aggregate"):
        assert not hasattr(evaluator, forbidden)
