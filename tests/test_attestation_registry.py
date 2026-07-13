"""Tests for the attestation registry (Sprint 35).

These tests pin *infrastructural storage only*: an ``AttestationRegistry`` stores,
deduplicates, retrieves, and lists ``Attestation`` objects by the
``(attestation_id, attestation_version)`` identity pair. It interprets nothing -
storing an attestation is not validating it, a held attestation is neither trusted
nor authoritative, a signature reference is not a verified signature, and an
``authority_revoked`` claim revokes no authority.

Consumers reach the registry only through the public Runtime API; these tests
import it exactly as an application would.
"""

from __future__ import annotations

import pytest

from intentics.runtime import (
    Attestation,
    AttestationClaimType,
    AttestationLifecycleStatus,
    AttestationNotFoundError,
    AttestationPrincipalReference,
    AttestationRegistry,
    AttestationRegistryError,
    AttestationSignatureReference,
    AttestationSubjectReference,
    AttestationSubjectType,
    DuplicateAttestationError,
)


def _attestation(
    attestation_id: str = "att:0001",
    attestation_version: str = "1",
    claim_type: AttestationClaimType = AttestationClaimType.ISSUED_BY,
    lifecycle_status: AttestationLifecycleStatus = AttestationLifecycleStatus.ACTIVE,
    signature_reference: AttestationSignatureReference | None = None,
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
        signature_reference=signature_reference,
    )


# ---------------------------------------------------------------------------
# Add / retrieve / list / exists
# ---------------------------------------------------------------------------


def test_add_and_get_attestation() -> None:
    registry = AttestationRegistry()
    att = _attestation()
    registry.add(att)
    assert registry.get("att:0001", "1") is att
    assert len(registry) == 1


def test_add_all_and_list_in_insertion_order() -> None:
    a = _attestation(attestation_id="att:a")
    b = _attestation(attestation_id="att:b")
    c = _attestation(attestation_id="att:c")
    registry = AttestationRegistry()
    registry.add_all([c, a, b])
    assert registry.attestations() == (c, a, b)
    assert list(registry) == [c, a, b]


def test_constructor_accepts_initial_attestations() -> None:
    a = _attestation(attestation_id="att:a")
    b = _attestation(attestation_id="att:b")
    registry = AttestationRegistry([a, b])
    assert len(registry) == 2
    assert registry.identities() == (("att:a", "1"), ("att:b", "1"))


def test_contains_and_dunder_contains() -> None:
    registry = AttestationRegistry([_attestation()])
    assert registry.contains("att:0001", "1")
    assert not registry.contains("att:0001", "2")
    assert ("att:0001", "1") in registry
    assert ("att:0001", "2") not in registry
    assert "att:0001" not in registry  # not a 2-str tuple
    assert ("att:0001", 1) not in registry


# ---------------------------------------------------------------------------
# Identity policy: (attestation_id, attestation_version)
# ---------------------------------------------------------------------------


def test_versions_of_same_id_coexist() -> None:
    v1 = _attestation(attestation_id="att:x", attestation_version="1")
    v2 = _attestation(attestation_id="att:x", attestation_version="2")
    registry = AttestationRegistry([v1, v2])
    assert len(registry) == 2
    assert registry.get("att:x", "1") is v1
    assert registry.get("att:x", "2") is v2


def test_duplicate_identity_is_rejected() -> None:
    registry = AttestationRegistry([_attestation()])
    with pytest.raises(DuplicateAttestationError) as exc:
        registry.add(_attestation())
    assert exc.value.attestation_id == "att:0001"
    assert exc.value.attestation_version == "1"
    # Duplicate is a registry error subclass.
    assert isinstance(exc.value, AttestationRegistryError)


# ---------------------------------------------------------------------------
# Structured errors: missing lookup, invalid object, invalid identifier
# ---------------------------------------------------------------------------


def test_missing_lookup_fails_clearly() -> None:
    registry = AttestationRegistry()
    with pytest.raises(AttestationNotFoundError) as exc:
        registry.get("att:missing", "1")
    assert exc.value.attestation_id == "att:missing"
    assert isinstance(exc.value, AttestationRegistryError)


def test_adding_invalid_object_fails_clearly() -> None:
    registry = AttestationRegistry()
    with pytest.raises(TypeError):
        registry.add("att:0001")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        registry.add(object())  # type: ignore[arg-type]


def test_invalid_identifier_lookup_fails_clearly() -> None:
    registry = AttestationRegistry([_attestation()])
    with pytest.raises(TypeError):
        registry.get(123, "1")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        registry.get("att:0001", 1)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        registry.contains("att:0001", None)  # type: ignore[arg-type]


def test_add_all_is_sequential_not_transactional() -> None:
    registry = AttestationRegistry()
    good = _attestation(attestation_id="att:good")
    with pytest.raises(TypeError):
        registry.add_all([good, "bad"])  # type: ignore[list-item]
    # The good one preceding the bad item was already added.
    assert registry.contains("att:good", "1")


# ---------------------------------------------------------------------------
# Lifecycle status is preserved verbatim (never recomputed)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", list(AttestationLifecycleStatus))
def test_lifecycle_status_preserved_verbatim(
    status: AttestationLifecycleStatus,
) -> None:
    registry = AttestationRegistry([_attestation(lifecycle_status=status)])
    stored = registry.get("att:0001", "1")
    assert stored.lifecycle_status is status


# ---------------------------------------------------------------------------
# Boundary: the registry stores, it does not interpret
# ---------------------------------------------------------------------------


def test_registry_has_no_validation_or_decision_surface() -> None:
    registry = AttestationRegistry()
    for attribute in (
        "validate",
        "verify",
        "verify_signature",
        "canonicalize",
        "sign",
        "resolve_authority",
        "resolve_reference",
        "apply_trust_policy",
        "is_trusted",
        "is_authoritative",
        "authorize",
        "allow",
        "deny",
        "decide",
        "revoke",
    ):
        assert not hasattr(registry, attribute)


def test_registry_does_not_resolve_authority_reference() -> None:
    # A stored attestation's attestor_authority_reference is carried verbatim; the
    # registry neither reads nor resolves it.
    att = Attestation(
        attestation_id="att:auth",
        attestation_version="1",
        attestor_reference=AttestationPrincipalReference(principal_id="prn:a"),
        subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        subject_reference=AttestationSubjectReference(reference_id="auth:root:0001"),
        claim_type=AttestationClaimType.ISSUED_BY,
        claim_value="prn:issuer:root",
        claim_scope="scope:manifest",
        declared_purpose="purpose:onboarding",
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
        attestor_authority_reference="auth:root:0001",
    )
    registry = AttestationRegistry([att])
    assert (
        registry.get("att:auth", "1").attestor_authority_reference == "auth:root:0001"
    )
    assert not hasattr(registry, "resolve_authority")


def test_registry_does_not_verify_signature_reference() -> None:
    att = _attestation(
        signature_reference=AttestationSignatureReference(reference="sig:0001")
    )
    registry = AttestationRegistry([att])
    stored = registry.get("att:0001", "1")
    assert stored.signature_reference is not None
    assert not hasattr(registry, "verify_signature")
    assert not hasattr(stored, "signature_verified")


def test_registry_does_not_treat_authority_revoked_as_revocation() -> None:
    att = _attestation(claim_type=AttestationClaimType.AUTHORITY_REVOKED)
    registry = AttestationRegistry([att])
    stored = registry.get("att:0001", "1")
    assert stored.claim_type is AttestationClaimType.AUTHORITY_REVOKED
    # No authority state anywhere; the registry only holds the claim as data.
    assert not hasattr(registry, "revoke")
    assert "authority_status" not in stored.to_dict()
