"""Tests for trust-status vocabulary unification (Sprint 48).

Sprint 48 makes ``TrustResultStatus`` the single canonical RFC-0010 trust-status
vocabulary across the Runtime. The Sprint 39 ``AttestationTrustStatus`` placeholder is
retained only as a compatibility alias to ``TrustResultStatus`` - not a second
independent enum. These tests prove the unification holds end to end (attestation
layer + trust layer) and that it changed representation only, never what is trusted,
not_trusted, or indeterminate.

Everything is imported through the public Runtime API, exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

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
    AuthorityStatus,
    DirectAttestationValidator,
    DirectTrustPolicyEvaluator,
    ResultStatus,
    RuntimeErrorDetail,
    RuntimeResult,
    TrustEvaluationInput,
    TrustEvaluationResult,
    TrustPolicy,
    TrustResultStatus,
    combine_trust_result_statuses,
    compare_trust_result_statuses,
    dominant_trust_result_status,
)

_T = datetime(2026, 7, 8, tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# Canonical vocabulary
# ---------------------------------------------------------------------------


def test_trust_result_status_is_canonical_vocabulary() -> None:
    assert {status.value for status in TrustResultStatus} == {
        "trusted",
        "not_trusted",
        "indeterminate",
    }
    assert TrustResultStatus.TRUSTED.value == "trusted"
    assert TrustResultStatus.NOT_TRUSTED.value == "not_trusted"
    assert TrustResultStatus.INDETERMINATE.value == "indeterminate"


def test_attestation_trust_status_is_compatibility_alias() -> None:
    # The alias resolves to the *same object* - one canonical vocabulary, two names.
    assert AttestationTrustStatus is TrustResultStatus
    assert AttestationTrustStatus.TRUSTED is TrustResultStatus.TRUSTED
    assert AttestationTrustStatus.NOT_TRUSTED is TrustResultStatus.NOT_TRUSTED
    assert AttestationTrustStatus.INDETERMINATE is TrustResultStatus.INDETERMINATE
    assert list(AttestationTrustStatus) == list(TrustResultStatus)


def test_public_api_does_not_expose_two_independent_trust_vocabularies() -> None:
    import intentics.runtime as runtime

    trust_enums = {
        name
        for name in runtime.__all__
        if isinstance(getattr(runtime, name), type)
        and issubclass(getattr(runtime, name), Enum)
        and {member.value for member in getattr(runtime, name)}
        == {"trusted", "not_trusted", "indeterminate"}
    }
    # Both names are exported, but they denote exactly one underlying enum object.
    assert trust_enums == {"AttestationTrustStatus", "TrustResultStatus"}
    assert len({id(getattr(runtime, name)) for name in trust_enums}) == 1


# ---------------------------------------------------------------------------
# Attestation layer uses the canonical type
# ---------------------------------------------------------------------------


def _validation_result(trust_status: TrustResultStatus) -> AttestationValidationResult:
    return AttestationValidationResult(
        validation_id="val:0001",
        trace_id="trace:0001",
        attestation_id="att:0001",
        attestation_version="1",
        structural_status=AttestationStructuralStatus.VALID,
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
        attestor_authority_status=AuthorityStatus.ACTIVE,
        trust_status=trust_status,
    )


def test_validation_result_accepts_trust_result_status() -> None:
    result = _validation_result(TrustResultStatus.TRUSTED)
    assert result.trust_status is TrustResultStatus.TRUSTED
    assert isinstance(result.trust_status, TrustResultStatus)
    assert result.to_dict()["trust_status"] == "trusted"


def test_validation_result_accepts_alias_name_identically() -> None:
    # Passing the legacy name yields the same canonical member.
    result = _validation_result(AttestationTrustStatus.NOT_TRUSTED)
    assert result.trust_status is TrustResultStatus.NOT_TRUSTED


def test_validation_result_rejects_foreign_status_type() -> None:
    with pytest.raises(TypeError):
        _validation_result(AttestationStructuralStatus.VALID)  # type: ignore[arg-type]
    with pytest.raises((TypeError, ValueError)):
        _validation_result("trusted")  # type: ignore[arg-type]


def _attestation() -> Attestation:
    return Attestation(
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


def test_direct_attestation_validator_emits_trust_result_status() -> None:
    result = DirectAttestationValidator().validate(
        AttestationValidationInput(
            validation_id="val:0001",
            trace_id="trace:0001",
            attestation=_attestation(),
            declared_purpose="purpose:onboarding",
        )
    )
    assert type(result.trust_status) is TrustResultStatus
    # Behavior unchanged: trust is always indeterminate (no policy applied here).
    assert result.trust_status is TrustResultStatus.INDETERMINATE


# ---------------------------------------------------------------------------
# Validity / lifecycle / authority / signature do not imply trust
# ---------------------------------------------------------------------------


def test_structural_valid_and_active_lifecycle_do_not_imply_trusted() -> None:
    result = DirectAttestationValidator().validate(
        AttestationValidationInput(
            validation_id="val:0001",
            trace_id="trace:0001",
            attestation=_attestation(),  # structurally valid + active lifecycle
            declared_purpose="purpose:onboarding",
        )
    )
    assert result.structural_status is AttestationStructuralStatus.VALID
    assert result.lifecycle_status is AttestationLifecycleStatus.ACTIVE
    assert result.trust_status is not TrustResultStatus.TRUSTED


def test_active_authority_does_not_imply_trusted() -> None:
    result = _validation_result(TrustResultStatus.INDETERMINATE)
    assert result.attestor_authority_status is AuthorityStatus.ACTIVE
    assert result.trust_status is not TrustResultStatus.TRUSTED


def test_signature_presence_does_not_imply_trusted() -> None:
    signature = RuntimeResult(
        status=ResultStatus.SUCCESS, trace_id="trace:0001", created_at=_T
    )
    result = AttestationValidationResult(
        validation_id="val:0001",
        trace_id="trace:0001",
        attestation_id="att:0001",
        attestation_version="1",
        structural_status=AttestationStructuralStatus.VALID,
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
        attestor_authority_status=AuthorityStatus.ACTIVE,
        trust_status=TrustResultStatus.INDETERMINATE,
        signature_verification_result=signature,
    )
    assert result.signature_verification_result is signature
    assert result.trust_status is not TrustResultStatus.TRUSTED


# ---------------------------------------------------------------------------
# trusted is not authorization; not_trusted is not enforcement
# ---------------------------------------------------------------------------


def test_trusted_is_not_authorization_and_not_trusted_is_not_enforcement() -> None:
    trusted = _validation_result(TrustResultStatus.TRUSTED).to_dict()
    not_trusted = _validation_result(TrustResultStatus.NOT_TRUSTED).to_dict()
    for data in (trusted, not_trusted):
        for forbidden in ("authorized", "allow", "deny", "decision", "enforce"):
            assert forbidden not in data
    for attribute in ("authorize", "allow", "deny", "enforce", "escalate"):
        assert not hasattr(DirectAttestationValidator(), attribute)
        assert not hasattr(DirectTrustPolicyEvaluator(), attribute)


# ---------------------------------------------------------------------------
# Trust layer still uses the canonical type unchanged
# ---------------------------------------------------------------------------


def test_trust_evaluation_result_uses_trust_result_status() -> None:
    result = TrustEvaluationResult(
        evaluation_id="eval:0001",
        trace_id="trace:0001",
        policy_id="trust:0001",
        policy_version="1",
        attestation_id="att:0001",
        attestation_version="1",
        trust_status=TrustResultStatus.INDETERMINATE,
    )
    assert type(result.trust_status) is TrustResultStatus


def test_direct_trust_policy_evaluator_emits_trust_result_status() -> None:
    policy = TrustPolicy(
        policy_id="trust:0001",
        policy_version="1",
        declared_purpose="purpose:onboarding",
        trusted_issuers=["prn:i"],
    )
    result = DirectTrustPolicyEvaluator().evaluate(
        TrustEvaluationInput(
            evaluation_id="eval:0001",
            trace_id="trace:0001",
            trust_policy=policy,
            attestation_validation_result=_validation_result(
                TrustResultStatus.INDETERMINATE
            ),
            declared_purpose="purpose:onboarding",
            issuer_reference="prn:i",
        )
    )
    assert type(result.trust_status) is TrustResultStatus
    assert result.trust_status is TrustResultStatus.TRUSTED


def test_combiner_behavior_and_precedence_unchanged() -> None:
    assert (
        combine_trust_result_statuses(
            [TrustResultStatus.TRUSTED, TrustResultStatus.INDETERMINATE]
        )
        is TrustResultStatus.INDETERMINATE
    )
    assert (
        combine_trust_result_statuses(
            [TrustResultStatus.INDETERMINATE, TrustResultStatus.NOT_TRUSTED]
        )
        is TrustResultStatus.NOT_TRUSTED
    )
    # Precedence not_trusted > indeterminate > trusted.
    assert (
        dominant_trust_result_status(
            TrustResultStatus.NOT_TRUSTED, TrustResultStatus.TRUSTED
        )
        is TrustResultStatus.NOT_TRUSTED
    )
    assert (
        compare_trust_result_statuses(
            TrustResultStatus.NOT_TRUSTED, TrustResultStatus.INDETERMINATE
        )
        == 1
    )
    # Empty sequence -> indeterminate.
    assert combine_trust_result_statuses([]) is TrustResultStatus.INDETERMINATE
    # The alias feeds the combiner identically (same members).
    assert (
        combine_trust_result_statuses([AttestationTrustStatus.NOT_TRUSTED])
        is TrustResultStatus.NOT_TRUSTED
    )


def test_error_detail_type_import_available() -> None:
    # Guard that RuntimeErrorDetail remains importable for result error fields.
    assert RuntimeErrorDetail(code="c", message="m").code == "c"
