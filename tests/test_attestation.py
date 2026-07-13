"""Tests for the attestation object model (Sprint 34).

These tests pin the RFC-0009 attestation *representation*: that a valid
``Attestation`` can be constructed and structurally validated, that its closed
lifecycle/subject/claim vocabularies are enforced, and — crucially — that it
represents a bounded claim and **decides nothing**. A structurally valid
attestation is neither trusted nor authoritative; a signature reference is not a
verified signature; an ``authority_revoked`` claim revokes no authority.

Consumers reach the model only through the public Runtime API; these tests import
it exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from intentics.runtime import (
    Attestation,
    AttestationClaimType,
    AttestationEvidenceReference,
    AttestationLifecycleStatus,
    AttestationPrincipalReference,
    AttestationSignatureReference,
    AttestationSubjectReference,
    AttestationSubjectType,
    dominant_attestation_lifecycle_status,
)

_START = datetime(2026, 1, 1, tzinfo=timezone.utc)
_END = datetime(2027, 1, 1, tzinfo=timezone.utc)


def _attestation(**overrides: object) -> Attestation:
    fields: dict[str, object] = {
        "attestation_id": "att:0001",
        "attestation_version": "1",
        "attestor_reference": AttestationPrincipalReference(
            principal_id="prn:attestor:root"
        ),
        "subject_type": AttestationSubjectType.AUTHORITY_RECORD,
        "subject_reference": AttestationSubjectReference(reference_id="auth:root:0001"),
        "claim_type": AttestationClaimType.ISSUED_BY,
        "claim_value": "prn:issuer:root",
        "claim_scope": "scope:manifest",
        "declared_purpose": "purpose:onboarding",
        "lifecycle_status": AttestationLifecycleStatus.ACTIVE,
    }
    fields.update(overrides)
    return Attestation(**fields)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Construction and round-trip
# ---------------------------------------------------------------------------


def test_valid_attestation_can_be_constructed() -> None:
    att = _attestation()
    assert att.attestation_id == "att:0001"
    assert att.subject_type is AttestationSubjectType.AUTHORITY_RECORD
    assert att.claim_type is AttestationClaimType.ISSUED_BY
    assert att.lifecycle_status is AttestationLifecycleStatus.ACTIVE
    assert att.attestor_authority_reference is None
    assert att.evidence_references == ()
    assert dict(att.metadata) == {}


def test_full_attestation_round_trips_to_dict() -> None:
    att = _attestation(
        attestor_authority_reference="auth:root:0001",
        declared_jurisdiction="jur:eu",
        validity_start=_START,
        validity_end=_END,
        evidence_references=(
            AttestationEvidenceReference(reference_type="manifest", value="m-1"),
        ),
        package_reference="pkg:0001",
        evaluation_record_reference="rec:0001",
        manifest_reference="man:0001",
        signature_reference=AttestationSignatureReference(
            reference="sig:0001", algorithm="ed25519", signer_reference="key:root"
        ),
        metadata={"note": "example"},
    )
    data = att.to_dict()
    assert data["subject_type"] == "authority_record"
    assert data["claim_type"] == "issued_by"
    assert data["lifecycle_status"] == "active"
    assert data["attestor_authority_reference"] == "auth:root:0001"
    assert data["validity_start"] == _START.isoformat()
    assert data["evidence_references"] == [{"type": "manifest", "value": "m-1"}]
    assert data["signature_reference"]["reference"] == "sig:0001"
    assert data["metadata"] == {"note": "example"}


def test_attestation_is_immutable() -> None:
    att = _attestation()
    with pytest.raises((AttributeError, TypeError)):
        att.lifecycle_status = AttestationLifecycleStatus.WITHDRAWN  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Closed vocabularies: lifecycle / subject_type / claim_type
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", list(AttestationLifecycleStatus))
def test_each_lifecycle_status_accepted(status: AttestationLifecycleStatus) -> None:
    att = _attestation(lifecycle_status=status)
    assert att.lifecycle_status is status
    assert att.to_dict()["lifecycle_status"] == status.value


def test_unsupported_lifecycle_status_fails() -> None:
    with pytest.raises(TypeError):
        _attestation(lifecycle_status="active")
    with pytest.raises(TypeError):
        _attestation(lifecycle_status="bogus")


@pytest.mark.parametrize("subject_type", list(AttestationSubjectType))
def test_each_subject_type_accepted(subject_type: AttestationSubjectType) -> None:
    att = _attestation(subject_type=subject_type)
    assert att.subject_type is subject_type
    assert att.to_dict()["subject_type"] == subject_type.value


def test_unsupported_subject_type_fails() -> None:
    with pytest.raises(TypeError):
        _attestation(subject_type="authority_record")
    with pytest.raises(TypeError):
        _attestation(subject_type="unknown_kind")


@pytest.mark.parametrize("claim_type", list(AttestationClaimType))
def test_each_claim_type_accepted(claim_type: AttestationClaimType) -> None:
    att = _attestation(claim_type=claim_type)
    assert att.claim_type is claim_type
    assert att.to_dict()["claim_type"] == claim_type.value


def test_unsupported_claim_type_fails() -> None:
    with pytest.raises(TypeError):
        _attestation(claim_type="issued_by")
    with pytest.raises(TypeError):
        _attestation(claim_type="unknown_claim")


# ---------------------------------------------------------------------------
# Required-field validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "field",
    [
        "attestation_id",
        "attestation_version",
        "claim_value",
        "claim_scope",
        "declared_purpose",
    ],
)
@pytest.mark.parametrize("bad", ["", 123, None])
def test_required_string_fields_are_required(field: str, bad: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _attestation(**{field: bad})


def test_attestor_reference_is_required_and_typed() -> None:
    with pytest.raises(TypeError):
        _attestation(attestor_reference="prn:attestor:root")


def test_subject_reference_is_required_and_typed() -> None:
    with pytest.raises(TypeError):
        _attestation(subject_reference="auth:root:0001")


# ---------------------------------------------------------------------------
# Validity window and metadata validation
# ---------------------------------------------------------------------------


def test_validity_end_before_start_fails() -> None:
    with pytest.raises(ValueError):
        _attestation(validity_start=_END, validity_end=_START)


def test_naive_validity_datetime_fails() -> None:
    with pytest.raises(ValueError):
        _attestation(validity_start=datetime(2026, 1, 1))  # naive: no tzinfo


def test_equal_validity_window_is_allowed() -> None:
    att = _attestation(validity_start=_START, validity_end=_START)
    assert att.validity_start == att.validity_end


def test_metadata_validation() -> None:
    with pytest.raises(TypeError):
        _attestation(metadata={"k": 5})
    with pytest.raises(TypeError):
        _attestation(metadata="note")


def test_attestor_authority_reference_is_optional() -> None:
    assert _attestation().attestor_authority_reference is None
    assert (
        _attestation(attestor_authority_reference="auth:x").attestor_authority_reference
        == "auth:x"
    )


# ---------------------------------------------------------------------------
# Lifecycle precedence helper (RFC-0009)
# ---------------------------------------------------------------------------


def test_lifecycle_precedence_order() -> None:
    order = [
        AttestationLifecycleStatus.ACTIVE,
        AttestationLifecycleStatus.INDETERMINATE,
        AttestationLifecycleStatus.EXPIRED,
        AttestationLifecycleStatus.SUPERSEDED,
        AttestationLifecycleStatus.WITHDRAWN,
    ]
    ranks = [status.precedence for status in order]
    assert ranks == sorted(ranks)
    assert len(set(ranks)) == len(ranks)


@pytest.mark.parametrize(
    "dominant",
    [
        AttestationLifecycleStatus.WITHDRAWN,
        AttestationLifecycleStatus.SUPERSEDED,
        AttestationLifecycleStatus.EXPIRED,
        AttestationLifecycleStatus.INDETERMINATE,
    ],
)
def test_dominant_lifecycle_dominates_active(
    dominant: AttestationLifecycleStatus,
) -> None:
    active = AttestationLifecycleStatus.ACTIVE
    assert dominant_attestation_lifecycle_status(active, dominant) is dominant
    assert dominant_attestation_lifecycle_status(dominant, active) is dominant


def test_withdrawn_dominates_superseded() -> None:
    assert (
        dominant_attestation_lifecycle_status(
            AttestationLifecycleStatus.SUPERSEDED,
            AttestationLifecycleStatus.WITHDRAWN,
        )
        is AttestationLifecycleStatus.WITHDRAWN
    )


def test_dominant_lifecycle_rejects_non_status() -> None:
    with pytest.raises(TypeError):
        dominant_attestation_lifecycle_status(
            AttestationLifecycleStatus.ACTIVE, "withdrawn"  # type: ignore[arg-type]
        )


# ---------------------------------------------------------------------------
# Boundary: an attestation is a bounded claim, not trust/authority/decision
# ---------------------------------------------------------------------------


def test_structurally_valid_attestation_is_not_trusted_or_authoritative() -> None:
    att = _attestation()
    for attribute in (
        "is_trusted",
        "trust_status",
        "is_authoritative",
        "authority_status",
        "validate",
        "verify",
        "verify_signature",
        "canonicalize",
        "sign",
        "resolve_authority",
        "authorize",
        "allow",
        "deny",
        "decide",
    ):
        assert not hasattr(att, attribute)


def test_signature_reference_presence_is_not_verification() -> None:
    # A present signature reference is opaque linkage; the model neither checks nor
    # verifies it, and exposes no verification outcome.
    att = _attestation(
        signature_reference=AttestationSignatureReference(reference="sig:0001")
    )
    assert att.signature_reference is not None
    assert not hasattr(att, "signature_verified")
    assert "verified" not in att.to_dict()


def test_authority_revoked_claim_does_not_revoke_authority() -> None:
    # An authority_revoked claim is a descriptive claim only: it is a claim_type
    # value, carries no authority status, and performs no revocation.
    att = _attestation(
        subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        claim_type=AttestationClaimType.AUTHORITY_REVOKED,
        claim_value="auth:root:0001",
    )
    assert att.claim_type is AttestationClaimType.AUTHORITY_REVOKED
    data = att.to_dict()
    assert "authority_status" not in data
    assert not hasattr(att, "revoke")


def test_attestor_authority_reference_is_not_resolved() -> None:
    # The reference is carried verbatim as an opaque string; nothing resolves it.
    att = _attestation(attestor_authority_reference="auth:root:0001")
    assert att.attestor_authority_reference == "auth:root:0001"
    assert not hasattr(att, "resolve_authority")
