"""RFC-0036 identity continuity, lifecycle, recovery, proof, and history.

The module is private by location; all supported names are re-exported through
``intentics.runtime``.  Services consume supplied immutable artifacts and supplied
time only.  They infer no identity or authority, read no clock, issue no n[act], and
perform no connector or external effect.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass, replace
from enum import Enum
from typing import Protocol, TypeAlias

RFC_0036_CONTRACT_VERSION = "1.0"
IDENTITY_CANONICALIZATION_V1 = "intentics-rfc0036-json-sha256-v1"


class IdentityReasonCode(str, Enum):
    IDENTITY_ARTIFACT_INVALID = "identity_artifact_invalid"
    IDENTITY_SCHEMA_UNSUPPORTED = "identity_schema_unsupported"
    IDENTITY_FEATURE_UNSUPPORTED = "identity_feature_unsupported"
    IDENTITY_DIGEST_MISMATCH = "identity_digest_mismatch"
    IDENTITY_DEPENDENCY_MISSING = "identity_dependency_missing"
    IDENTITY_DEPENDENCY_MISMATCH = "identity_dependency_mismatch"
    IDENTITY_LINEAGE_CYCLE = "identity_lineage_cycle"
    IDENTITY_LINEAGE_AMBIGUOUS = "identity_lineage_ambiguous"
    IDENTITY_NAMESPACE_MISMATCH = "identity_namespace_mismatch"
    AUTHENTICATOR_BINDING_MISSING = "authenticator_binding_missing"
    AUTHENTICATOR_BINDING_INACTIVE = "authenticator_binding_inactive"
    AUTHENTICATOR_BINDING_EXPIRED = "authenticator_binding_expired"
    AUTHENTICATOR_BINDING_SUSPENDED = "authenticator_binding_suspended"
    AUTHENTICATOR_BINDING_REVOKED = "authenticator_binding_revoked"
    AUTHENTICATOR_BINDING_COMPROMISED = "authenticator_binding_compromised"
    AUTHENTICATOR_REPLACEMENT_INVALID = "authenticator_replacement_invalid"
    DEVICE_BINDING_MISSING = "device_binding_missing"
    DEVICE_BINDING_INACTIVE = "device_binding_inactive"
    DEVICE_BINDING_EXPIRED = "device_binding_expired"
    DEVICE_BINDING_SUSPENDED = "device_binding_suspended"
    DEVICE_BINDING_REVOKED = "device_binding_revoked"
    DEVICE_BINDING_COMPROMISED = "device_binding_compromised"
    DEVICE_ATTESTATION_UNRESOLVED = "device_attestation_unresolved"
    IDENTITY_COMPROMISE_UNRESOLVED = "identity_compromise_unresolved"
    RECOVERY_POLICY_MISSING = "recovery_policy_missing"
    RECOVERY_POLICY_NOT_PREDATING_REQUEST = "recovery_policy_not_predating_request"
    RECOVERY_POLICY_MISMATCH = "recovery_policy_mismatch"
    RECOVERY_METHOD_UNSUPPORTED = "recovery_method_unsupported"
    RECOVERY_EVIDENCE_MISSING = "recovery_evidence_missing"
    RECOVERY_EVIDENCE_INVALID = "recovery_evidence_invalid"
    RECOVERY_EVIDENCE_EXPIRED = "recovery_evidence_expired"
    RECOVERY_EVIDENCE_DUPLICATE = "recovery_evidence_duplicate"
    RECOVERY_EVIDENCE_NOT_INDEPENDENT = "recovery_evidence_not_independent"
    RECOVERY_EVIDENCE_COMPROMISED = "recovery_evidence_compromised"
    RECOVERY_THRESHOLD_NOT_MET = "recovery_threshold_not_met"
    RECOVERY_APPROVAL_MISSING = "recovery_approval_missing"
    RECOVERY_APPROVAL_INVALID = "recovery_approval_invalid"
    RECOVERY_APPROVAL_DENIED = "recovery_approval_denied"
    RECOVERY_APPROVER_NOT_ADMISSIBLE = "recovery_approver_not_admissible"
    RECOVERY_RETRY_LIMIT_EXCEEDED = "recovery_retry_limit_exceeded"
    RECOVERY_COOLDOWN_ACTIVE = "recovery_cooldown_active"
    RECOVERY_REQUEST_INVALID = "recovery_request_invalid"
    RECOVERY_REQUEST_REPLAYED = "recovery_request_replayed"
    REPLACEMENT_BINDING_MISSING = "replacement_binding_missing"
    REPLACEMENT_BINDING_INVALID = "replacement_binding_invalid"
    REPLACEMENT_IDENTITY_REUSED = "replacement_identity_reused"
    REPLACEMENT_KEY_SUBSTITUTION = "replacement_key_substitution"
    CONTINUITY_NOT_ESTABLISHED = "continuity_not_established"
    CONTINUITY_UNRESOLVED = "continuity_unresolved"
    QUARANTINE_REQUIRED = "quarantine_required"
    QUARANTINE_ACTIVE = "quarantine_active"
    RECONCILIATION_REQUIRED = "reconciliation_required"
    RECONCILIATION_INCOMPLETE = "reconciliation_incomplete"
    AUTHORITY_REACTIVATION_PROHIBITED = "authority_reactivation_prohibited"
    USAGE_STATE_RESET_PROHIBITED = "usage_state_reset_prohibited"
    HISTORICAL_SIGNATURE_KEY_MISMATCH = "historical_signature_key_mismatch"
    HISTORICAL_IDENTITY_ARTIFACT_MISSING = "historical_identity_artifact_missing"
    HISTORICAL_IDENTITY_ARTIFACT_CORRUPT = "historical_identity_artifact_corrupt"
    IDENTITY_RECOVERY_PROOF_DIGEST_MISMATCH = "identity_recovery_proof_digest_mismatch"
    IDENTITY_RECOVERY_PROOF_TAMPERED = "identity_recovery_proof_tampered"
    IDENTITY_DISCLOSURE_VIOLATION = "identity_disclosure_violation"
    IDENTITY_RETENTION_PROFILE_UNSUPPORTED = "identity_retention_profile_unsupported"


class BindingLifecycleStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REVOKED = "revoked"
    EXPIRED = "expired"
    REPLACED = "replaced"
    COMPROMISED = "compromised"
    INDETERMINATE = "indeterminate"


class AuthenticationStatus(str, Enum):
    AUTHENTICATED = "authenticated"
    NOT_AUTHENTICATED = "not_authenticated"
    INDETERMINATE = "indeterminate"
    UNSUPPORTED = "unsupported"
    INVALID = "invalid"


class RecoveryApprovalDecision(str, Enum):
    APPROVE = "approve"
    DENY = "deny"
    INDETERMINATE = "indeterminate"


class RecoveryOutcome(str, Enum):
    RECOVERY_APPROVED = "recovery_approved"
    RECOVERY_NOT_APPROVED = "recovery_not_approved"
    ADDITIONAL_EVIDENCE_REQUIRED = "additional_evidence_required"
    UNSUPPORTED = "unsupported"
    INVALID = "invalid"
    UNRESOLVED = "unresolved"


class ContinuityOutcome(str, Enum):
    CONTINUITY_ESTABLISHED = "continuity_established"
    CONTINUITY_NOT_ESTABLISHED = "continuity_not_established"
    UNSUPPORTED = "unsupported"
    INVALID = "invalid"
    UNRESOLVED = "unresolved"


class QuarantineRequirement(str, Enum):
    REQUIRED = "required"
    NOT_REQUIRED = "not_required"


class ReconciliationOutcome(str, Enum):
    RECONCILED = "reconciled"
    NOT_RECONCILED = "not_reconciled"
    UNSUPPORTED = "unsupported"
    INVALID = "invalid"
    UNRESOLVED = "unresolved"


class HistoricalIdentityOutcome(str, Enum):
    VERIFIED = "verified"
    REJECTED = "rejected"
    UNRESOLVED = "unresolved"


_INVALID_RECOVERY_REASONS = frozenset(
    {
        IdentityReasonCode.IDENTITY_ARTIFACT_INVALID,
        IdentityReasonCode.IDENTITY_DIGEST_MISMATCH,
        IdentityReasonCode.IDENTITY_DEPENDENCY_MISMATCH,
        IdentityReasonCode.IDENTITY_LINEAGE_CYCLE,
        IdentityReasonCode.IDENTITY_LINEAGE_AMBIGUOUS,
        IdentityReasonCode.IDENTITY_NAMESPACE_MISMATCH,
        IdentityReasonCode.AUTHENTICATOR_REPLACEMENT_INVALID,
        IdentityReasonCode.RECOVERY_POLICY_NOT_PREDATING_REQUEST,
        IdentityReasonCode.RECOVERY_POLICY_MISMATCH,
        IdentityReasonCode.RECOVERY_EVIDENCE_INVALID,
        IdentityReasonCode.RECOVERY_EVIDENCE_DUPLICATE,
        IdentityReasonCode.RECOVERY_APPROVAL_INVALID,
        IdentityReasonCode.RECOVERY_REQUEST_INVALID,
        IdentityReasonCode.RECOVERY_REQUEST_REPLAYED,
        IdentityReasonCode.IDENTITY_DISCLOSURE_VIOLATION,
    }
)
_UNSUPPORTED_RECOVERY_REASONS = frozenset(
    {
        IdentityReasonCode.IDENTITY_SCHEMA_UNSUPPORTED,
        IdentityReasonCode.IDENTITY_FEATURE_UNSUPPORTED,
        IdentityReasonCode.RECOVERY_METHOD_UNSUPPORTED,
        IdentityReasonCode.IDENTITY_RETENTION_PROFILE_UNSUPPORTED,
    }
)
_NOT_APPROVED_REASONS = frozenset(
    {
        IdentityReasonCode.AUTHENTICATOR_BINDING_INACTIVE,
        IdentityReasonCode.AUTHENTICATOR_BINDING_EXPIRED,
        IdentityReasonCode.AUTHENTICATOR_BINDING_SUSPENDED,
        IdentityReasonCode.AUTHENTICATOR_BINDING_REVOKED,
        IdentityReasonCode.AUTHENTICATOR_BINDING_COMPROMISED,
        IdentityReasonCode.DEVICE_BINDING_INACTIVE,
        IdentityReasonCode.DEVICE_BINDING_EXPIRED,
        IdentityReasonCode.DEVICE_BINDING_SUSPENDED,
        IdentityReasonCode.DEVICE_BINDING_REVOKED,
        IdentityReasonCode.DEVICE_BINDING_COMPROMISED,
        IdentityReasonCode.RECOVERY_EVIDENCE_EXPIRED,
        IdentityReasonCode.RECOVERY_EVIDENCE_COMPROMISED,
        IdentityReasonCode.RECOVERY_APPROVAL_DENIED,
        IdentityReasonCode.RECOVERY_RETRY_LIMIT_EXCEEDED,
        IdentityReasonCode.RECOVERY_COOLDOWN_ACTIVE,
    }
)
_UNRESOLVED_RECOVERY_REASONS = frozenset(
    {
        IdentityReasonCode.IDENTITY_DEPENDENCY_MISSING,
        IdentityReasonCode.AUTHENTICATOR_BINDING_MISSING,
        IdentityReasonCode.DEVICE_BINDING_MISSING,
        IdentityReasonCode.DEVICE_ATTESTATION_UNRESOLVED,
        IdentityReasonCode.IDENTITY_COMPROMISE_UNRESOLVED,
        IdentityReasonCode.RECOVERY_POLICY_MISSING,
        IdentityReasonCode.RECOVERY_APPROVER_NOT_ADMISSIBLE,
    }
)
_ADDITIONAL_EVIDENCE_REASONS = frozenset(
    {
        IdentityReasonCode.RECOVERY_EVIDENCE_MISSING,
        IdentityReasonCode.RECOVERY_EVIDENCE_NOT_INDEPENDENT,
        IdentityReasonCode.RECOVERY_THRESHOLD_NOT_MET,
        IdentityReasonCode.RECOVERY_APPROVAL_MISSING,
    }
)


def identity_reason_outcome(reason: IdentityReasonCode) -> str:
    """Return the exact enclosing RFC-0036 outcome for one closed reason code."""
    if reason in _INVALID_RECOVERY_REASONS:
        return RecoveryOutcome.INVALID.value
    if reason in _UNSUPPORTED_RECOVERY_REASONS:
        return RecoveryOutcome.UNSUPPORTED.value
    if reason in _NOT_APPROVED_REASONS:
        return RecoveryOutcome.RECOVERY_NOT_APPROVED.value
    if reason in _UNRESOLVED_RECOVERY_REASONS:
        return RecoveryOutcome.UNRESOLVED.value
    if reason in _ADDITIONAL_EVIDENCE_REASONS:
        return RecoveryOutcome.ADDITIONAL_EVIDENCE_REQUIRED.value
    continuity = {
        IdentityReasonCode.REPLACEMENT_BINDING_MISSING: ContinuityOutcome.UNRESOLVED,
        IdentityReasonCode.REPLACEMENT_BINDING_INVALID: ContinuityOutcome.INVALID,
        IdentityReasonCode.REPLACEMENT_IDENTITY_REUSED: ContinuityOutcome.INVALID,
        IdentityReasonCode.REPLACEMENT_KEY_SUBSTITUTION: ContinuityOutcome.INVALID,
        IdentityReasonCode.CONTINUITY_NOT_ESTABLISHED: (
            ContinuityOutcome.CONTINUITY_NOT_ESTABLISHED
        ),
        IdentityReasonCode.CONTINUITY_UNRESOLVED: ContinuityOutcome.UNRESOLVED,
        IdentityReasonCode.AUTHORITY_REACTIVATION_PROHIBITED: (
            ContinuityOutcome.CONTINUITY_NOT_ESTABLISHED
        ),
        IdentityReasonCode.USAGE_STATE_RESET_PROHIBITED: (
            ContinuityOutcome.CONTINUITY_NOT_ESTABLISHED
        ),
        IdentityReasonCode.HISTORICAL_SIGNATURE_KEY_MISMATCH: ContinuityOutcome.INVALID,
    }
    if reason in continuity:
        return continuity[reason].value
    if reason is IdentityReasonCode.QUARANTINE_REQUIRED:
        return "continuity_established+quarantine_required"
    if reason in {
        IdentityReasonCode.QUARANTINE_ACTIVE,
        IdentityReasonCode.RECONCILIATION_REQUIRED,
    }:
        return "continuity_established+restriction"
    if reason is IdentityReasonCode.RECONCILIATION_INCOMPLETE:
        return ReconciliationOutcome.NOT_RECONCILED.value
    if reason is IdentityReasonCode.HISTORICAL_IDENTITY_ARTIFACT_MISSING:
        return HistoricalIdentityOutcome.UNRESOLVED.value
    if reason in {
        IdentityReasonCode.HISTORICAL_IDENTITY_ARTIFACT_CORRUPT,
        IdentityReasonCode.IDENTITY_RECOVERY_PROOF_DIGEST_MISMATCH,
        IdentityReasonCode.IDENTITY_RECOVERY_PROOF_TAMPERED,
    }:
        return HistoricalIdentityOutcome.REJECTED.value
    raise ValueError(f"unmapped RFC-0036 reason code: {reason.value}")


def _normal(value: object) -> object:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, tuple):
        return [_normal(item) for item in value]
    if isinstance(value, frozenset):
        return sorted((_normal(item) for item in value), key=repr)
    if isinstance(value, dict):
        return {str(key): _normal(item) for key, item in value.items()}
    return value


def _canonical_body(artifact: _IdentityArtifactBase) -> bytes:
    body = asdict(artifact)
    body.pop("signature", None)
    return json.dumps(
        _normal(body), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


@dataclass(frozen=True, slots=True)
class _IdentityArtifactBase:
    """Private implementation helper for common immutable RFC-0036 fields."""

    schema_identifier: str
    schema_version: str = RFC_0036_CONTRACT_VERSION
    dependency_ids: tuple[str, ...] = ()
    supplied_time: str = "1970-01-01T00:00:00Z"
    provenance: tuple[str, ...] = ()
    canonicalization_contract: str = IDENTITY_CANONICALIZATION_V1
    executable_payload: None = None

    def __post_init__(self) -> None:
        if not self.schema_identifier or not self.supplied_time:
            raise ValueError("schema_identifier and supplied_time are required")
        if self.schema_version != RFC_0036_CONTRACT_VERSION:
            raise ValueError(IdentityReasonCode.IDENTITY_SCHEMA_UNSUPPORTED.value)
        if self.canonicalization_contract != IDENTITY_CANONICALIZATION_V1:
            raise ValueError(IdentityReasonCode.IDENTITY_FEATURE_UNSUPPORTED.value)
        if self.executable_payload is not None:
            raise ValueError(IdentityReasonCode.IDENTITY_ARTIFACT_INVALID.value)
        if len(self.dependency_ids) != len(set(self.dependency_ids)):
            raise ValueError(IdentityReasonCode.IDENTITY_DEPENDENCY_MISMATCH.value)

    @property
    def digest(self) -> str:
        return hashlib.sha256(_canonical_body(self)).hexdigest()

    @property
    def artifact_id(self) -> str:
        return f"id36:{self.digest}"


@dataclass(frozen=True, slots=True)
class IdentityRecord(_IdentityArtifactBase):
    subject_identifier: str = ""
    subject_namespace: str = ""
    identity_class: str = "person"
    issuer_identity: str = ""
    issuer_authority_reference: str | None = None
    predecessor_identity: str | None = None
    lineage_reason: str | None = None
    supported_authenticator_profiles: tuple[str, ...] = ()
    supported_recovery_profiles: tuple[str, ...] = ()
    disclosure_profile_references: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        super(IdentityRecord, self).__post_init__()
        if not self.subject_identifier or not self.subject_namespace:
            raise ValueError(IdentityReasonCode.IDENTITY_ARTIFACT_INVALID.value)
        if self.predecessor_identity == self.artifact_id:
            raise ValueError(IdentityReasonCode.IDENTITY_LINEAGE_CYCLE.value)


@dataclass(frozen=True, slots=True)
class AuthenticatorRecord(_IdentityArtifactBase):
    authenticator_class: str = "public_key"
    verification_material_digest: str = ""
    algorithm_suite: tuple[str, ...] = ()
    implementation_class: str = "software"
    issuer_identity: str = ""
    status: BindingLifecycleStatus = BindingLifecycleStatus.PENDING
    valid_until: str | None = None
    compromise_sensitivity: str = "standard"
    replacement_policy: str = "new_identity_required"


@dataclass(frozen=True, slots=True)
class AuthenticatorBinding(_IdentityArtifactBase):
    identity_record_id: str = ""
    authenticator_record_id: str = ""
    permitted_purposes: tuple[str, ...] = ()
    enrollment_evidence_ids: tuple[str, ...] = ()
    activation_requirement_ids: tuple[str, ...] = ()
    valid_from: str = ""
    valid_until: str | None = None
    status: BindingLifecycleStatus = BindingLifecycleStatus.PENDING
    revocation_fact_ids: tuple[str, ...] = ()
    suspension_fact_ids: tuple[str, ...] = ()
    device_constraints: tuple[str, ...] = ()
    disclosure_profile: str = "minimal"


@dataclass(frozen=True, slots=True)
class DeviceRecord(_IdentityArtifactBase):
    device_instance_id: str = ""
    hardware_identity_digest: str | None = None
    attestation_reference_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class DeviceBinding(_IdentityArtifactBase):
    identity_record_id: str = ""
    device_record_id: str = ""
    authenticator_binding_ids: tuple[str, ...] = ()
    supported_operations: tuple[str, ...] = ()
    attestation_reference_ids: tuple[str, ...] = ()
    enrollment_state: str = "pending"
    activation_state: str = "pending"
    valid_until: str | None = None
    status: BindingLifecycleStatus = BindingLifecycleStatus.PENDING
    disclosure_profile: str = "minimal"


@dataclass(frozen=True, slots=True)
class AuthenticationEventBinding(_IdentityArtifactBase):
    identity_record_id: str = ""
    authenticator_binding_id: str = ""
    device_binding_id: str | None = None
    challenge_identity: str = ""
    verifier_identity: str = ""
    verification_result: AuthenticationStatus = AuthenticationStatus.INDETERMINATE
    assurance_reference_ids: tuple[str, ...] = ()
    replay_identifier: str = ""


@dataclass(frozen=True, slots=True)
class CompromiseReport(_IdentityArtifactBase):
    target_artifact_id: str = ""
    target_class: str = ""
    reporter_identity: str = ""
    reporter_admissibility_reference: str = ""
    compromise_class: str = "suspected"
    observed_time: str = ""
    evidence_reference_ids: tuple[str, ...] = ()
    confidence: str = "indeterminate"
    affected_descendant_classes: tuple[str, ...] = ()
    containment_request_ids: tuple[str, ...] = ()
    status: BindingLifecycleStatus = BindingLifecycleStatus.INDETERMINATE


@dataclass(frozen=True, slots=True)
class LifecycleVerificationResult:
    status: AuthenticationStatus
    reason_codes: tuple[str, ...]
    artifact_id: str
    supplied_time: str


@dataclass(frozen=True, slots=True)
class CompromiseEvaluationResult:
    resolved: bool
    current_inadmissible_artifact_ids: tuple[str, ...]
    historically_valid_artifact_ids: tuple[str, ...]
    containment_request_ids: tuple[str, ...]
    reason_codes: tuple[str, ...]
    supplied_time: str


class IdentityLifecycleService:
    """Canonical enrollment, activation, event, and compromise lifecycle service."""

    def enroll_authenticator(
        self,
        identity: IdentityRecord,
        authenticator: AuthenticatorRecord,
        *,
        permitted_purposes: Sequence[str],
        evidence_ids: Sequence[str],
        supplied_time: str,
    ) -> AuthenticatorBinding:
        if authenticator.status not in {
            BindingLifecycleStatus.PENDING,
            BindingLifecycleStatus.ACTIVE,
        }:
            raise ValueError(IdentityReasonCode.AUTHENTICATOR_BINDING_INACTIVE.value)
        return AuthenticatorBinding(
            schema_identifier="intentics.identity.authenticator-binding.v1",
            dependency_ids=(identity.artifact_id, authenticator.artifact_id),
            supplied_time=supplied_time,
            provenance=("intentics.runtime.IdentityLifecycleService/1.0",),
            identity_record_id=identity.artifact_id,
            authenticator_record_id=authenticator.artifact_id,
            permitted_purposes=tuple(permitted_purposes),
            enrollment_evidence_ids=tuple(evidence_ids),
            activation_requirement_ids=("activation_evidence",),
            valid_from=supplied_time,
            status=BindingLifecycleStatus.PENDING,
        )

    def activate_authenticator(
        self,
        binding: AuthenticatorBinding,
        *,
        activation_evidence_ids: Sequence[str],
        supplied_time: str,
    ) -> AuthenticatorBinding:
        if binding.status is not BindingLifecycleStatus.PENDING:
            raise ValueError(IdentityReasonCode.AUTHENTICATOR_BINDING_INACTIVE.value)
        if not activation_evidence_ids:
            raise ValueError(IdentityReasonCode.IDENTITY_DEPENDENCY_MISSING.value)
        return replace(
            binding,
            dependency_ids=(*binding.dependency_ids, *activation_evidence_ids),
            supplied_time=supplied_time,
            provenance=("intentics.runtime.IdentityLifecycleService/1.0",),
            activation_requirement_ids=tuple(activation_evidence_ids),
            status=BindingLifecycleStatus.ACTIVE,
        )

    def enroll_device(
        self,
        identity: IdentityRecord,
        device: DeviceRecord,
        authenticator_bindings: Sequence[AuthenticatorBinding],
        *,
        supplied_time: str,
    ) -> DeviceBinding:
        return DeviceBinding(
            schema_identifier="intentics.identity.device-binding.v1",
            dependency_ids=(
                identity.artifact_id,
                device.artifact_id,
                *(item.artifact_id for item in authenticator_bindings),
            ),
            supplied_time=supplied_time,
            provenance=("intentics.runtime.IdentityLifecycleService/1.0",),
            identity_record_id=identity.artifact_id,
            device_record_id=device.artifact_id,
            authenticator_binding_ids=tuple(
                item.artifact_id for item in authenticator_bindings
            ),
            enrollment_state="enrolled",
            activation_state="pending",
            status=BindingLifecycleStatus.PENDING,
        )

    def verify_event(
        self,
        event: AuthenticationEventBinding,
        *,
        expected_challenge_id: str,
        observed_replay_ids: frozenset[str],
        authenticator_status: BindingLifecycleStatus,
        device_status: BindingLifecycleStatus | None,
        supplied_time: str,
    ) -> LifecycleVerificationResult:
        reasons: list[str] = []
        status = event.verification_result
        if event.challenge_identity != expected_challenge_id:
            reasons.append(IdentityReasonCode.IDENTITY_DEPENDENCY_MISMATCH.value)
            status = AuthenticationStatus.INVALID
        if event.replay_identifier in observed_replay_ids:
            reasons.append(IdentityReasonCode.RECOVERY_REQUEST_REPLAYED.value)
            status = AuthenticationStatus.INVALID
        status_reason = {
            BindingLifecycleStatus.SUSPENDED: (
                IdentityReasonCode.AUTHENTICATOR_BINDING_SUSPENDED
            ),
            BindingLifecycleStatus.REVOKED: (
                IdentityReasonCode.AUTHENTICATOR_BINDING_REVOKED
            ),
            BindingLifecycleStatus.EXPIRED: (
                IdentityReasonCode.AUTHENTICATOR_BINDING_EXPIRED
            ),
            BindingLifecycleStatus.COMPROMISED: (
                IdentityReasonCode.AUTHENTICATOR_BINDING_COMPROMISED
            ),
            BindingLifecycleStatus.INDETERMINATE: (
                IdentityReasonCode.IDENTITY_COMPROMISE_UNRESOLVED
            ),
        }.get(authenticator_status)
        if status_reason is not None:
            reasons.append(status_reason.value)
            status = (
                AuthenticationStatus.INDETERMINATE
                if authenticator_status is BindingLifecycleStatus.INDETERMINATE
                else AuthenticationStatus.NOT_AUTHENTICATED
            )
        if device_status is BindingLifecycleStatus.INDETERMINATE:
            reasons.append(IdentityReasonCode.DEVICE_ATTESTATION_UNRESOLVED.value)
            status = AuthenticationStatus.INDETERMINATE
        return LifecycleVerificationResult(
            status, tuple(dict.fromkeys(reasons)), event.artifact_id, supplied_time
        )

    def evaluate_compromise(
        self,
        report: CompromiseReport,
        *,
        descendant_artifact_ids: Sequence[str],
        supplied_time: str,
    ) -> CompromiseEvaluationResult:
        if report.status is BindingLifecycleStatus.INDETERMINATE:
            return CompromiseEvaluationResult(
                False,
                tuple(descendant_artifact_ids),
                tuple(descendant_artifact_ids),
                report.containment_request_ids,
                (IdentityReasonCode.IDENTITY_COMPROMISE_UNRESOLVED.value,),
                supplied_time,
            )
        inadmissible = (
            (report.target_artifact_id, *descendant_artifact_ids)
            if report.status is BindingLifecycleStatus.COMPROMISED
            else ()
        )
        return CompromiseEvaluationResult(
            True,
            tuple(inadmissible),
            (report.target_artifact_id, *descendant_artifact_ids),
            report.containment_request_ids,
            (),
            supplied_time,
        )


@dataclass(frozen=True, slots=True)
class RecoveryPolicyCore(_IdentityArtifactBase):
    policy_identifier: str = ""
    subject_class: str = "person"
    eligible_methods: tuple[str, ...] = ()
    prohibited_methods: tuple[str, ...] = ()
    evidence_classes: tuple[str, ...] = ()
    independence_rules: tuple[str, ...] = ()
    threshold: int = 1
    required_approval_classes: tuple[str, ...] = ()
    denial_veto: bool = True
    disqualifying_compromise_classes: tuple[str, ...] = ()
    valid_until: str | None = None
    retry_limit: int = 3
    cooldown_profile: str | None = None
    quarantine_profile: str = "default"
    replacement_constraints: tuple[str, ...] = ()
    reconciliation_requirements: tuple[str, ...] = ()
    privacy_profile: str = "minimal"
    retention_profile: str = "bounded"
    supported: bool = True

    def __post_init__(self) -> None:
        super(RecoveryPolicyCore, self).__post_init__()
        if self.threshold < 1 or self.retry_limit < 1:
            raise ValueError(IdentityReasonCode.IDENTITY_ARTIFACT_INVALID.value)


@dataclass(frozen=True, slots=True)
class RecoveryRequestCore(_IdentityArtifactBase):
    request_identifier: str = ""
    target_identity_record_id: str = ""
    affected_authenticator_binding_ids: tuple[str, ...] = ()
    affected_device_binding_ids: tuple[str, ...] = ()
    requested_operation: str = "replace_authenticator"
    recovery_policy_id: str = ""
    requester_identity: str | None = None
    declared_fact_ids: tuple[str, ...] = ()
    requested_replacement_classes: tuple[str, ...] = ()
    disclosure_profile: str = "minimal"
    retention_profile: str = "bounded"
    replay_identifier: str = ""


@dataclass(frozen=True, slots=True)
class RecoveryEvidenceBinding(_IdentityArtifactBase):
    request_id: str = ""
    evidence_class: str = ""
    source_id: str = ""
    verifier_id: str = ""
    observed_time: str = ""
    admissible: bool = False
    compromise_root_id: str | None = None
    uniqueness_key: str = ""
    valid_until: str | None = None


@dataclass(frozen=True, slots=True)
class RecoveryApprovalBinding(_IdentityArtifactBase):
    request_id: str = ""
    approver_identity: str = ""
    approval_class: str = ""
    approver_admissibility_reference: str = ""
    decision: RecoveryApprovalDecision = RecoveryApprovalDecision.INDETERMINATE
    restrictions: tuple[str, ...] = ()
    signature_algorithm: str = ""
    signer_key_id: str = ""
    signature: str = ""
    admissible: bool = False


@dataclass(frozen=True, slots=True)
class RecoveryResolutionResult(_IdentityArtifactBase):
    request_id: str = ""
    policy_id: str = ""
    outcome: RecoveryOutcome = RecoveryOutcome.UNRESOLVED
    reason_codes: tuple[str, ...] = ()
    satisfied_requirements: tuple[str, ...] = ()
    unsatisfied_requirements: tuple[str, ...] = ()
    accepted_evidence_ids: tuple[str, ...] = ()
    rejected_evidence_ids: tuple[str, ...] = ()
    approval_ids: tuple[str, ...] = ()
    restrictions: tuple[str, ...] = ()
    required_quarantine: QuarantineRequirement = QuarantineRequirement.REQUIRED
    required_reconciliation: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ReplacementBinding(_IdentityArtifactBase):
    original_identity_record_id: str = ""
    original_binding_id: str = ""
    replacement_record_id: str = ""
    replacement_binding_id: str = ""
    recovery_resolution_id: str = ""
    replacement_reason: str = ""
    invalidation_request_ids: tuple[str, ...] = ()
    external_effect_evidence_ids: tuple[str, ...] = ()
    external_statuses: tuple[str, ...] = ()
    historical_verification_reference_ids: tuple[str, ...] = ()
    quarantine_profile: str = "default"
    reconciliation_requirements: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class IdentityContinuityResult(_IdentityArtifactBase):
    original_identity_record_id: str = ""
    replacement_identity_record_id: str = ""
    lineage_path: tuple[str, ...] = ()
    recovery_resolution_id: str = ""
    replacement_binding_id: str = ""
    outcome: ContinuityOutcome = ContinuityOutcome.UNRESOLVED
    active_restrictions: tuple[str, ...] = ()
    quarantine_requirement: QuarantineRequirement = QuarantineRequirement.REQUIRED
    reconciliation_requirements: tuple[str, ...] = ()
    historical_verification_requirements: tuple[str, ...] = ()
    reason_codes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class QuarantineRecord(_IdentityArtifactBase):
    continuity_result_id: str = ""
    restrictions: tuple[str, ...] = ()
    release_conditions: tuple[str, ...] = ()
    affected_session_ids: tuple[str, ...] = ()
    affected_token_ids: tuple[str, ...] = ()
    affected_nact_profile_ids: tuple[str, ...] = ()
    affected_connector_ids: tuple[str, ...] = ()
    required_reevaluations: tuple[str, ...] = ()
    external_statuses: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ReconciliationResult(_IdentityArtifactBase):
    quarantine_record_id: str = ""
    required_checks: tuple[str, ...] = ()
    completed_checks: tuple[str, ...] = ()
    incomplete_checks: tuple[str, ...] = ()
    accepted_evidence_ids: tuple[str, ...] = ()
    rejected_evidence_ids: tuple[str, ...] = ()
    missing_evidence_ids: tuple[str, ...] = ()
    corrupt_evidence_ids: tuple[str, ...] = ()
    current_only_restrictions: tuple[str, ...] = ()
    release_eligible: bool = False
    outcome: ReconciliationOutcome = ReconciliationOutcome.UNRESOLVED
    reason_codes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class IdentityRecoveryProofCore(_IdentityArtifactBase):
    identity_record_id: str = ""
    authenticator_record_ids: tuple[str, ...] = ()
    authenticator_binding_ids: tuple[str, ...] = ()
    device_record_ids: tuple[str, ...] = ()
    device_binding_ids: tuple[str, ...] = ()
    compromise_report_ids: tuple[str, ...] = ()
    recovery_policy_id: str = ""
    recovery_request_id: str = ""
    evidence_ids: tuple[str, ...] = ()
    approval_ids: tuple[str, ...] = ()
    recovery_resolution_id: str = ""
    replacement_binding_id: str = ""
    continuity_result_id: str = ""
    quarantine_record_id: str | None = None
    reconciliation_result_id: str | None = None
    outcome: str = ""
    reason_codes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class IdentityRecoveryAssuranceEnvelope(_IdentityArtifactBase):
    proof_core_id: str = ""
    verifier_identity: str = ""
    evidence_reference_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class HistoricalArtifactReference:
    artifact_id: str
    digest: str
    schema_identifier: str
    canonicalization_contract: str
    dependency_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class HistoricalIdentityVerificationResult(_IdentityArtifactBase):
    requested_as_of: str = ""
    historical_artifact_inventory: tuple[HistoricalArtifactReference, ...] = ()
    current_state_comparison_inventory: tuple[HistoricalArtifactReference, ...] = ()
    historical_validity: str = "unresolved"
    current_admissibility: str = "unresolved"
    missing_artifact_ids: tuple[str, ...] = ()
    corrupt_artifact_ids: tuple[str, ...] = ()
    identity_digest_results: tuple[str, ...] = ()
    signature_original_key_results: tuple[str, ...] = ()
    policy_results: tuple[str, ...] = ()
    dependency_results: tuple[str, ...] = ()
    substitution_results: tuple[str, ...] = ()
    outcome: HistoricalIdentityOutcome = HistoricalIdentityOutcome.UNRESOLVED
    reason_codes: tuple[str, ...] = ()


# Storage and verification APIs accept this closed union. It is a type alias, not a
# generic artifact hierarchy, and no artifact class may substitute for another.
IdentityArtifact: TypeAlias = (
    IdentityRecord
    | AuthenticatorRecord
    | AuthenticatorBinding
    | DeviceRecord
    | DeviceBinding
    | AuthenticationEventBinding
    | CompromiseReport
    | RecoveryPolicyCore
    | RecoveryRequestCore
    | RecoveryEvidenceBinding
    | RecoveryApprovalBinding
    | RecoveryResolutionResult
    | ReplacementBinding
    | IdentityContinuityResult
    | QuarantineRecord
    | ReconciliationResult
    | IdentityRecoveryProofCore
    | IdentityRecoveryAssuranceEnvelope
    | HistoricalIdentityVerificationResult
)


@dataclass(frozen=True, slots=True)
class RecoveryResolutionInput:
    policy: RecoveryPolicyCore | None
    request: RecoveryRequestCore
    evidence: tuple[RecoveryEvidenceBinding, ...]
    approvals: tuple[RecoveryApprovalBinding, ...]
    compromise_reports: tuple[CompromiseReport, ...]
    supplied_time: str
    retry_count: int = 0
    cooldown_active: bool = False
    replayed: bool = False
    missing_dependency_ids: tuple[str, ...] = ()


_RECOVERY_RANK = {
    RecoveryOutcome.RECOVERY_APPROVED: 0,
    RecoveryOutcome.ADDITIONAL_EVIDENCE_REQUIRED: 1,
    RecoveryOutcome.UNRESOLVED: 2,
    RecoveryOutcome.RECOVERY_NOT_APPROVED: 3,
    RecoveryOutcome.UNSUPPORTED: 4,
    RecoveryOutcome.INVALID: 5,
}


def dominant_recovery_outcome(
    outcomes: Sequence[RecoveryOutcome],
) -> RecoveryOutcome:
    return max(
        outcomes,
        key=_RECOVERY_RANK.__getitem__,
        default=RecoveryOutcome.RECOVERY_APPROVED,
    )


class RecoveryResolver:
    """Deterministic RFC-0036 recovery resolver over supplied artifacts only."""

    def resolve(self, value: RecoveryResolutionInput) -> RecoveryResolutionResult:
        reasons: list[str] = []
        candidates: list[RecoveryOutcome] = []
        policy = value.policy
        if policy is None:
            reasons.append(IdentityReasonCode.RECOVERY_POLICY_MISSING.value)
            candidates.append(RecoveryOutcome.UNRESOLVED)
        else:
            if not policy.supported:
                reasons.append(IdentityReasonCode.IDENTITY_FEATURE_UNSUPPORTED.value)
                candidates.append(RecoveryOutcome.UNSUPPORTED)
            if policy.supplied_time >= value.request.supplied_time:
                reasons.append(
                    IdentityReasonCode.RECOVERY_POLICY_NOT_PREDATING_REQUEST.value
                )
                candidates.append(RecoveryOutcome.INVALID)
            if policy.artifact_id != value.request.recovery_policy_id:
                reasons.append(IdentityReasonCode.RECOVERY_POLICY_MISMATCH.value)
                candidates.append(RecoveryOutcome.INVALID)
            if value.request.requested_operation not in policy.eligible_methods:
                reasons.append(IdentityReasonCode.RECOVERY_METHOD_UNSUPPORTED.value)
                candidates.append(RecoveryOutcome.UNSUPPORTED)
            if value.retry_count >= policy.retry_limit:
                reasons.append(IdentityReasonCode.RECOVERY_RETRY_LIMIT_EXCEEDED.value)
                candidates.append(RecoveryOutcome.RECOVERY_NOT_APPROVED)
        if value.replayed:
            reasons.append(IdentityReasonCode.RECOVERY_REQUEST_REPLAYED.value)
            candidates.append(RecoveryOutcome.INVALID)
        if value.cooldown_active:
            reasons.append(IdentityReasonCode.RECOVERY_COOLDOWN_ACTIVE.value)
            candidates.append(RecoveryOutcome.RECOVERY_NOT_APPROVED)
        if value.missing_dependency_ids:
            reasons.append(IdentityReasonCode.IDENTITY_DEPENDENCY_MISSING.value)
            candidates.append(RecoveryOutcome.UNRESOLVED)

        seen: set[str] = set()
        roots: set[str] = set()
        accepted: list[str] = []
        rejected: list[str] = []
        classes: set[str] = set()
        for evidence in value.evidence:
            if evidence.uniqueness_key in seen:
                reasons.append(IdentityReasonCode.RECOVERY_EVIDENCE_DUPLICATE.value)
                candidates.append(RecoveryOutcome.INVALID)
                rejected.append(evidence.artifact_id)
                continue
            seen.add(evidence.uniqueness_key)
            if evidence.compromise_root_id and evidence.compromise_root_id in roots:
                reasons.append(
                    IdentityReasonCode.RECOVERY_EVIDENCE_NOT_INDEPENDENT.value
                )
                candidates.append(RecoveryOutcome.ADDITIONAL_EVIDENCE_REQUIRED)
                rejected.append(evidence.artifact_id)
                continue
            if evidence.compromise_root_id:
                roots.add(evidence.compromise_root_id)
            if not evidence.admissible:
                reasons.append(IdentityReasonCode.RECOVERY_EVIDENCE_INVALID.value)
                candidates.append(RecoveryOutcome.INVALID)
                rejected.append(evidence.artifact_id)
            else:
                accepted.append(evidence.artifact_id)
                classes.add(evidence.evidence_class)
        if policy is not None and len(classes) < policy.threshold:
            reasons.append(IdentityReasonCode.RECOVERY_THRESHOLD_NOT_MET.value)
            candidates.append(RecoveryOutcome.ADDITIONAL_EVIDENCE_REQUIRED)

        approval_classes: set[str] = set()
        for approval in value.approvals:
            if not approval.admissible:
                reasons.append(
                    IdentityReasonCode.RECOVERY_APPROVER_NOT_ADMISSIBLE.value
                )
                candidates.append(RecoveryOutcome.UNRESOLVED)
            elif approval.decision is RecoveryApprovalDecision.DENY:
                reasons.append(IdentityReasonCode.RECOVERY_APPROVAL_DENIED.value)
                candidates.append(RecoveryOutcome.RECOVERY_NOT_APPROVED)
            elif approval.decision is RecoveryApprovalDecision.INDETERMINATE:
                reasons.append(IdentityReasonCode.RECOVERY_APPROVAL_INVALID.value)
                candidates.append(RecoveryOutcome.UNRESOLVED)
            else:
                approval_classes.add(approval.approval_class)
        if (
            policy is not None
            and not set(policy.required_approval_classes) <= approval_classes
        ):
            reasons.append(IdentityReasonCode.RECOVERY_APPROVAL_MISSING.value)
            candidates.append(RecoveryOutcome.ADDITIONAL_EVIDENCE_REQUIRED)

        for report in value.compromise_reports:
            if report.status is BindingLifecycleStatus.INDETERMINATE:
                reasons.append(IdentityReasonCode.IDENTITY_COMPROMISE_UNRESOLVED.value)
                candidates.append(RecoveryOutcome.UNRESOLVED)
            elif report.status is BindingLifecycleStatus.COMPROMISED:
                reasons.append(IdentityReasonCode.RECOVERY_EVIDENCE_COMPROMISED.value)
                candidates.append(RecoveryOutcome.RECOVERY_NOT_APPROVED)

        outcome = dominant_recovery_outcome(candidates)
        return RecoveryResolutionResult(
            schema_identifier="intentics.identity.recovery-resolution.v1",
            dependency_ids=tuple(
                item
                for item in (
                    policy.artifact_id if policy else None,
                    value.request.artifact_id,
                )
                if item is not None
            ),
            supplied_time=value.supplied_time,
            provenance=("intentics.runtime.RecoveryResolver/1.0",),
            request_id=value.request.artifact_id,
            policy_id=policy.artifact_id if policy else "",
            outcome=outcome,
            reason_codes=tuple(dict.fromkeys(reasons)),
            accepted_evidence_ids=tuple(accepted),
            rejected_evidence_ids=tuple(rejected),
            approval_ids=tuple(item.artifact_id for item in value.approvals),
            required_quarantine=QuarantineRequirement.REQUIRED,
            required_reconciliation=("authority", "sessions", "replacement"),
        )


@dataclass(frozen=True, slots=True)
class ContinuityResolutionInput:
    original_identity: IdentityRecord
    replacement_identity: IdentityRecord
    lineage: tuple[IdentityRecord, ...]
    recovery_result: RecoveryResolutionResult
    replacement_binding: ReplacementBinding | None
    supplied_time: str
    compromise_unresolved: bool = False
    attempts_authority_reactivation: bool = False
    attempts_usage_reset: bool = False


class ContinuityResolver:
    def resolve(self, value: ContinuityResolutionInput) -> IdentityContinuityResult:
        reasons: list[str] = []
        outcome = ContinuityOutcome.CONTINUITY_ESTABLISHED
        binding = value.replacement_binding
        if binding is None:
            reasons.append(IdentityReasonCode.REPLACEMENT_BINDING_MISSING.value)
            outcome = ContinuityOutcome.UNRESOLVED
        elif (
            binding.original_identity_record_id != value.original_identity.artifact_id
            or binding.replacement_record_id != value.replacement_identity.artifact_id
        ):
            reasons.append(IdentityReasonCode.REPLACEMENT_BINDING_INVALID.value)
            outcome = ContinuityOutcome.INVALID
        elif (
            value.original_identity.artifact_id
            == value.replacement_identity.artifact_id
        ):
            reasons.append(IdentityReasonCode.REPLACEMENT_IDENTITY_REUSED.value)
            outcome = ContinuityOutcome.INVALID
        path = tuple(item.artifact_id for item in value.lineage)
        if len(path) != len(set(path)):
            reasons.append(IdentityReasonCode.IDENTITY_LINEAGE_CYCLE.value)
            outcome = ContinuityOutcome.INVALID
        if value.recovery_result.outcome is not RecoveryOutcome.RECOVERY_APPROVED:
            reasons.append(IdentityReasonCode.CONTINUITY_NOT_ESTABLISHED.value)
            outcome = ContinuityOutcome.CONTINUITY_NOT_ESTABLISHED
        if value.compromise_unresolved and outcome is not ContinuityOutcome.INVALID:
            reasons.append(IdentityReasonCode.CONTINUITY_UNRESOLVED.value)
            outcome = ContinuityOutcome.UNRESOLVED
        if value.attempts_authority_reactivation:
            reasons.append(IdentityReasonCode.AUTHORITY_REACTIVATION_PROHIBITED.value)
            outcome = ContinuityOutcome.CONTINUITY_NOT_ESTABLISHED
        if value.attempts_usage_reset:
            reasons.append(IdentityReasonCode.USAGE_STATE_RESET_PROHIBITED.value)
            outcome = ContinuityOutcome.CONTINUITY_NOT_ESTABLISHED
        quarantine = value.recovery_result.required_quarantine
        if quarantine is QuarantineRequirement.REQUIRED:
            reasons.append(IdentityReasonCode.QUARANTINE_REQUIRED.value)
        return IdentityContinuityResult(
            schema_identifier="intentics.identity.continuity-result.v1",
            dependency_ids=(
                value.original_identity.artifact_id,
                value.replacement_identity.artifact_id,
                value.recovery_result.artifact_id,
            ),
            supplied_time=value.supplied_time,
            provenance=("intentics.runtime.ContinuityResolver/1.0",),
            original_identity_record_id=value.original_identity.artifact_id,
            replacement_identity_record_id=value.replacement_identity.artifact_id,
            lineage_path=path,
            recovery_resolution_id=value.recovery_result.artifact_id,
            replacement_binding_id=binding.artifact_id if binding else "",
            outcome=outcome,
            active_restrictions=("no_authority_restoration", "reverification_required"),
            quarantine_requirement=quarantine,
            reconciliation_requirements=value.recovery_result.required_reconciliation,
            historical_verification_requirements=("original_key", "original_policy"),
            reason_codes=tuple(dict.fromkeys(reasons)),
        )


class ReconciliationEvaluator:
    def evaluate(
        self,
        quarantine: QuarantineRecord,
        *,
        completed_checks: Sequence[str],
        missing_evidence: Sequence[str] = (),
        corrupt_evidence: Sequence[str] = (),
        supported: bool = True,
        supplied_time: str,
    ) -> ReconciliationResult:
        required = set(quarantine.required_reevaluations)
        completed = set(completed_checks)
        incomplete = sorted(required - completed)
        reasons: tuple[str, ...] = ()
        if corrupt_evidence:
            outcome = ReconciliationOutcome.INVALID
            reasons = (IdentityReasonCode.IDENTITY_ARTIFACT_INVALID.value,)
        elif not supported:
            outcome = ReconciliationOutcome.UNSUPPORTED
            reasons = (IdentityReasonCode.IDENTITY_FEATURE_UNSUPPORTED.value,)
        elif incomplete:
            outcome = ReconciliationOutcome.NOT_RECONCILED
            reasons = (IdentityReasonCode.RECONCILIATION_INCOMPLETE.value,)
        elif missing_evidence:
            outcome = ReconciliationOutcome.UNRESOLVED
            reasons = (IdentityReasonCode.IDENTITY_DEPENDENCY_MISSING.value,)
        else:
            outcome = ReconciliationOutcome.RECONCILED
        return ReconciliationResult(
            schema_identifier="intentics.identity.reconciliation-result.v1",
            dependency_ids=(quarantine.artifact_id,),
            supplied_time=supplied_time,
            provenance=("intentics.runtime.ReconciliationEvaluator/1.0",),
            quarantine_record_id=quarantine.artifact_id,
            required_checks=tuple(sorted(required)),
            completed_checks=tuple(sorted(completed)),
            incomplete_checks=tuple(incomplete),
            missing_evidence_ids=tuple(missing_evidence),
            corrupt_evidence_ids=tuple(corrupt_evidence),
            current_only_restrictions=quarantine.restrictions,
            release_eligible=outcome is ReconciliationOutcome.RECONCILED,
            outcome=outcome,
            reason_codes=reasons,
        )


class HistoricalArtifactStore(Protocol):
    def load(self, artifact_id: str) -> IdentityArtifact | None: ...


@dataclass(frozen=True, slots=True)
class HistoricalVerificationRequest:
    references: tuple[HistoricalArtifactReference, ...]
    as_of: str
    current_comparisons: tuple[HistoricalArtifactReference, ...] = ()
    expected_proof_digest: str | None = None
    proof_core_id: str | None = None


class HistoricalIdentityVerifier:
    """Read-only exact original-artifact verifier with complete bounded inventory."""

    def verify(
        self,
        request: HistoricalVerificationRequest,
        store: HistoricalArtifactStore,
    ) -> HistoricalIdentityVerificationResult:
        missing: list[str] = []
        corrupt: list[str] = []
        identity_results: list[str] = []
        dependency_results: list[str] = []
        reasons: list[str] = []
        for reference in request.references:
            artifact = store.load(reference.artifact_id)
            if artifact is None:
                missing.append(reference.artifact_id)
                continue
            if (
                artifact.artifact_id != reference.artifact_id
                or artifact.digest != reference.digest
                or artifact.schema_identifier != reference.schema_identifier
                or artifact.canonicalization_contract
                != reference.canonicalization_contract
            ):
                corrupt.append(reference.artifact_id)
                continue
            identity_results.append(f"{reference.artifact_id}:valid")
            if artifact.dependency_ids != reference.dependency_ids:
                corrupt.append(reference.artifact_id)
                dependency_results.append(f"{reference.artifact_id}:mismatch")
            else:
                dependency_results.append(f"{reference.artifact_id}:valid")
        if corrupt:
            outcome = HistoricalIdentityOutcome.REJECTED
            reasons.append(
                IdentityReasonCode.HISTORICAL_IDENTITY_ARTIFACT_CORRUPT.value
            )
        elif missing:
            outcome = HistoricalIdentityOutcome.UNRESOLVED
            reasons.append(
                IdentityReasonCode.HISTORICAL_IDENTITY_ARTIFACT_MISSING.value
            )
        else:
            outcome = HistoricalIdentityOutcome.VERIFIED
        if request.expected_proof_digest and request.proof_core_id:
            proof = store.load(request.proof_core_id)
            if proof is None:
                if request.proof_core_id not in missing:
                    missing.append(request.proof_core_id)
                outcome = HistoricalIdentityOutcome.UNRESOLVED
            elif proof.digest != request.expected_proof_digest:
                outcome = HistoricalIdentityOutcome.REJECTED
                reasons.append(
                    IdentityReasonCode.IDENTITY_RECOVERY_PROOF_DIGEST_MISMATCH.value
                )
        return HistoricalIdentityVerificationResult(
            schema_identifier="intentics.identity.historical-result.v1",
            dependency_ids=tuple(item.artifact_id for item in request.references),
            supplied_time=request.as_of,
            provenance=("intentics.runtime.HistoricalIdentityVerifier/1.0",),
            requested_as_of=request.as_of,
            historical_artifact_inventory=request.references,
            current_state_comparison_inventory=request.current_comparisons,
            historical_validity=(
                "valid"
                if outcome is HistoricalIdentityOutcome.VERIFIED
                else "unresolved"
            ),
            current_admissibility="separately_evaluated",
            missing_artifact_ids=tuple(missing),
            corrupt_artifact_ids=tuple(corrupt),
            identity_digest_results=tuple(identity_results),
            signature_original_key_results=("original_key_required",),
            policy_results=("original_policy_required",),
            dependency_results=tuple(dependency_results),
            substitution_results=("current_substitution_prohibited",),
            outcome=outcome,
            reason_codes=tuple(dict.fromkeys(reasons)),
        )


def build_identity_recovery_proof(**fields: object) -> IdentityRecoveryProofCore:
    """Build a deterministic Proof Core; assurance remains a later artifact."""
    return IdentityRecoveryProofCore(**fields)  # type: ignore[arg-type]


def verify_identity_artifact(
    artifact: IdentityArtifact,
    *,
    expected_id: str,
    expected_digest: str,
) -> tuple[bool, tuple[str, ...]]:
    reasons: list[str] = []
    if artifact.artifact_id != expected_id:
        reasons.append(IdentityReasonCode.IDENTITY_DEPENDENCY_MISMATCH.value)
    if artifact.digest != expected_digest:
        reasons.append(IdentityReasonCode.IDENTITY_DIGEST_MISMATCH.value)
    return (not reasons, tuple(reasons))
