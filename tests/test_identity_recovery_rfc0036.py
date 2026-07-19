"""Direct public Runtime conformance for RFC-0036 Accepted v1.0."""

from __future__ import annotations

from dataclasses import replace

import pytest

from intentics.runtime import (
    AuthenticatorRecord,
    BindingLifecycleStatus,
    ContinuityOutcome,
    ContinuityResolutionInput,
    ContinuityResolver,
    HistoricalArtifactReference,
    HistoricalIdentityOutcome,
    HistoricalIdentityVerifier,
    HistoricalVerificationRequest,
    IdentityArtifact,
    IdentityContinuityResult,
    IdentityLifecycleService,
    IdentityReasonCode,
    IdentityRecord,
    IdentityRecoveryAssuranceEnvelope,
    QuarantineRecord,
    QuarantineRequirement,
    ReconciliationEvaluator,
    ReconciliationOutcome,
    RecoveryApprovalBinding,
    RecoveryApprovalDecision,
    RecoveryEvidenceBinding,
    RecoveryOutcome,
    RecoveryPolicyCore,
    RecoveryRequestCore,
    RecoveryResolutionInput,
    RecoveryResolver,
    ReplacementBinding,
    build_identity_recovery_proof,
    dominant_recovery_outcome,
    identity_reason_outcome,
    verify_identity_artifact,
)

T0 = "2026-01-01T00:00:00Z"
T1 = "2026-01-02T00:00:00Z"
T2 = "2026-01-03T00:00:00Z"


def _identity(subject: str, predecessor: str | None = None) -> IdentityRecord:
    return IdentityRecord(
        schema_identifier="intentics.identity.record.v1",
        supplied_time=T0,
        subject_identifier=subject,
        subject_namespace="person",
        issuer_identity="issuer:1",
        predecessor_identity=predecessor,
    )


def _input(
    decision: RecoveryApprovalDecision = RecoveryApprovalDecision.APPROVE,
) -> RecoveryResolutionInput:
    policy = RecoveryPolicyCore(
        schema_identifier="intentics.identity.recovery-policy.v1",
        supplied_time=T0,
        policy_identifier="p1",
        eligible_methods=("replace_authenticator",),
        evidence_classes=("key",),
        threshold=1,
        required_approval_classes=("operator",),
    )
    request = RecoveryRequestCore(
        schema_identifier="intentics.identity.recovery-request.v1",
        dependency_ids=(policy.artifact_id,),
        supplied_time=T1,
        request_identifier="r1",
        target_identity_record_id="identity:1",
        recovery_policy_id=policy.artifact_id,
        replay_identifier="nonce:1",
    )
    evidence = RecoveryEvidenceBinding(
        schema_identifier="intentics.identity.recovery-evidence.v1",
        dependency_ids=(request.artifact_id,),
        supplied_time=T1,
        request_id=request.artifact_id,
        evidence_class="key",
        source_id="key:1",
        verifier_id="v:1",
        observed_time=T1,
        admissible=True,
        uniqueness_key="u:1",
    )
    approval = RecoveryApprovalBinding(
        schema_identifier="intentics.identity.recovery-approval.v1",
        dependency_ids=(request.artifact_id,),
        supplied_time=T1,
        request_id=request.artifact_id,
        approver_identity="operator:1",
        approval_class="operator",
        approver_admissibility_reference="authority:1",
        decision=decision,
        admissible=True,
    )
    return RecoveryResolutionInput(policy, request, (evidence,), (approval,), (), T1)


def test_rfc0036_reason_registry_is_closed() -> None:
    values = tuple(item.value for item in IdentityReasonCode)
    assert len(values) == 62 == len(set(values))


@pytest.mark.parametrize(
    "reason",
    tuple(IdentityReasonCode),
    ids=lambda reason: reason.value,
)
def test_rfc0036_each_reason_has_exact_enclosing_outcome(
    reason: IdentityReasonCode,
) -> None:
    assert identity_reason_outcome(reason)


def test_rfc0036_artifact_identity_is_deterministic() -> None:
    assert _identity("person:1") == _identity("person:1")
    assert _identity("person:1").artifact_id == _identity("person:1").artifact_id


def test_rfc0036_normative_mutation_changes_identity() -> None:
    assert _identity("person:1").artifact_id != _identity("person:2").artifact_id


def test_rfc0036_executable_payload_is_prohibited() -> None:
    with pytest.raises(ValueError, match="identity_artifact_invalid"):
        IdentityRecord(
            schema_identifier="intentics.identity.record.v1",
            subject_identifier="person:1",
            subject_namespace="person",
            issuer_identity="issuer",
            executable_payload="not allowed",  # type: ignore[arg-type]
        )


def test_rfc0036_unsupported_schema_version_fails_closed() -> None:
    with pytest.raises(ValueError, match="identity_schema_unsupported"):
        IdentityRecord(
            schema_identifier="intentics.identity.record.v1",
            schema_version="2.0",
            subject_identifier="person:1",
            subject_namespace="person",
            issuer_identity="issuer",
        )


def test_rfc0036_enrollment_and_activation_are_new_artifacts() -> None:
    identity = _identity("person:1")
    authenticator = AuthenticatorRecord(
        schema_identifier="intentics.identity.authenticator.v1",
        supplied_time=T0,
        verification_material_digest="digest:key",
        algorithm_suite=("Ed25519",),
        issuer_identity="issuer:1",
    )
    service = IdentityLifecycleService()
    pending = service.enroll_authenticator(
        identity,
        authenticator,
        permitted_purposes=("authentication",),
        evidence_ids=("evidence:enrollment",),
        supplied_time=T1,
    )
    active = service.activate_authenticator(
        pending,
        activation_evidence_ids=("evidence:activation",),
        supplied_time=T2,
    )
    assert pending.status is BindingLifecycleStatus.PENDING
    assert active.status is BindingLifecycleStatus.ACTIVE
    assert pending.artifact_id != active.artifact_id


def test_rfc0036_recovery_approved() -> None:
    assert (
        RecoveryResolver().resolve(_input()).outcome
        is RecoveryOutcome.RECOVERY_APPROVED
    )


def test_rfc0036_denial_veto_precedence() -> None:
    result = RecoveryResolver().resolve(_input(RecoveryApprovalDecision.DENY))
    assert result.outcome is RecoveryOutcome.RECOVERY_NOT_APPROVED
    assert "recovery_approval_denied" in result.reason_codes


def test_rfc0036_invalid_precedes_denial() -> None:
    value = replace(_input(RecoveryApprovalDecision.DENY), replayed=True)
    assert RecoveryResolver().resolve(value).outcome is RecoveryOutcome.INVALID


def test_rfc0036_recovery_precedence_is_exact() -> None:
    assert dominant_recovery_outcome(tuple(RecoveryOutcome)) is RecoveryOutcome.INVALID


def test_rfc0036_missing_policy_is_unresolved() -> None:
    value = _input()
    result = RecoveryResolver().resolve(replace(value, policy=None))
    assert result.outcome is RecoveryOutcome.UNRESOLVED
    assert result.reason_codes == ("recovery_policy_missing",)


def _continuity() -> tuple[IdentityRecord, IdentityRecord, IdentityContinuityResult]:
    original = _identity("person:1")
    replacement = _identity("person:1:new", original.artifact_id)
    recovery = RecoveryResolver().resolve(_input())
    binding = ReplacementBinding(
        schema_identifier="intentics.identity.replacement.v1",
        dependency_ids=(original.artifact_id, recovery.artifact_id),
        supplied_time=T2,
        original_identity_record_id=original.artifact_id,
        original_binding_id="old",
        replacement_record_id=replacement.artifact_id,
        replacement_binding_id="new",
        recovery_resolution_id=recovery.artifact_id,
        external_statuses=("pending",),
    )
    result = ContinuityResolver().resolve(
        ContinuityResolutionInput(
            original,
            replacement,
            (original, replacement),
            recovery,
            binding,
            T2,
        )
    )
    return original, replacement, result


def test_rfc0036_continuity_and_quarantine_are_orthogonal() -> None:
    result = _continuity()[-1]
    assert result.outcome is ContinuityOutcome.CONTINUITY_ESTABLISHED
    assert result.quarantine_requirement is QuarantineRequirement.REQUIRED


def test_rfc0036_authority_reactivation_is_prohibited() -> None:
    original = _identity("person:1")
    replacement = _identity("person:2", original.artifact_id)
    recovery = RecoveryResolver().resolve(_input())
    binding = ReplacementBinding(
        schema_identifier="intentics.identity.replacement.v1",
        supplied_time=T2,
        original_identity_record_id=original.artifact_id,
        replacement_record_id=replacement.artifact_id,
        recovery_resolution_id=recovery.artifact_id,
    )
    result = ContinuityResolver().resolve(
        ContinuityResolutionInput(
            original,
            replacement,
            (original, replacement),
            recovery,
            binding,
            T2,
            attempts_authority_reactivation=True,
        )
    )
    assert result.outcome is ContinuityOutcome.CONTINUITY_NOT_ESTABLISHED


def test_rfc0036_reconciliation_complete() -> None:
    continuity = _continuity()[-1]
    quarantine = QuarantineRecord(
        schema_identifier="intentics.identity.quarantine.v1",
        supplied_time=T2,
        continuity_result_id=continuity.artifact_id,
        required_reevaluations=("authority",),
    )
    result = ReconciliationEvaluator().evaluate(
        quarantine, completed_checks=("authority",), supplied_time=T2
    )
    assert result.outcome is ReconciliationOutcome.RECONCILED
    assert result.release_eligible


def test_rfc0036_reconciliation_incomplete_cannot_release() -> None:
    continuity = _continuity()[-1]
    quarantine = QuarantineRecord(
        schema_identifier="intentics.identity.quarantine.v1",
        supplied_time=T2,
        continuity_result_id=continuity.artifact_id,
        required_reevaluations=("authority",),
    )
    result = ReconciliationEvaluator().evaluate(
        quarantine, completed_checks=(), supplied_time=T2
    )
    assert result.outcome is ReconciliationOutcome.NOT_RECONCILED
    assert not result.release_eligible


class _Store:
    def __init__(self, values: tuple[IdentityArtifact, ...]) -> None:
        self.values = {item.artifact_id: item for item in values}

    def load(self, artifact_id: str) -> IdentityArtifact | None:
        return self.values.get(artifact_id)


def test_rfc0036_history_loads_exact_original() -> None:
    identity = _identity("person:1")
    ref = HistoricalArtifactReference(
        identity.artifact_id,
        identity.digest,
        identity.schema_identifier,
        identity.canonicalization_contract,
        identity.dependency_ids,
    )
    result = HistoricalIdentityVerifier().verify(
        HistoricalVerificationRequest((ref,), T2), _Store((identity,))
    )
    assert result.outcome is HistoricalIdentityOutcome.VERIFIED


def test_rfc0036_history_reports_all_missing() -> None:
    refs = tuple(
        HistoricalArtifactReference(
            f"missing:{index}", "bad", "schema", "intentics-rfc0036-json-sha256-v1"
        )
        for index in range(3)
    )
    result = HistoricalIdentityVerifier().verify(
        HistoricalVerificationRequest(refs, T2), _Store(())
    )
    assert result.outcome is HistoricalIdentityOutcome.UNRESOLVED
    assert len(result.missing_artifact_ids) == 3


def test_rfc0036_history_reports_corruption() -> None:
    identity = _identity("person:1")
    ref = HistoricalArtifactReference(
        identity.artifact_id,
        "bad",
        identity.schema_identifier,
        identity.canonicalization_contract,
    )
    result = HistoricalIdentityVerifier().verify(
        HistoricalVerificationRequest((ref,), T2), _Store((identity,))
    )
    assert result.outcome is HistoricalIdentityOutcome.REJECTED
    assert result.corrupt_artifact_ids == (identity.artifact_id,)


def test_rfc0036_artifact_verifier_separates_digest() -> None:
    identity = _identity("person:1")
    assert verify_identity_artifact(
        identity,
        expected_id=identity.artifact_id,
        expected_digest="bad",
    ) == (False, ("identity_digest_mismatch",))


def test_rfc0036_proof_precedes_assurance() -> None:
    proof = build_identity_recovery_proof(
        schema_identifier="intentics.identity.proof.v1",
        supplied_time=T2,
        identity_record_id="identity:1",
        recovery_resolution_id="recovery:1",
        replacement_binding_id="replacement:1",
        continuity_result_id="continuity:1",
        outcome="verified",
    )
    envelope = IdentityRecoveryAssuranceEnvelope(
        schema_identifier="intentics.identity.assurance.v1",
        dependency_ids=(proof.artifact_id,),
        supplied_time=T2,
        proof_core_id=proof.artifact_id,
        verifier_identity="verifier:1",
    )
    assert envelope.proof_core_id == proof.artifact_id
    assert envelope.artifact_id != proof.artifact_id
