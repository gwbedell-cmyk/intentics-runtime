"""Tests for RFC-0003 §3.4 requirement presence/integrity evaluation (Sprint 74b-2).

``DirectConstitutionRequirementEvaluator`` decides a single requirement's three-valued
outcome per RFC-0012: NAct-reference-driven, context-resolved presence; NFC + UTF-8
byte-equality type match; family fixed by collection; ``ea1:`` content-address
integrity; fail-closed mapping (no ambiguous/malformed/unverifiable input yields met).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

import intentics.runtime._internal.constitution_requirement_evaluation as module
from intentics.runtime import (
    Constitution,
    ConstitutionBoundary,
    ConstitutionConstraint,
    ConstitutionRequirement,
    ConstitutionRequirementEvaluationError,
    ConstitutionRequirementEvaluationInput,
    ConstitutionRequirementOutcome,
    ConstitutionRequirementStatus,
    ConstitutionRuleBinder,
    ConstitutionRuleBindingError,
    ConstitutionVerdictComposer,
    ConstitutionVerdictLabel,
    DirectConstitutionRequirementEvaluator,
    EpistemicArtifactContentAddresser,
    NActReference,
)
from intentics.runtime._internal.constitution_predicate_evaluation import (
    ConstitutionPredicateEvaluationError,
    ConstitutionPredicateEvaluator,
)

_ADDR = EpistemicArtifactContentAddresser()
_EVAL = DirectConstitutionRequirementEvaluator()


def _addr(value: object) -> str:
    return _ADDR.address(value)


def _evaluate(
    evidence_type: str = "kyc",
    *,
    testimony_references: tuple[NActReference, ...] = (),
    evidence_references: tuple[NActReference, ...] = (),
    resolved_testimony: dict[str, Any] | None = None,
    resolved_evidence: dict[str, Any] | None = None,
) -> ConstitutionRequirementOutcome:
    return _EVAL.evaluate(
        ConstitutionRequirementEvaluationInput(
            requirement=ConstitutionRequirement(evidence_type=evidence_type),
            testimony_references=testimony_references,
            evidence_references=evidence_references,
            resolved_testimony=resolved_testimony or {},
            resolved_evidence=resolved_evidence or {},
        )
    )


def _met(outcome: ConstitutionRequirementOutcome) -> bool:
    return outcome.status is ConstitutionRequirementStatus.MET


# ---------------------------------------------------------------------------
# met
# ---------------------------------------------------------------------------


def test_exact_successful_match_evidence() -> None:
    artifact = {"a": 1, "b": 2}
    address = _addr(artifact)
    outcome = _evaluate(
        evidence_references=(NActReference(hash=address, type="kyc"),),
        resolved_evidence={address: artifact},
    )
    assert outcome.status is ConstitutionRequirementStatus.MET
    assert outcome.reason is None
    assert outcome.identifier == "kyc"


def test_exact_successful_match_testimony() -> None:
    artifact = {"claim": "x"}
    address = _addr(artifact)
    outcome = _evaluate(
        testimony_references=(NActReference(hash=address, type="kyc"),),
        resolved_testimony={address: artifact},
    )
    assert outcome.status is ConstitutionRequirementStatus.MET


def test_match_survives_jcs_member_order_difference() -> None:
    # The artifact stored in context has different member order than when addressed.
    minted = _addr({"a": 1, "b": 2})
    stored = {"b": 2, "a": 1}  # same content, different order
    outcome = _evaluate(
        evidence_references=(NActReference(hash=minted, type="kyc"),),
        resolved_evidence={minted: stored},
    )
    assert _met(outcome)


def test_unrelated_additional_artifacts_do_not_affect_match() -> None:
    artifact = {"a": 1}
    address = _addr(artifact)
    outcome = _evaluate(
        evidence_references=(NActReference(hash=address, type="kyc"),),
        resolved_evidence={
            address: artifact,
            _addr({"z": 9}): {"z": 9},  # unrelated
            "ea1:unrelatedkey234": {"other": 1},
        },
    )
    assert _met(outcome)


# ---------------------------------------------------------------------------
# unmet
# ---------------------------------------------------------------------------


def test_missing_reference_is_unmet_absent() -> None:
    outcome = _evaluate()
    assert outcome.status is ConstitutionRequirementStatus.UNMET
    assert outcome.reason == module.REASON_ABSENT_NO_REFERENCE


def test_missing_artifact_is_unmet_absent_artifact() -> None:
    address = _addr({"a": 1})
    outcome = _evaluate(
        evidence_references=(NActReference(hash=address, type="kyc"),),
        resolved_evidence={},  # reference valid, but no candidate
    )
    assert outcome.status is ConstitutionRequirementStatus.UNMET
    assert outcome.reason == module.REASON_ABSENT_ARTIFACT


def test_wrong_family_is_unmet() -> None:
    # An evidence reference whose artifact sits only in resolved_testimony: the evidence
    # reference resolves only against resolved_evidence, so the candidate is absent.
    artifact = {"a": 1}
    address = _addr(artifact)
    outcome = _evaluate(
        evidence_references=(NActReference(hash=address, type="kyc"),),
        resolved_testimony={address: artifact},  # wrong collection for evidence ref
        resolved_evidence={},
    )
    assert outcome.status is ConstitutionRequirementStatus.UNMET
    assert outcome.reason == module.REASON_ABSENT_ARTIFACT


def test_type_mismatch_is_unmet() -> None:
    artifact = {"a": 1}
    address = _addr(artifact)
    outcome = _evaluate(
        evidence_type="kyc",
        evidence_references=(NActReference(hash=address, type="aml"),),
        resolved_evidence={address: artifact},
    )
    assert outcome.status is ConstitutionRequirementStatus.UNMET
    assert outcome.reason == module.REASON_ABSENT_NO_REFERENCE


def test_case_difference_does_not_match() -> None:
    artifact = {"a": 1}
    address = _addr(artifact)
    outcome = _evaluate(
        evidence_type="kyc",
        evidence_references=(NActReference(hash=address, type="KYC"),),
        resolved_evidence={address: artifact},
    )
    assert outcome.status is ConstitutionRequirementStatus.UNMET
    assert outcome.reason == module.REASON_ABSENT_NO_REFERENCE


def test_prefix_or_substring_does_not_match() -> None:
    artifact = {"a": 1}
    address = _addr(artifact)
    for ref_type in ("kyc.identity", "ky", "kycx", "xkyc"):
        outcome = _evaluate(
            evidence_type="kyc",
            evidence_references=(NActReference(hash=address, type=ref_type),),
            resolved_evidence={address: artifact},
        )
        assert outcome.status is ConstitutionRequirementStatus.UNMET


def test_address_mismatch_is_unmet() -> None:
    address = _addr({"a": 1})
    outcome = _evaluate(
        evidence_references=(NActReference(hash=address, type="kyc"),),
        resolved_evidence={address: {"a": 999}},  # not the artifact that hashes to addr
    )
    assert outcome.status is ConstitutionRequirementStatus.UNMET
    assert outcome.reason == module.REASON_ADDRESS_MISMATCH


def test_json_value_difference_produces_different_address_and_mismatch() -> None:
    address = _addr({"a": 1, "b": 2})
    outcome = _evaluate(
        evidence_references=(NActReference(hash=address, type="kyc"),),
        resolved_evidence={address: {"a": 1, "b": 3}},
    )
    assert outcome.status is ConstitutionRequirementStatus.UNMET
    assert outcome.reason == module.REASON_ADDRESS_MISMATCH


# ---------------------------------------------------------------------------
# indeterminate
# ---------------------------------------------------------------------------


def test_malformed_requirement_type_token_is_indeterminate() -> None:
    outcome = _evaluate(evidence_type="ky c")  # contains whitespace
    assert outcome.status is ConstitutionRequirementStatus.INDETERMINATE
    assert outcome.reason == module.REASON_MALFORMED_REQUIREMENT_TYPE


def test_malformed_address_is_indeterminate() -> None:
    outcome = _evaluate(
        evidence_references=(NActReference(hash="not-an-ea1-address", type="kyc"),),
    )
    assert outcome.status is ConstitutionRequirementStatus.INDETERMINATE
    assert outcome.reason == module.REASON_MALFORMED_ADDRESS


def test_unsupported_address_version_is_indeterminate() -> None:
    outcome = _evaluate(
        evidence_references=(NActReference(hash="ea2:abc234", type="kyc"),),
    )
    assert outcome.status is ConstitutionRequirementStatus.INDETERMINATE
    assert outcome.reason == module.REASON_UNSUPPORTED_ADDRESS_VERSION


def test_uncanonicalizable_candidate_is_indeterminate() -> None:
    # A structurally present candidate that JCS cannot canonicalize (non-finite number).
    address = _addr({"a": 1})
    outcome = _evaluate(
        evidence_references=(NActReference(hash=address, type="kyc"),),
        resolved_evidence={address: {"x": float("nan")}},
    )
    assert outcome.status is ConstitutionRequirementStatus.INDETERMINATE
    assert outcome.reason == module.REASON_UNCANONICALIZABLE_CANDIDATE


# ---------------------------------------------------------------------------
# NFC normalization
# ---------------------------------------------------------------------------


def test_nfc_equivalent_type_tokens_match() -> None:
    # U+00E9 (é, NFC) vs 'e' + U+0301 (combining acute, NFD): must match after NFC.
    nfc = "café"  # NFC: e + U+00E9
    nfd = "café"  # NFD: e + U+0301 combining acute
    assert nfc != nfd  # different code points
    artifact = {"a": 1}
    address = _addr(artifact)
    outcome = _evaluate(
        evidence_type=nfc,
        evidence_references=(NActReference(hash=address, type=nfd),),
        resolved_evidence={address: artifact},
    )
    assert _met(outcome)
    assert outcome.identifier == nfc


# ---------------------------------------------------------------------------
# Duplicate rules
# ---------------------------------------------------------------------------


def test_duplicate_identical_references_are_unmet() -> None:
    artifact = {"a": 1}
    address = _addr(artifact)
    ref = NActReference(hash=address, type="kyc")
    outcome = _evaluate(
        evidence_references=(ref, ref),  # exact duplicates, not deduplicated
        resolved_evidence={address: artifact},
    )
    assert outcome.status is ConstitutionRequirementStatus.UNMET
    assert outcome.reason == module.REASON_AMBIGUOUS_REFERENCES


def test_multiple_references_same_type_different_address_are_unmet() -> None:
    a1 = _addr({"a": 1})
    a2 = _addr({"a": 2})
    outcome = _evaluate(
        evidence_references=(
            NActReference(hash=a1, type="kyc"),
            NActReference(hash=a2, type="kyc"),
        ),
        resolved_evidence={a1: {"a": 1}, a2: {"a": 2}},
    )
    assert outcome.status is ConstitutionRequirementStatus.UNMET
    assert outcome.reason == module.REASON_AMBIGUOUS_REFERENCES


def test_cross_family_same_type_is_ambiguous_unmet() -> None:
    a1 = _addr({"a": 1})
    outcome = _evaluate(
        testimony_references=(NActReference(hash=a1, type="kyc"),),
        evidence_references=(NActReference(hash=a1, type="kyc"),),
        resolved_testimony={a1: {"a": 1}},
        resolved_evidence={a1: {"a": 1}},
    )
    assert outcome.status is ConstitutionRequirementStatus.UNMET
    assert outcome.reason == module.REASON_AMBIGUOUS_REFERENCES


# ---------------------------------------------------------------------------
# No failure/ambiguity path returns met
# ---------------------------------------------------------------------------


def test_no_non_integral_path_returns_met() -> None:
    address = _addr({"a": 1})
    non_met_cases: list[ConstitutionRequirementOutcome] = [
        _evaluate(),  # absent
        _evaluate(
            evidence_references=(NActReference(hash=address, type="kyc"),),
            resolved_evidence={address: {"a": 2}},
        ),  # mismatch
        _evaluate(evidence_type="a b"),  # malformed type
        _evaluate(
            evidence_references=(NActReference(hash="bad", type="kyc"),)
        ),  # malformed address
        _evaluate(
            evidence_references=(
                NActReference(hash=address, type="kyc"),
                NActReference(hash=address, type="kyc"),
            ),
            resolved_evidence={address: {"a": 1}},
        ),  # duplicate
    ]
    assert all(not _met(o) for o in non_met_cases)


# ---------------------------------------------------------------------------
# Evaluation input model
# ---------------------------------------------------------------------------


def test_input_is_immutable_and_frozen() -> None:
    inp = ConstitutionRequirementEvaluationInput(
        requirement=ConstitutionRequirement(evidence_type="kyc")
    )
    with pytest.raises(AttributeError):
        inp.requirement = ConstitutionRequirement(evidence_type="x")  # type: ignore[misc]


def test_input_freezes_collections_and_copies() -> None:
    source = {"ea1:abc": {"a": 1}}
    inp = ConstitutionRequirementEvaluationInput(
        requirement=ConstitutionRequirement(evidence_type="kyc"),
        resolved_evidence=source,
    )
    source["ea1:zzz"] = {"b": 2}  # mutate the original after construction
    assert "ea1:zzz" not in inp.resolved_evidence  # input holds its own copy
    with pytest.raises(TypeError):
        inp.resolved_evidence["ea1:new"] = {}  # type: ignore[index]


def test_input_to_dict_round_shape() -> None:
    address = _addr({"a": 1})
    inp = ConstitutionRequirementEvaluationInput(
        requirement=ConstitutionRequirement(evidence_type="kyc"),
        evidence_references=(NActReference(hash=address, type="kyc"),),
        resolved_evidence={address: {"a": 1}},
    )
    dumped = inp.to_dict()
    assert set(dumped) == {
        "requirement",
        "testimony_references",
        "evidence_references",
        "resolved_testimony",
        "resolved_evidence",
    }
    assert dumped["evidence_references"] == [{"hash": address, "type": "kyc"}]


def test_input_rejects_wrong_requirement_type() -> None:
    with pytest.raises(TypeError):
        ConstitutionRequirementEvaluationInput(requirement="nope")  # type: ignore[arg-type]


def test_input_rejects_non_reference_members() -> None:
    with pytest.raises(TypeError):
        ConstitutionRequirementEvaluationInput(
            requirement=ConstitutionRequirement(evidence_type="kyc"),
            evidence_references=("not-a-reference",),  # type: ignore[arg-type]
        )


def test_input_rejects_non_mapping_collection() -> None:
    with pytest.raises(TypeError):
        ConstitutionRequirementEvaluationInput(
            requirement=ConstitutionRequirement(evidence_type="kyc"),
            resolved_evidence=[("k", "v")],  # type: ignore[arg-type]
        )


# ---------------------------------------------------------------------------
# Evaluator argument validation and determinism
# ---------------------------------------------------------------------------


def test_evaluator_rejects_wrong_input_type() -> None:
    with pytest.raises(ConstitutionRequirementEvaluationError) as exc:
        _EVAL.evaluate("not an input")  # type: ignore[arg-type]
    assert exc.value.code == "invalid_requirement_evaluation_input"


def test_evaluation_is_deterministic() -> None:
    artifact = {"a": 1}
    address = _addr(artifact)
    refs = (NActReference(hash=address, type="kyc"),)
    first = _evaluate(evidence_references=refs, resolved_evidence={address: artifact})
    second = _evaluate(evidence_references=refs, resolved_evidence={address: artifact})
    assert first == second
    assert first.to_dict() == second.to_dict()


def test_evaluation_does_not_mutate_input() -> None:
    address = _addr({"a": 1})
    inp = ConstitutionRequirementEvaluationInput(
        requirement=ConstitutionRequirement(evidence_type="kyc"),
        evidence_references=(NActReference(hash=address, type="kyc"),),
        resolved_evidence={address: {"a": 1}},
    )
    before = inp.to_dict()
    _EVAL.evaluate(inp)
    assert inp.to_dict() == before


def test_evaluator_is_stateless() -> None:
    with pytest.raises(AttributeError):
        _EVAL.x = 1  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Collection behavior (collect-all, order-preserving, no aggregate status)
# ---------------------------------------------------------------------------


def test_collection_is_collect_all_order_preserving_via_mapping() -> None:
    # 74c realizes the collection by mapping evaluate() over per-requirement inputs.
    a1 = _addr({"a": 1})
    inputs = [
        ConstitutionRequirementEvaluationInput(
            requirement=ConstitutionRequirement(evidence_type="kyc"),
            evidence_references=(NActReference(hash=a1, type="kyc"),),
            resolved_evidence={a1: {"a": 1}},
        ),
        ConstitutionRequirementEvaluationInput(
            requirement=ConstitutionRequirement(evidence_type="aml")
        ),  # absent -> unmet
    ]
    outcomes = tuple(_EVAL.evaluate(i) for i in inputs)
    assert [o.status for o in outcomes] == [
        ConstitutionRequirementStatus.MET,
        ConstitutionRequirementStatus.UNMET,
    ]
    assert [o.identifier for o in outcomes] == ["kyc", "aml"]


# ---------------------------------------------------------------------------
# Integration: outcomes flow into the §4.4 verdict composer (74b-1)
# ---------------------------------------------------------------------------


def test_requirement_outcome_flows_into_verdict_composer() -> None:
    address = _addr({"a": 1})
    met = _evaluate(
        evidence_references=(NActReference(hash=address, type="kyc"),),
        resolved_evidence={address: {"a": 1}},
    )
    unmet = _evaluate(evidence_type="aml")
    granted = ConstitutionVerdictComposer().compose(requirements=[met])
    denied = ConstitutionVerdictComposer().compose(requirements=[met, unmet])
    assert granted.verdict is ConstitutionVerdictLabel.GRANTED
    assert denied.verdict is ConstitutionVerdictLabel.NOT_GRANTED
    assert [f.identifier for f in denied.findings] == ["aml"]


# ---------------------------------------------------------------------------
# Requirement-object regression (unchanged by this sprint)
# ---------------------------------------------------------------------------


def test_requirement_still_has_no_rule_field() -> None:
    req = ConstitutionRequirement(evidence_type="kyc")
    assert not hasattr(req, "rule")
    assert set(req.to_dict()) == {"evidence_type", "weight"}


def test_requirement_cannot_be_bound_as_a_rule() -> None:
    # A requirement has no CRL rule; it is never passed to the Sprint 69 binder.
    with pytest.raises((AttributeError, ConstitutionRuleBindingError, TypeError)):
        ConstitutionRuleBinder().bind(
            ConstitutionRequirement(evidence_type="kyc")  # type: ignore[arg-type]
        )


def test_requirement_cannot_be_predicate_evaluated() -> None:
    # The predicate evaluator rejects a ConstitutionRequirement by kind before it ever
    # inspects the evaluation input, so the placeholder input is never reached.
    with pytest.raises(ConstitutionPredicateEvaluationError) as exc:
        ConstitutionPredicateEvaluator().evaluate(
            ConstitutionRequirement(evidence_type="kyc"),  # type: ignore[arg-type]
            object(),  # type: ignore[arg-type]
        )
    assert exc.value.code == "unsupported_rule_kind"


def test_constitution_with_requirements_and_predicates_coexist() -> None:
    # Sanity: the Constitution model is unchanged and still holds all three kinds.
    constitution = Constitution(
        identifier="org.x",
        version="1",
        constraints=[ConstitutionConstraint(identifier="c1", rule="{}")],
        boundaries=[ConstitutionBoundary(identifier="b1", rule="{}")],
        requirements=[ConstitutionRequirement(evidence_type="kyc")],
    )
    assert constitution.requirements[0].evidence_type == "kyc"


# ---------------------------------------------------------------------------
# Security: no external I/O or dynamic execution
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
