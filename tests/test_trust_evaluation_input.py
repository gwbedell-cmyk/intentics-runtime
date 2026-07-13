"""Tests for the trust evaluation input (Sprint 44).

These tests pin the *closed, typed input* a future trust evaluator will consume: a
``TrustEvaluationInput`` binds a ``TrustPolicy`` to an ``AttestationValidationResult``
under a declared purpose, plus optional supporting material - and **evaluates
nothing**. It preserves policy, result, supporting results, and anchor references
verbatim without resolving, combining, reinterpreting, or mutating them, and produces
no trust result.

Consumers reach the input only through the public Runtime API; these tests import it
exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from intentics.runtime import (
    AttestationClaimType,
    AttestationLifecycleStatus,
    AttestationStructuralStatus,
    AttestationSubjectType,
    AttestationTrustStatus,
    AttestationValidationResult,
    AuthorityStatus,
    ResultStatus,
    RuntimeResult,
    TrustAnchorReference,
    TrustEvaluationInput,
    TrustPolicy,
)

_T = datetime(2026, 7, 8, tzinfo=timezone.utc)


def _policy(policy_id: str = "trust:0001") -> TrustPolicy:
    return TrustPolicy(
        policy_id=policy_id,
        policy_version="1",
        declared_purpose="purpose:onboarding",
    )


def _validation_result(
    validation_id: str = "val:0001",
) -> AttestationValidationResult:
    return AttestationValidationResult(
        validation_id=validation_id,
        trace_id="trace:0001",
        attestation_id="att:0001",
        attestation_version="1",
        structural_status=AttestationStructuralStatus.VALID,
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
        attestor_authority_status=AuthorityStatus.INDETERMINATE,
        trust_status=AttestationTrustStatus.INDETERMINATE,
    )


def _input(**overrides: object) -> TrustEvaluationInput:
    fields: dict[str, object] = {
        "evaluation_id": "eval:0001",
        "trace_id": "trace:0001",
        "trust_policy": _policy(),
        "attestation_validation_result": _validation_result(),
        "declared_purpose": "purpose:onboarding",
    }
    fields.update(overrides)
    return TrustEvaluationInput(**fields)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Construction, required fields, round-trip
# ---------------------------------------------------------------------------


def test_valid_input_can_be_constructed() -> None:
    evaluation_input = _input()
    assert evaluation_input.evaluation_id == "eval:0001"
    assert evaluation_input.trace_id == "trace:0001"
    assert evaluation_input.declared_purpose == "purpose:onboarding"
    assert evaluation_input.attestation is None
    assert evaluation_input.trust_anchor_references == ()
    assert evaluation_input.supporting_attestation_validation_results == ()
    assert dict(evaluation_input.metadata) == {}


@pytest.mark.parametrize("field", ["evaluation_id", "trace_id", "declared_purpose"])
@pytest.mark.parametrize("bad", ["", 123, None])
def test_required_string_fields_are_required(field: str, bad: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _input(**{field: bad})


def test_trust_policy_is_required_and_typed() -> None:
    with pytest.raises(TypeError):
        _input(trust_policy="trust:0001")
    with pytest.raises(TypeError):
        _input(trust_policy=_validation_result())  # wrong type


def test_attestation_validation_result_is_required_and_typed() -> None:
    with pytest.raises(TypeError):
        _input(attestation_validation_result="val:0001")
    with pytest.raises(TypeError):
        _input(attestation_validation_result=_policy())  # wrong type


def test_full_input_round_trips_to_dict() -> None:
    from intentics.runtime import (
        Attestation,
        AttestationPrincipalReference,
        AttestationSubjectReference,
    )

    attestation = Attestation(
        attestation_id="att:0001",
        attestation_version="1",
        attestor_reference=AttestationPrincipalReference(principal_id="prn:a"),
        subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        subject_reference=AttestationSubjectReference(reference_id="auth:root:0001"),
        claim_type=AttestationClaimType.ISSUED_BY,
        claim_value="prn:issuer:root",
        claim_scope="scope:manifest",
        declared_purpose="purpose:onboarding",
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
    )
    sig = RuntimeResult(
        status=ResultStatus.SUCCESS, trace_id="trace:0001", created_at=_T
    )
    evaluation_input = _input(
        attestation=attestation,
        declared_jurisdiction="jur:eu",
        subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        claim_type=AttestationClaimType.ISSUED_BY,
        claim_scope="scope:manifest",
        issuer_reference="prn:issuer:root",
        attestor_reference="prn:attestor:root",
        attestor_authority_reference="auth:root:0001",
        trust_anchor_references=[TrustAnchorReference(anchor_id="anchor:root")],
        signature_verification_result=sig,
        reference_time=_T,
        supporting_attestation_validation_results=[_validation_result("val:0002")],
        metadata={"note": "example"},
    )
    data = evaluation_input.to_dict()
    assert data["trust_policy"]["policy_id"] == "trust:0001"
    assert data["attestation_validation_result"]["validation_id"] == "val:0001"
    assert data["subject_type"] == "authority_record"
    assert data["claim_type"] == "issued_by"
    assert data["issuer_reference"] == "prn:issuer:root"
    assert data["trust_anchor_references"] == [
        {"anchor_id": "anchor:root", "anchor_type": None}
    ]
    assert data["signature_verification_result"]["status"] == "success"
    assert data["reference_time"] == _T.isoformat()
    assert len(data["supporting_attestation_validation_results"]) == 1
    assert data["metadata"] == {"note": "example"}


def test_input_is_immutable() -> None:
    evaluation_input = _input()
    with pytest.raises((AttributeError, TypeError)):
        evaluation_input.evaluation_id = "other"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Optional field validation
# ---------------------------------------------------------------------------


def test_attestation_validation_when_present() -> None:
    from intentics.runtime import (
        Attestation,
        AttestationPrincipalReference,
        AttestationSubjectReference,
    )

    attestation = Attestation(
        attestation_id="att:0001",
        attestation_version="1",
        attestor_reference=AttestationPrincipalReference(principal_id="prn:a"),
        subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        subject_reference=AttestationSubjectReference(reference_id="auth:root:0001"),
        claim_type=AttestationClaimType.ISSUED_BY,
        claim_value="prn:issuer:root",
        claim_scope="scope:manifest",
        declared_purpose="purpose:onboarding",
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
    )
    assert _input(attestation=attestation).attestation is attestation
    with pytest.raises(TypeError):
        _input(attestation="att:0001")


def test_declared_jurisdiction_validation() -> None:
    assert _input(declared_jurisdiction="jur:eu").declared_jurisdiction == "jur:eu"
    with pytest.raises((TypeError, ValueError)):
        _input(declared_jurisdiction="")


def test_subject_type_validation() -> None:
    assert (
        _input(subject_type=AttestationSubjectType.AUTHORITY_RECORD).subject_type
        is AttestationSubjectType.AUTHORITY_RECORD
    )
    with pytest.raises(TypeError):
        _input(subject_type="authority_record")


def test_claim_type_validation() -> None:
    assert (
        _input(claim_type=AttestationClaimType.ISSUED_BY).claim_type
        is AttestationClaimType.ISSUED_BY
    )
    with pytest.raises(TypeError):
        _input(claim_type="issued_by")
    with pytest.raises(TypeError):
        _input(claim_type=AttestationSubjectType.AUTHORITY_RECORD)


@pytest.mark.parametrize(
    "field",
    [
        "claim_scope",
        "issuer_reference",
        "attestor_reference",
        "attestor_authority_reference",
    ],
)
def test_optional_string_references_validation(field: str) -> None:
    assert getattr(_input(**{field: "value:x"}), field) == "value:x"
    with pytest.raises((TypeError, ValueError)):
        _input(**{field: ""})
    with pytest.raises((TypeError, ValueError)):
        _input(**{field: 123})


def test_trust_anchor_references_validation() -> None:
    anchor = TrustAnchorReference(anchor_id="anchor:root")
    assert _input(trust_anchor_references=[anchor]).trust_anchor_references == (anchor,)
    with pytest.raises(TypeError):
        _input(trust_anchor_references=["anchor:root"])
    with pytest.raises(TypeError):
        _input(trust_anchor_references="anchor:root")


def test_signature_verification_result_validation() -> None:
    sig = RuntimeResult(
        status=ResultStatus.SUCCESS, trace_id="trace:0001", created_at=_T
    )
    assert (
        _input(signature_verification_result=sig).signature_verification_result is sig
    )
    with pytest.raises(TypeError):
        _input(signature_verification_result="verified")


def test_reference_time_validation() -> None:
    assert _input(reference_time=_T).reference_time is _T
    with pytest.raises(TypeError):
        _input(reference_time="2026-07-08")
    with pytest.raises(ValueError):
        _input(reference_time=datetime(2026, 7, 8))  # naive: no tzinfo


def test_metadata_validation() -> None:
    assert _input(metadata={"k": "v"}).metadata["k"] == "v"
    with pytest.raises(TypeError):
        _input(metadata={"k": 1})


# ---------------------------------------------------------------------------
# Supporting results: order preserved, duplicates kept
# ---------------------------------------------------------------------------


def test_supporting_results_validation_and_order_preserved() -> None:
    a = _validation_result("val:a")
    b = _validation_result("val:b")
    c = _validation_result("val:c")
    evaluation_input = _input(supporting_attestation_validation_results=[a, b, c])
    assert evaluation_input.supporting_attestation_validation_results == (a, b, c)


def test_duplicate_supporting_results_are_preserved() -> None:
    a = _validation_result("val:a")
    evaluation_input = _input(supporting_attestation_validation_results=[a, a])
    # Documented policy: duplicates are preserved, never deduplicated.
    assert evaluation_input.supporting_attestation_validation_results == (a, a)


def test_supporting_results_reject_wrong_type() -> None:
    with pytest.raises(TypeError):
        _input(supporting_attestation_validation_results=[_policy()])
    with pytest.raises(TypeError):
        _input(supporting_attestation_validation_results="val:0002")


# ---------------------------------------------------------------------------
# Closed input: no mutation, no evaluation, no resolution
# ---------------------------------------------------------------------------


def test_input_does_not_mutate_policy_or_result_or_supporting() -> None:
    policy = _policy()
    result = _validation_result()
    support = _validation_result("val:s")
    evaluation_input = _input(
        trust_policy=policy,
        attestation_validation_result=result,
        supporting_attestation_validation_results=[support],
    )
    # The exact objects are preserved, unmodified.
    assert evaluation_input.trust_policy is policy
    assert evaluation_input.attestation_validation_result is result
    assert evaluation_input.supporting_attestation_validation_results == (support,)
    assert policy.trusted_issuers is None
    assert result.trust_status is AttestationTrustStatus.INDETERMINATE


def test_input_preserves_anchor_references_without_resolution() -> None:
    anchor = TrustAnchorReference(anchor_id="anchor:root", anchor_type="root")
    evaluation_input = _input(trust_anchor_references=[anchor])
    stored = evaluation_input.trust_anchor_references[0]
    assert stored is anchor
    assert stored.anchor_id == "anchor:root"


def test_input_exposes_no_evaluation_surface() -> None:
    evaluation_input = _input()
    for attribute in (
        "evaluate",
        "apply_precedence",
        "resolve",
        "resolve_anchor",
        "resolve_issuer",
        "combine",
        "trust_status",
        "is_trusted",
        "decide",
    ):
        assert not hasattr(evaluation_input, attribute)
    data = evaluation_input.to_dict()
    for forbidden in ("trust_status", "trusted", "trust_result", "decision"):
        assert forbidden not in data


def test_input_does_not_infer_missing_fields() -> None:
    evaluation_input = _input()
    # Absent optionals stay absent; nothing is guessed.
    assert evaluation_input.declared_jurisdiction is None
    assert evaluation_input.subject_type is None
    assert evaluation_input.claim_type is None
    assert evaluation_input.issuer_reference is None
    assert evaluation_input.signature_verification_result is None
    assert evaluation_input.reference_time is None


# ---------------------------------------------------------------------------
# Neighbouring behavior invariance
# ---------------------------------------------------------------------------


def test_vocabulary_and_validator_unchanged() -> None:
    from intentics.runtime import (
        Attestation,
        AttestationPrincipalReference,
        AttestationSubjectReference,
        AttestationValidationInput,
        DirectAttestationValidator,
        TrustResultStatus,
    )

    assert {status.value for status in TrustResultStatus} == {
        "trusted",
        "not_trusted",
        "indeterminate",
    }
    assert AttestationTrustStatus is TrustResultStatus

    attestation = Attestation(
        attestation_id="att:0001",
        attestation_version="1",
        attestor_reference=AttestationPrincipalReference(principal_id="prn:a"),
        subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        subject_reference=AttestationSubjectReference(reference_id="auth:root:0001"),
        claim_type=AttestationClaimType.ISSUED_BY,
        claim_value="prn:issuer:root",
        claim_scope="scope:manifest",
        declared_purpose="purpose:onboarding",
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
    )
    result = DirectAttestationValidator().validate(
        AttestationValidationInput(
            validation_id="val:0001",
            trace_id="trace:0001",
            attestation=attestation,
            declared_purpose="purpose:onboarding",
        )
    )
    assert result.trust_status is AttestationTrustStatus.INDETERMINATE
