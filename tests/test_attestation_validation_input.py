"""Tests for the attestation validation input (Sprint 38).

These tests pin the *closed input* a future attestation validator will consume:
that a valid ``AttestationValidationInput`` can be constructed and structurally
validated, preserves its attestation and supporting attestations without mutation or
selection, and — crucially — answers **nothing**. It validates no attestation,
computes no lifecycle status, verifies no signature, resolves no authority, and
applies no trust; carried pre-computed results are data only.

Consumers reach the input only through the public Runtime API; these tests import it
exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from intentics.runtime import (
    Attestation,
    AttestationClaimType,
    AttestationLifecycleStatus,
    AttestationPrincipalReference,
    AttestationSubjectReference,
    AttestationSubjectType,
    AttestationValidationInput,
    AuthorityResolutionResult,
    AuthorityStatus,
    ResultStatus,
    RuntimeErrorDetail,
    RuntimeResult,
)

_T = datetime(2026, 7, 7, tzinfo=timezone.utc)


def _attestation(
    attestation_id: str = "att:0001",
    attestation_version: str = "1",
    claim_type: AttestationClaimType = AttestationClaimType.ISSUED_BY,
    lifecycle_status: AttestationLifecycleStatus = AttestationLifecycleStatus.ACTIVE,
) -> Attestation:
    return Attestation(
        attestation_id=attestation_id,
        attestation_version=attestation_version,
        attestor_reference=AttestationPrincipalReference(
            principal_id="prn:attestor:root"
        ),
        subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        subject_reference=AttestationSubjectReference(reference_id="auth:root:0001"),
        claim_type=claim_type,
        claim_value="prn:issuer:root",
        claim_scope="scope:manifest",
        declared_purpose="purpose:onboarding",
        lifecycle_status=lifecycle_status,
    )


def _input(**overrides: object) -> AttestationValidationInput:
    fields: dict[str, object] = {
        "validation_id": "val:0001",
        "trace_id": "trace:0001",
        "attestation": _attestation(),
        "declared_purpose": "purpose:onboarding",
    }
    fields.update(overrides)
    return AttestationValidationInput(**fields)  # type: ignore[arg-type]


def _authority_result() -> AuthorityResolutionResult:
    return AuthorityResolutionResult(
        resolution_id="res:0001",
        trace_id="trace:0001",
        subject_principal_id="prn:attestor:root",
        required_purpose="purpose:onboarding",
        resolved_status=AuthorityStatus.INDETERMINATE,
    )


def _sig_result(
    status: ResultStatus = ResultStatus.SUCCESS,
    error: RuntimeErrorDetail | None = None,
) -> RuntimeResult:
    return RuntimeResult(
        status=status, trace_id="trace:0001", created_at=_T, error=error
    )


# ---------------------------------------------------------------------------
# Construction and round-trip
# ---------------------------------------------------------------------------


def test_valid_input_can_be_constructed() -> None:
    inp = _input()
    assert inp.validation_id == "val:0001"
    assert inp.trace_id == "trace:0001"
    assert inp.declared_purpose == "purpose:onboarding"
    assert inp.supporting_attestations == ()
    assert inp.attestor_authority_result is None
    assert inp.signature_verification_result is None
    assert inp.reference_time is None
    assert dict(inp.metadata) == {}


def test_full_input_round_trips_to_dict() -> None:
    att = _attestation()
    support = _attestation(attestation_id="att:support")
    inp = _input(
        attestation=att,
        declared_jurisdiction="jur:eu",
        subject_reference=AttestationSubjectReference(reference_id="auth:root:0001"),
        expected_subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        expected_claim_type=AttestationClaimType.ISSUED_BY,
        attestor_authority_result=_authority_result(),
        signature_verification_result=_sig_result(),
        reference_time=_T,
        supporting_attestations=(support,),
        metadata={"note": "example"},
    )
    data = inp.to_dict()
    assert data["attestation"] == att.to_dict()
    assert data["declared_jurisdiction"] == "jur:eu"
    assert data["expected_subject_type"] == "authority_record"
    assert data["expected_claim_type"] == "issued_by"
    assert data["attestor_authority_result"]["resolved_status"] == "indeterminate"
    assert data["signature_verification_result"]["status"] == "success"
    assert data["reference_time"] == _T.isoformat()
    assert data["supporting_attestations"] == [support.to_dict()]
    assert data["metadata"] == {"note": "example"}


def test_input_is_immutable() -> None:
    inp = _input()
    with pytest.raises((AttributeError, TypeError)):
        inp.declared_purpose = "purpose:other"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Required fields
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("field", ["validation_id", "trace_id", "declared_purpose"])
@pytest.mark.parametrize("bad", ["", 123, None])
def test_required_string_fields_are_required(field: str, bad: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _input(**{field: bad})


def test_attestation_is_required_and_typed() -> None:
    with pytest.raises(TypeError):
        _input(attestation="att:0001")
    with pytest.raises(TypeError):
        AttestationValidationInput(
            validation_id="val:0001",
            trace_id="trace:0001",
            declared_purpose="purpose:onboarding",
        )  # type: ignore[call-arg]


# ---------------------------------------------------------------------------
# Optional field validation
# ---------------------------------------------------------------------------


def test_declared_jurisdiction_validation() -> None:
    assert _input(declared_jurisdiction="jur:eu").declared_jurisdiction == "jur:eu"
    with pytest.raises((TypeError, ValueError)):
        _input(declared_jurisdiction="")


def test_subject_reference_validation() -> None:
    ref = AttestationSubjectReference(reference_id="auth:root:0001")
    assert _input(subject_reference=ref).subject_reference is ref
    with pytest.raises(TypeError):
        _input(subject_reference="auth:root:0001")


def test_expected_subject_type_validation() -> None:
    inp = _input(expected_subject_type=AttestationSubjectType.EVALUATION_RECORD)
    assert inp.expected_subject_type is AttestationSubjectType.EVALUATION_RECORD
    with pytest.raises(TypeError):
        _input(expected_subject_type="authority_record")
    with pytest.raises(TypeError):
        _input(expected_subject_type="unknown_kind")


def test_expected_claim_type_validation() -> None:
    inp = _input(expected_claim_type=AttestationClaimType.REVOKES)
    assert inp.expected_claim_type is AttestationClaimType.REVOKES
    with pytest.raises(TypeError):
        _input(expected_claim_type="issued_by")
    with pytest.raises(TypeError):
        _input(expected_claim_type="unknown_claim")


def test_attestor_authority_result_optional_and_typed() -> None:
    assert _input().attestor_authority_result is None
    result = _authority_result()
    assert _input(attestor_authority_result=result).attestor_authority_result is result
    with pytest.raises(TypeError):
        _input(attestor_authority_result="active")


def test_signature_verification_result_optional_and_typed() -> None:
    assert _input().signature_verification_result is None
    result = _sig_result(
        status=ResultStatus.FAILURE,
        error=RuntimeErrorDetail(code="bad_sig", message="not verified"),
    )
    inp = _input(signature_verification_result=result)
    assert inp.signature_verification_result is result
    with pytest.raises(TypeError):
        _input(signature_verification_result="verified")


def test_reference_time_validation() -> None:
    assert _input(reference_time=_T).reference_time == _T
    with pytest.raises(ValueError):
        _input(reference_time=datetime(2026, 7, 7))  # naive: no tzinfo
    with pytest.raises((TypeError, ValueError)):
        _input(reference_time="2026-07-07")


def test_metadata_validation() -> None:
    with pytest.raises(TypeError):
        _input(metadata={"k": 5})
    with pytest.raises(TypeError):
        _input(metadata="note")


# ---------------------------------------------------------------------------
# Supporting attestations: ordering, duplicates, validation
# ---------------------------------------------------------------------------


def test_supporting_attestations_validation() -> None:
    with pytest.raises(TypeError):
        _input(supporting_attestations=(_attestation(), "not-an-attestation"))
    with pytest.raises(TypeError):
        _input(supporting_attestations="att:0001")


def test_supporting_attestation_ordering_preserved() -> None:
    a = _attestation(attestation_id="att:a")
    b = _attestation(attestation_id="att:b")
    c = _attestation(attestation_id="att:c")
    inp = _input(supporting_attestations=(c, a, b))
    assert inp.supporting_attestations == (c, a, b)


def test_duplicate_supporting_attestations_are_preserved() -> None:
    # Documented policy: the input preserves duplicates verbatim (it selects and
    # deduplicates nothing).
    att = _attestation(attestation_id="att:dup")
    inp = _input(supporting_attestations=(att, att))
    assert inp.supporting_attestations == (att, att)
    assert len(inp.supporting_attestations) == 2


# ---------------------------------------------------------------------------
# Closed input: no mutation, no interpretation
# ---------------------------------------------------------------------------


def test_input_does_not_mutate_attestation_or_supporting() -> None:
    att = _attestation(lifecycle_status=AttestationLifecycleStatus.WITHDRAWN)
    support = _attestation(attestation_id="att:s")
    inp = _input(attestation=att, supporting_attestations=[support])
    assert inp.attestation is att
    assert att.lifecycle_status is AttestationLifecycleStatus.WITHDRAWN
    assert inp.supporting_attestations[0] is support


def test_input_reads_no_clock_or_registry() -> None:
    globals_ = AttestationValidationInput.__init__.__globals__
    assert "datetime" in globals_  # imported for the annotation/typing only
    assert "AttestationRegistry" not in globals_
    # No clock is called: an input built without reference_time leaves it absent
    # (never filled from the current time).
    assert _input().reference_time is None


def test_input_has_no_validation_or_decision_surface() -> None:
    inp = _input(
        attestor_authority_result=_authority_result(),
        signature_verification_result=_sig_result(),
    )
    for attribute in (
        "validate",
        "verify",
        "verify_signature",
        "resolve_authority",
        "compute_lifecycle_status",
        "apply_trust_policy",
        "is_trusted",
        "is_authoritative",
        "authorize",
        "decide",
    ):
        assert not hasattr(inp, attribute)


def test_carried_results_are_data_not_operations() -> None:
    # Holding an authority resolution result does not resolve authority; holding a
    # signature-verification result does not verify a signature. They are inputs.
    inp = _input(
        attestor_authority_result=_authority_result(),
        signature_verification_result=_sig_result(),
    )
    assert isinstance(inp.attestor_authority_result, AuthorityResolutionResult)
    assert isinstance(inp.signature_verification_result, RuntimeResult)
    # The attestation's stored lifecycle status is untouched (no computation).
    assert inp.attestation.lifecycle_status is AttestationLifecycleStatus.ACTIVE
