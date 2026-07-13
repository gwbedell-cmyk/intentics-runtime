"""Tests for the direct attestation validator (Sprint 40).

These tests pin the *first validator behavior*: mapping a closed
``AttestationValidationInput`` into an ``AttestationValidationResult`` across the
four RFC-0009 axes, using **only admitted input material**. It reads no registry,
resolves no authority, verifies no signature, computes no lifecycle status, applies
no trust, and produces no decision. The four axes stay separate; mismatches are
reasons, not errors.

Consumers reach the validator only through the public Runtime API; these tests
import it exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from intentics.runtime import (
    Attestation,
    AttestationClaimType,
    AttestationLifecycleStatus,
    AttestationPrincipalReference,
    AttestationStructuralStatus,
    AttestationSubjectReference,
    AttestationSubjectType,
    AttestationTrustStatus,
    AttestationValidationInput,
    AttestationValidationResult,
    AuthorityPrincipalReference,
    AuthorityRecord,
    AuthorityResolutionResult,
    AuthorityScope,
    AuthorityStatus,
    DirectAttestationValidator,
    ResultStatus,
    RuntimeResult,
)

_T = datetime(2026, 7, 7, tzinfo=timezone.utc)


def _attestation(
    subject_type: AttestationSubjectType = AttestationSubjectType.AUTHORITY_RECORD,
    subject_reference_id: str = "auth:root:0001",
    claim_type: AttestationClaimType = AttestationClaimType.ISSUED_BY,
    declared_purpose: str = "purpose:onboarding",
    declared_jurisdiction: str | None = None,
    lifecycle_status: AttestationLifecycleStatus = AttestationLifecycleStatus.ACTIVE,
    validity_start: datetime | None = None,
    validity_end: datetime | None = None,
) -> Attestation:
    return Attestation(
        attestation_id="att:0001",
        attestation_version="1",
        attestor_reference=AttestationPrincipalReference(
            principal_id="prn:attestor:root"
        ),
        subject_type=subject_type,
        subject_reference=AttestationSubjectReference(
            reference_id=subject_reference_id
        ),
        claim_type=claim_type,
        claim_value="prn:issuer:root",
        claim_scope="scope:manifest",
        declared_purpose=declared_purpose,
        lifecycle_status=lifecycle_status,
        declared_jurisdiction=declared_jurisdiction,
        validity_start=validity_start,
        validity_end=validity_end,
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


def _validate(**overrides: object) -> AttestationValidationResult:
    return DirectAttestationValidator().validate(_input(**overrides))


def _authority_result(
    status: AuthorityStatus = AuthorityStatus.ACTIVE,
) -> AuthorityResolutionResult:
    matched: tuple[AuthorityRecord, ...] = ()
    if status is not AuthorityStatus.INDETERMINATE:
        # a determinate status must cite a matched record (Sprint 30)
        matched = (_authority_record(),)
    return AuthorityResolutionResult(
        resolution_id="res:0001",
        trace_id="trace:0001",
        subject_principal_id="prn:attestor:root",
        required_purpose="purpose:onboarding",
        resolved_status=status,
        matched_authority_records=matched,
    )


def _authority_record() -> AuthorityRecord:
    return AuthorityRecord(
        authority_id="auth:root:0001",
        authority_version="1",
        issuer_reference=AuthorityPrincipalReference(
            principal_id="prn:issuer:root", principal_kind="issuer"
        ),
        subject_reference=AuthorityPrincipalReference(
            principal_id="prn:attestor:root", principal_kind="subject"
        ),
        status=AuthorityStatus.ACTIVE,
        scopes=(
            AuthorityScope(domain="manifest", operations=["sign"], resources=["*"]),
        ),
        purposes=("purpose:onboarding",),
    )


def _codes(result: AttestationValidationResult) -> set[str]:
    return {reason.code for reason in result.reasons}


# ---------------------------------------------------------------------------
# Result production and the happy path
# ---------------------------------------------------------------------------


def test_valid_input_produces_result() -> None:
    result = _validate()
    assert isinstance(result, AttestationValidationResult)
    assert result.validation_id == "val:0001"
    assert result.attestation_id == "att:0001"
    assert result.attestation_version == "1"


def test_structurally_matching_input_is_valid() -> None:
    result = _validate(
        expected_subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        expected_claim_type=AttestationClaimType.ISSUED_BY,
        subject_reference=AttestationSubjectReference(reference_id="auth:root:0001"),
    )
    assert result.structural_status is AttestationStructuralStatus.VALID


def test_validator_rejects_non_input() -> None:
    with pytest.raises(TypeError):
        DirectAttestationValidator().validate("val:0001")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Structural expectation checks
# ---------------------------------------------------------------------------


def test_expected_subject_type_match_passes() -> None:
    result = _validate(expected_subject_type=AttestationSubjectType.AUTHORITY_RECORD)
    assert result.structural_status is AttestationStructuralStatus.VALID


def test_expected_subject_type_mismatch_is_invalid_with_reason() -> None:
    result = _validate(expected_subject_type=AttestationSubjectType.EVALUATION_RECORD)
    assert result.structural_status is AttestationStructuralStatus.INVALID
    assert "subject_type_mismatch" in _codes(result)


def test_expected_claim_type_match_passes() -> None:
    result = _validate(expected_claim_type=AttestationClaimType.ISSUED_BY)
    assert result.structural_status is AttestationStructuralStatus.VALID


def test_expected_claim_type_mismatch_is_invalid_with_reason() -> None:
    result = _validate(expected_claim_type=AttestationClaimType.REVOKES)
    assert result.structural_status is AttestationStructuralStatus.INVALID
    assert "claim_type_mismatch" in _codes(result)


def test_subject_reference_match_passes_by_identity_subfield() -> None:
    # Match is by reference_id even when the version differs (identity sub-field).
    result = _validate(
        subject_reference=AttestationSubjectReference(
            reference_id="auth:root:0001", reference_version="9"
        )
    )
    assert result.structural_status is AttestationStructuralStatus.VALID


def test_subject_reference_mismatch_is_invalid_with_reason() -> None:
    result = _validate(
        subject_reference=AttestationSubjectReference(reference_id="auth:other")
    )
    assert result.structural_status is AttestationStructuralStatus.INVALID
    assert "subject_reference_mismatch" in _codes(result)


def test_declared_purpose_match_passes() -> None:
    result = _validate(declared_purpose="purpose:onboarding")
    assert result.structural_status is AttestationStructuralStatus.VALID


def test_declared_purpose_mismatch_is_invalid_with_reason() -> None:
    result = _validate(declared_purpose="purpose:reporting")
    assert result.structural_status is AttestationStructuralStatus.INVALID
    assert "declared_purpose_mismatch" in _codes(result)


def test_declared_jurisdiction_match_passes() -> None:
    result = _validate(
        attestation=_attestation(declared_jurisdiction="jur:eu"),
        declared_jurisdiction="jur:eu",
    )
    assert result.structural_status is AttestationStructuralStatus.VALID


def test_required_jurisdiction_missing_on_attestation_is_indeterminate() -> None:
    result = _validate(declared_jurisdiction="jur:eu")  # attestation has none
    assert result.structural_status is AttestationStructuralStatus.INDETERMINATE
    assert "declared_jurisdiction_missing_on_attestation" in _codes(result)


def test_declared_jurisdiction_mismatch_is_invalid_with_reason() -> None:
    result = _validate(
        attestation=_attestation(declared_jurisdiction="jur:us"),
        declared_jurisdiction="jur:eu",
    )
    assert result.structural_status is AttestationStructuralStatus.INVALID
    assert "declared_jurisdiction_mismatch" in _codes(result)


def test_invalid_dominates_indeterminate() -> None:
    # A hard invalidity (claim mismatch) dominates a jurisdiction indeterminacy.
    result = _validate(
        expected_claim_type=AttestationClaimType.REVOKES,
        declared_jurisdiction="jur:eu",  # attestation has none -> indeterminate
    )
    assert result.structural_status is AttestationStructuralStatus.INVALID


# ---------------------------------------------------------------------------
# Absent expectations are not inferred
# ---------------------------------------------------------------------------


def test_absent_expectations_do_not_infer_failure() -> None:
    # Only the required declared_purpose is set; everything else absent -> valid.
    result = _validate()
    assert result.structural_status is AttestationStructuralStatus.VALID
    codes = _codes(result)
    assert "subject_type_mismatch" not in codes
    assert "claim_type_mismatch" not in codes
    assert "subject_reference_mismatch" not in codes
    assert "declared_jurisdiction_missing_on_attestation" not in codes


# ---------------------------------------------------------------------------
# Lifecycle axis: mirrored, never computed
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", list(AttestationLifecycleStatus))
def test_lifecycle_status_mirrors_attestation(
    status: AttestationLifecycleStatus,
) -> None:
    result = _validate(attestation=_attestation(lifecycle_status=status))
    assert result.lifecycle_status is status


def test_expired_lifecycle_is_not_structural_invalidity() -> None:
    result = _validate(
        attestation=_attestation(lifecycle_status=AttestationLifecycleStatus.EXPIRED)
    )
    assert result.lifecycle_status is AttestationLifecycleStatus.EXPIRED
    assert result.structural_status is AttestationStructuralStatus.VALID


def test_withdrawn_lifecycle_is_not_authority_revocation() -> None:
    result = _validate(
        attestation=_attestation(lifecycle_status=AttestationLifecycleStatus.WITHDRAWN)
    )
    assert result.lifecycle_status is AttestationLifecycleStatus.WITHDRAWN
    # No admitted authority result -> attestor-authority indeterminate, NOT revoked.
    assert result.attestor_authority_status is AuthorityStatus.INDETERMINATE


def test_validator_does_not_compute_expired_from_validity_end() -> None:
    # Stored ACTIVE with a past window, and a reference_time after it: still ACTIVE.
    attestation = _attestation(
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
        validity_start=_T - timedelta(days=365),
        validity_end=_T - timedelta(days=1),
    )
    result = _validate(attestation=attestation, reference_time=_T)
    assert result.lifecycle_status is AttestationLifecycleStatus.ACTIVE


def test_validator_module_reads_no_clock_registry_or_resolver() -> None:
    globals_ = DirectAttestationValidator.validate.__globals__
    assert "datetime" not in globals_
    assert "AttestationRegistry" not in globals_
    assert "AuthorityRecordRegistry" not in globals_
    assert "AttestationQueryEngine" not in globals_
    assert "DirectAuthorityResolver" not in globals_
    assert "CoverageAwareAuthorityResolver" not in globals_


# ---------------------------------------------------------------------------
# Attestor-authority axis
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", list(AuthorityStatus))
def test_admitted_authority_result_maps_to_axis(status: AuthorityStatus) -> None:
    result = _validate(attestor_authority_result=_authority_result(status))
    assert result.attestor_authority_status is status


def test_missing_authority_result_is_indeterminate_with_reason() -> None:
    result = _validate()
    assert result.attestor_authority_status is AuthorityStatus.INDETERMINATE
    assert "attestor_authority_not_resolved" in _codes(result)


def test_active_authority_is_not_trust() -> None:
    result = _validate(
        attestor_authority_result=_authority_result(AuthorityStatus.ACTIVE)
    )
    assert result.attestor_authority_status is AuthorityStatus.ACTIVE
    assert result.trust_status is AttestationTrustStatus.INDETERMINATE


def test_revoked_authority_is_not_automatic_denial() -> None:
    # Revoked attestor authority is represented on its axis; it is not collapsed
    # into a deny/authorize verdict (there is none).
    result = _validate(
        attestor_authority_result=_authority_result(AuthorityStatus.REVOKED)
    )
    assert result.attestor_authority_status is AuthorityStatus.REVOKED
    assert not hasattr(result, "deny")
    assert "authorized" not in result.to_dict()


# ---------------------------------------------------------------------------
# Signature axis
# ---------------------------------------------------------------------------


def test_signature_result_present_is_preserved() -> None:
    sig = RuntimeResult(
        status=ResultStatus.SUCCESS, trace_id="trace:0001", created_at=_T
    )
    result = _validate(signature_verification_result=sig)
    assert result.signature_verification_result is sig


def test_missing_signature_result_does_not_verify() -> None:
    result = _validate()
    assert result.signature_verification_result is None


def test_signature_reference_presence_is_not_verification() -> None:
    from intentics.runtime import AttestationSignatureReference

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
        signature_reference=AttestationSignatureReference(reference="sig:0001"),
    )
    result = _validate(attestation=attestation)
    # A signature reference on the attestation does not populate a verification result.
    assert result.signature_verification_result is None


# ---------------------------------------------------------------------------
# Trust axis and the no-implication rules
# ---------------------------------------------------------------------------


def test_trust_remains_indeterminate() -> None:
    result = _validate(
        expected_subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        attestor_authority_result=_authority_result(AuthorityStatus.ACTIVE),
        signature_verification_result=RuntimeResult(
            status=ResultStatus.SUCCESS, trace_id="trace:0001", created_at=_T
        ),
    )
    # Structurally valid, active authority, verified signature - trust is STILL
    # indeterminate (no trust policy applied).
    assert result.structural_status is AttestationStructuralStatus.VALID
    assert result.attestor_authority_status is AuthorityStatus.ACTIVE
    assert result.trust_status is AttestationTrustStatus.INDETERMINATE


def test_no_axis_implies_trust() -> None:
    result = _validate(
        attestation=_attestation(lifecycle_status=AttestationLifecycleStatus.ACTIVE),
        attestor_authority_result=_authority_result(AuthorityStatus.ACTIVE),
    )
    assert result.trust_status is AttestationTrustStatus.INDETERMINATE


# ---------------------------------------------------------------------------
# Reasons vs errors; no decision surface; no mutation
# ---------------------------------------------------------------------------


def test_mismatches_are_reasons_not_errors() -> None:
    result = _validate(expected_claim_type=AttestationClaimType.REVOKES)
    assert result.structural_status is AttestationStructuralStatus.INVALID
    assert len(result.reasons) >= 1
    assert result.errors == ()


def test_no_decision_or_aggregate_surface() -> None:
    result = _validate()
    data = result.to_dict()
    for forbidden in ("valid_attestation", "allow", "deny", "authorized", "decision"):
        assert forbidden not in data
    for attribute in ("authorize", "allow", "deny", "decide", "enforce", "escalate"):
        assert not hasattr(DirectAttestationValidator(), attribute)


def test_validator_does_not_mutate_input_attestation_or_supporting() -> None:
    attestation = _attestation(lifecycle_status=AttestationLifecycleStatus.WITHDRAWN)
    support = _attestation()
    validation_input = _input(
        attestation=attestation, supporting_attestations=[support]
    )
    DirectAttestationValidator().validate(validation_input)
    assert validation_input.attestation is attestation
    assert attestation.lifecycle_status is AttestationLifecycleStatus.WITHDRAWN
    assert validation_input.supporting_attestations == (support,)
    assert validation_input.declared_purpose == "purpose:onboarding"
