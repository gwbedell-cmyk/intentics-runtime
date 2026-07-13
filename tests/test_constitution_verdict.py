"""Tests for RFC-0003 §4.4 Constitution-wide verdict composition (Sprint 74b-1).

Two capabilities are covered:

* ``ConstitutionRequirementOutcome`` - the immutable requirement-outcome data model
  with the closed three-valued vocabulary *met* / *unmet* / *indeterminate*
  (RFC-0003 §3.4 / §4.3). No requirement is evaluated here; the model is a carrier.
* ``ConstitutionVerdictComposer`` - the pure fold of already-produced constraint,
  boundary, and requirement outcomes into a ``ConstitutionVerdict`` under the
  normative precedence *indeterminate ► not_granted ► granted* (RFC-0003 §4.4),
  including the vacuous grant for an empty referenced set and the deterministic
  responsible-component findings.

The composer evaluates nothing: every input outcome here is synthetic.
"""

from __future__ import annotations

import itertools
from pathlib import Path

import pytest

import intentics.runtime._internal.constitution_verdict as module
from intentics.runtime import (
    ConstitutionComponentKind,
    ConstitutionPredicateEvaluationOutcome,
    ConstitutionPredicateKind,
    ConstitutionRequirementOutcome,
    ConstitutionRequirementStatus,
    ConstitutionVerdict,
    ConstitutionVerdictComposer,
    ConstitutionVerdictCompositionError,
    ConstitutionVerdictFinding,
    ConstitutionVerdictLabel,
    ConstitutionWeight,
    CRLResultLabel,
    RuntimeErrorDetail,
)

_W = ConstitutionWeight(1)


# ---------------------------------------------------------------------------
# Synthetic outcome builders
# ---------------------------------------------------------------------------


def _constraint(
    identifier: str, result: CRLResultLabel
) -> ConstitutionPredicateEvaluationOutcome:
    return ConstitutionPredicateEvaluationOutcome(
        kind=ConstitutionPredicateKind.CONSTRAINT,
        identifier=identifier,
        weight=_W,
        result=result,
    )


def _boundary(
    identifier: str, result: CRLResultLabel
) -> ConstitutionPredicateEvaluationOutcome:
    return ConstitutionPredicateEvaluationOutcome(
        kind=ConstitutionPredicateKind.BOUNDARY,
        identifier=identifier,
        weight=_W,
        result=result,
    )


def _requirement(
    identifier: str, status: ConstitutionRequirementStatus
) -> ConstitutionRequirementOutcome:
    return ConstitutionRequirementOutcome(identifier=identifier, status=status)


def _errored_constraint(identifier: str) -> ConstitutionPredicateEvaluationOutcome:
    return ConstitutionPredicateEvaluationOutcome(
        kind=ConstitutionPredicateKind.CONSTRAINT,
        identifier=identifier,
        weight=_W,
        error=RuntimeErrorDetail(code="rule_binding_failed", message="boom"),
    )


_COMPOSE = ConstitutionVerdictComposer().compose


# ---------------------------------------------------------------------------
# ConstitutionRequirementStatus / ConstitutionComponentKind / verdict vocab
# ---------------------------------------------------------------------------


def test_requirement_status_vocabulary_is_exactly_the_three_values() -> None:
    assert {s.value for s in ConstitutionRequirementStatus} == {
        "met",
        "unmet",
        "indeterminate",
    }


def test_component_kind_vocabulary_is_exactly_the_three_families() -> None:
    assert {k.value for k in ConstitutionComponentKind} == {
        "constraint",
        "boundary",
        "requirement",
    }


def test_verdict_label_vocabulary_is_exactly_the_three_labels() -> None:
    assert {v.value for v in ConstitutionVerdictLabel} == {
        "granted",
        "not_granted",
        "indeterminate",
    }


# ---------------------------------------------------------------------------
# ConstitutionRequirementOutcome model
# ---------------------------------------------------------------------------


def test_requirement_outcome_to_dict_minimal() -> None:
    outcome = _requirement("kyc", ConstitutionRequirementStatus.MET)
    assert outcome.to_dict() == {"identifier": "kyc", "status": "met"}


def test_requirement_outcome_to_dict_with_reason() -> None:
    outcome = ConstitutionRequirementOutcome(
        identifier="kyc",
        status=ConstitutionRequirementStatus.INDETERMINATE,
        reason="context cannot decide",
    )
    assert outcome.to_dict() == {
        "identifier": "kyc",
        "status": "indeterminate",
        "reason": "context cannot decide",
    }


def test_requirement_outcome_is_frozen() -> None:
    outcome = _requirement("kyc", ConstitutionRequirementStatus.MET)
    with pytest.raises(AttributeError):
        outcome.identifier = "other"  # type: ignore[misc]


def test_requirement_outcome_rejects_empty_identifier() -> None:
    with pytest.raises(ValueError):
        ConstitutionRequirementOutcome(
            identifier="", status=ConstitutionRequirementStatus.MET
        )


def test_requirement_outcome_rejects_wrong_status_type() -> None:
    with pytest.raises(TypeError):
        ConstitutionRequirementOutcome(identifier="kyc", status="met")  # type: ignore[arg-type]


def test_requirement_outcome_rejects_wrong_reason_type() -> None:
    with pytest.raises(TypeError):
        ConstitutionRequirementOutcome(
            identifier="kyc",
            status=ConstitutionRequirementStatus.MET,
            reason=123,  # type: ignore[arg-type]
        )


def test_requirement_outcome_equality() -> None:
    assert _requirement("kyc", ConstitutionRequirementStatus.MET) == _requirement(
        "kyc", ConstitutionRequirementStatus.MET
    )
    assert _requirement("kyc", ConstitutionRequirementStatus.MET) != _requirement(
        "kyc", ConstitutionRequirementStatus.UNMET
    )


# ---------------------------------------------------------------------------
# ConstitutionVerdictFinding model
# ---------------------------------------------------------------------------


def test_finding_to_dict() -> None:
    finding = ConstitutionVerdictFinding(
        kind=ConstitutionComponentKind.CONSTRAINT,
        identifier="c1",
        status="violated",
    )
    assert finding.to_dict() == {
        "kind": "constraint",
        "identifier": "c1",
        "status": "violated",
    }


@pytest.mark.parametrize("status", ["violated", "exceeded", "unmet", "indeterminate"])
def test_finding_accepts_every_valid_status_word(status: str) -> None:
    finding = ConstitutionVerdictFinding(
        kind=ConstitutionComponentKind.REQUIREMENT, identifier="x", status=status
    )
    assert finding.status == status


def test_finding_rejects_positive_or_unknown_status() -> None:
    for bad in ("satisfied", "within", "met", "granted", ""):
        with pytest.raises(ValueError):
            ConstitutionVerdictFinding(
                kind=ConstitutionComponentKind.CONSTRAINT,
                identifier="c1",
                status=bad,
            )


def test_finding_rejects_wrong_kind_type() -> None:
    with pytest.raises(TypeError):
        ConstitutionVerdictFinding(
            kind="constraint",  # type: ignore[arg-type]
            identifier="c1",
            status="violated",
        )


def test_finding_rejects_empty_identifier() -> None:
    with pytest.raises(ValueError):
        ConstitutionVerdictFinding(
            kind=ConstitutionComponentKind.CONSTRAINT,
            identifier="",
            status="violated",
        )


# ---------------------------------------------------------------------------
# ConstitutionVerdict model invariants
# ---------------------------------------------------------------------------


def test_granted_verdict_carries_no_findings() -> None:
    verdict = ConstitutionVerdict(verdict=ConstitutionVerdictLabel.GRANTED)
    assert verdict.granted is True
    assert verdict.findings == ()
    assert verdict.to_dict() == {"verdict": "granted", "findings": []}


def test_granted_verdict_with_findings_is_rejected() -> None:
    with pytest.raises(ValueError):
        ConstitutionVerdict(
            verdict=ConstitutionVerdictLabel.GRANTED,
            findings=(
                ConstitutionVerdictFinding(
                    kind=ConstitutionComponentKind.CONSTRAINT,
                    identifier="c1",
                    status="violated",
                ),
            ),
        )


def test_non_granted_verdict_without_findings_is_rejected() -> None:
    with pytest.raises(ValueError):
        ConstitutionVerdict(verdict=ConstitutionVerdictLabel.NOT_GRANTED)
    with pytest.raises(ValueError):
        ConstitutionVerdict(verdict=ConstitutionVerdictLabel.INDETERMINATE)


def test_indeterminate_verdict_requires_all_indeterminate_findings() -> None:
    with pytest.raises(ValueError):
        ConstitutionVerdict(
            verdict=ConstitutionVerdictLabel.INDETERMINATE,
            findings=(
                ConstitutionVerdictFinding(
                    kind=ConstitutionComponentKind.CONSTRAINT,
                    identifier="c1",
                    status="violated",
                ),
            ),
        )


def test_not_granted_verdict_rejects_indeterminate_findings() -> None:
    with pytest.raises(ValueError):
        ConstitutionVerdict(
            verdict=ConstitutionVerdictLabel.NOT_GRANTED,
            findings=(
                ConstitutionVerdictFinding(
                    kind=ConstitutionComponentKind.CONSTRAINT,
                    identifier="c1",
                    status="indeterminate",
                ),
            ),
        )


def test_verdict_rejects_wrong_label_type() -> None:
    with pytest.raises(TypeError):
        ConstitutionVerdict(verdict="granted")  # type: ignore[arg-type]


def test_verdict_rejects_non_finding_members() -> None:
    with pytest.raises(TypeError):
        ConstitutionVerdict(
            verdict=ConstitutionVerdictLabel.NOT_GRANTED,
            findings=("not-a-finding",),  # type: ignore[arg-type]
        )


def test_verdict_to_dict_shape() -> None:
    verdict = ConstitutionVerdict(
        verdict=ConstitutionVerdictLabel.NOT_GRANTED,
        findings=(
            ConstitutionVerdictFinding(
                kind=ConstitutionComponentKind.REQUIREMENT,
                identifier="kyc",
                status="unmet",
            ),
        ),
    )
    assert verdict.to_dict() == {
        "verdict": "not_granted",
        "findings": [{"kind": "requirement", "identifier": "kyc", "status": "unmet"}],
    }


# ---------------------------------------------------------------------------
# Composition - vacuous grant and all-positive grant (§4.4 rule 3 + empty set)
# ---------------------------------------------------------------------------


def test_empty_referenced_set_is_a_vacuous_grant() -> None:
    verdict = _COMPOSE()
    assert verdict.verdict is ConstitutionVerdictLabel.GRANTED
    assert verdict.findings == ()


def test_all_positive_components_grant() -> None:
    verdict = _COMPOSE(
        constraints=[_constraint("c1", CRLResultLabel.GRANTED)],
        boundaries=[_boundary("b1", CRLResultLabel.GRANTED)],
        requirements=[_requirement("kyc", ConstitutionRequirementStatus.MET)],
    )
    assert verdict.verdict is ConstitutionVerdictLabel.GRANTED
    assert verdict.findings == ()


# ---------------------------------------------------------------------------
# Composition - not_granted (§4.4 rule 2)
# ---------------------------------------------------------------------------


def test_violated_constraint_yields_not_granted() -> None:
    verdict = _COMPOSE(constraints=[_constraint("c1", CRLResultLabel.NOT_GRANTED)])
    assert verdict.verdict is ConstitutionVerdictLabel.NOT_GRANTED
    assert verdict.findings == (
        ConstitutionVerdictFinding(
            kind=ConstitutionComponentKind.CONSTRAINT,
            identifier="c1",
            status="violated",
        ),
    )


def test_exceeded_boundary_yields_not_granted() -> None:
    verdict = _COMPOSE(boundaries=[_boundary("b1", CRLResultLabel.NOT_GRANTED)])
    assert verdict.verdict is ConstitutionVerdictLabel.NOT_GRANTED
    assert verdict.findings[0].kind is ConstitutionComponentKind.BOUNDARY
    assert verdict.findings[0].status == "exceeded"


def test_unmet_requirement_yields_not_granted() -> None:
    verdict = _COMPOSE(
        requirements=[_requirement("kyc", ConstitutionRequirementStatus.UNMET)]
    )
    assert verdict.verdict is ConstitutionVerdictLabel.NOT_GRANTED
    assert verdict.findings[0].kind is ConstitutionComponentKind.REQUIREMENT
    assert verdict.findings[0].status == "unmet"


def test_not_granted_collects_only_the_negative_components() -> None:
    verdict = _COMPOSE(
        constraints=[
            _constraint("c1", CRLResultLabel.GRANTED),
            _constraint("c2", CRLResultLabel.NOT_GRANTED),
        ],
        boundaries=[_boundary("b1", CRLResultLabel.NOT_GRANTED)],
        requirements=[
            _requirement("kyc", ConstitutionRequirementStatus.MET),
            _requirement("aml", ConstitutionRequirementStatus.UNMET),
        ],
    )
    assert verdict.verdict is ConstitutionVerdictLabel.NOT_GRANTED
    assert [f.identifier for f in verdict.findings] == ["c2", "b1", "aml"]


# ---------------------------------------------------------------------------
# Composition - indeterminate dominates (§4.4 rule 1, normative precedence)
# ---------------------------------------------------------------------------


def test_indeterminate_constraint_dominates_a_violation() -> None:
    verdict = _COMPOSE(
        constraints=[
            _constraint("c1", CRLResultLabel.NOT_GRANTED),
            _constraint("c2", CRLResultLabel.INDETERMINATE),
        ],
    )
    assert verdict.verdict is ConstitutionVerdictLabel.INDETERMINATE
    assert [f.identifier for f in verdict.findings] == ["c2"]
    assert verdict.findings[0].status == "indeterminate"


def test_indeterminate_requirement_dominates() -> None:
    verdict = _COMPOSE(
        constraints=[_constraint("c1", CRLResultLabel.NOT_GRANTED)],
        requirements=[_requirement("kyc", ConstitutionRequirementStatus.INDETERMINATE)],
    )
    assert verdict.verdict is ConstitutionVerdictLabel.INDETERMINATE
    assert [f.identifier for f in verdict.findings] == ["kyc"]


def test_indeterminate_findings_span_all_kinds_in_group_order() -> None:
    verdict = _COMPOSE(
        constraints=[_constraint("c1", CRLResultLabel.INDETERMINATE)],
        boundaries=[_boundary("b1", CRLResultLabel.INDETERMINATE)],
        requirements=[_requirement("kyc", ConstitutionRequirementStatus.INDETERMINATE)],
    )
    assert verdict.verdict is ConstitutionVerdictLabel.INDETERMINATE
    assert [(f.kind.value, f.identifier) for f in verdict.findings] == [
        ("constraint", "c1"),
        ("boundary", "b1"),
        ("requirement", "kyc"),
    ]


# ---------------------------------------------------------------------------
# Exhaustive synthetic truth table over the three-valued lattice
# ---------------------------------------------------------------------------


def _expected_label(states: tuple[str, ...]) -> ConstitutionVerdictLabel:
    if "indeterminate" in states:
        return ConstitutionVerdictLabel.INDETERMINATE
    if "negative" in states:
        return ConstitutionVerdictLabel.NOT_GRANTED
    return ConstitutionVerdictLabel.GRANTED


@pytest.mark.parametrize(
    "c_state,b_state,r_state",
    list(itertools.product(("positive", "negative", "indeterminate"), repeat=3)),
)
def test_exhaustive_truth_table_one_of_each_kind(
    c_state: str, b_state: str, r_state: str
) -> None:
    predicate_result = {
        "positive": CRLResultLabel.GRANTED,
        "negative": CRLResultLabel.NOT_GRANTED,
        "indeterminate": CRLResultLabel.INDETERMINATE,
    }
    requirement_status = {
        "positive": ConstitutionRequirementStatus.MET,
        "negative": ConstitutionRequirementStatus.UNMET,
        "indeterminate": ConstitutionRequirementStatus.INDETERMINATE,
    }
    verdict = _COMPOSE(
        constraints=[_constraint("c1", predicate_result[c_state])],
        boundaries=[_boundary("b1", predicate_result[b_state])],
        requirements=[_requirement("r1", requirement_status[r_state])],
    )
    assert verdict.verdict is _expected_label((c_state, b_state, r_state))

    # Findings match exactly the deciding tier, in constraint->boundary->requirement
    # order.
    if verdict.verdict is ConstitutionVerdictLabel.GRANTED:
        assert verdict.findings == ()
    elif verdict.verdict is ConstitutionVerdictLabel.INDETERMINATE:
        expected = [
            ident
            for ident, state in (("c1", c_state), ("b1", b_state), ("r1", r_state))
            if state == "indeterminate"
        ]
        assert [f.identifier for f in verdict.findings] == expected
    else:
        expected = [
            ident
            for ident, state in (("c1", c_state), ("b1", b_state), ("r1", r_state))
            if state == "negative"
        ]
        assert [f.identifier for f in verdict.findings] == expected


# ---------------------------------------------------------------------------
# Determinism / purity
# ---------------------------------------------------------------------------


def test_composition_is_deterministic() -> None:
    constraints = [
        _constraint("c1", CRLResultLabel.INDETERMINATE),
        _constraint("c2", CRLResultLabel.NOT_GRANTED),
    ]
    requirements = [_requirement("kyc", ConstitutionRequirementStatus.UNMET)]
    first = _COMPOSE(constraints=constraints, requirements=requirements)
    second = _COMPOSE(constraints=constraints, requirements=requirements)
    assert first.to_dict() == second.to_dict()
    assert first == second


def test_composer_is_frozen_and_stateless() -> None:
    composer = ConstitutionVerdictComposer()
    with pytest.raises(AttributeError):
        composer.x = 1  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Fail-closed input validation
# ---------------------------------------------------------------------------


def test_errored_predicate_outcome_is_rejected_not_composed() -> None:
    with pytest.raises(ConstitutionVerdictCompositionError) as exc:
        _COMPOSE(constraints=[_errored_constraint("c1")])
    assert exc.value.code == "unevaluated_component"


def test_boundary_outcome_in_constraints_group_is_rejected() -> None:
    with pytest.raises(ConstitutionVerdictCompositionError) as exc:
        _COMPOSE(constraints=[_boundary("b1", CRLResultLabel.GRANTED)])
    assert exc.value.code == "mislabeled_component"


def test_constraint_outcome_in_boundaries_group_is_rejected() -> None:
    with pytest.raises(ConstitutionVerdictCompositionError) as exc:
        _COMPOSE(boundaries=[_constraint("c1", CRLResultLabel.GRANTED)])
    assert exc.value.code == "mislabeled_component"


def test_wrong_typed_constraint_is_rejected() -> None:
    with pytest.raises(ConstitutionVerdictCompositionError) as exc:
        _COMPOSE(constraints=["nope"])  # type: ignore[list-item]
    assert exc.value.code == "invalid_component_outcome"


def test_wrong_typed_requirement_is_rejected() -> None:
    with pytest.raises(ConstitutionVerdictCompositionError) as exc:
        _COMPOSE(requirements=[_constraint("c1", CRLResultLabel.GRANTED)])  # type: ignore[list-item]
    assert exc.value.code == "invalid_component_outcome"


def test_composition_error_carries_structured_detail() -> None:
    with pytest.raises(ConstitutionVerdictCompositionError) as exc:
        _COMPOSE(constraints=[_errored_constraint("c1")])
    assert exc.value.detail.code == "unevaluated_component"
    assert exc.value.detail.details["identifier"] == "c1"


# ---------------------------------------------------------------------------
# Closure / security: no external I/O or dynamic execution
# ---------------------------------------------------------------------------


def test_module_has_no_external_io_or_dynamic_execution() -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
    for forbidden in (
        "eval(",
        "exec(",
        "__import__",
        "importlib",
        "pickle",
        "subprocess",
        "socket",
        "urllib",
        "open(",
        "os.environ",
        "datetime.now",
        "time.time",
    ):
        assert forbidden not in source
