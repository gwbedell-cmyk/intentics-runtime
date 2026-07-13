"""Tests for the attestation query mechanism (Sprint 36).

These tests pin *deterministic candidate selection only*: an
``AttestationQueryEngine`` filters ``Attestation`` objects by explicit fields
(literal equality, AND-combined), in source order. Querying candidates is not
validating attestations: it verifies no signature, resolves no reference or attestor
authority, infers no claim meaning, computes no lifecycle status, and applies no
trust. A returned attestation is neither trusted nor authoritative.

Consumers reach the query only through the public Runtime API; these tests import it
exactly as an application would.
"""

from __future__ import annotations

import pytest

from intentics.runtime import (
    Attestation,
    AttestationClaimType,
    AttestationLifecycleStatus,
    AttestationPrincipalReference,
    AttestationQuery,
    AttestationQueryEngine,
    AttestationRegistry,
    AttestationSignatureReference,
    AttestationSubjectReference,
    AttestationSubjectType,
)


def _attestation(
    attestation_id: str = "att:0001",
    attestation_version: str = "1",
    attestor_principal_id: str = "prn:attestor:root",
    attestor_authority_reference: str | None = None,
    subject_type: AttestationSubjectType = AttestationSubjectType.AUTHORITY_RECORD,
    subject_reference_id: str = "auth:root:0001",
    claim_type: AttestationClaimType = AttestationClaimType.ISSUED_BY,
    claim_value: str = "prn:issuer:root",
    claim_scope: str = "scope:manifest",
    declared_purpose: str = "purpose:onboarding",
    declared_jurisdiction: str | None = None,
    lifecycle_status: AttestationLifecycleStatus = AttestationLifecycleStatus.ACTIVE,
    package_reference: str | None = None,
    evaluation_record_reference: str | None = None,
    manifest_reference: str | None = None,
    signature_reference: str | None = None,
) -> Attestation:
    return Attestation(
        attestation_id=attestation_id,
        attestation_version=attestation_version,
        attestor_reference=AttestationPrincipalReference(
            principal_id=attestor_principal_id
        ),
        subject_type=subject_type,
        subject_reference=AttestationSubjectReference(
            reference_id=subject_reference_id
        ),
        claim_type=claim_type,
        claim_value=claim_value,
        claim_scope=claim_scope,
        declared_purpose=declared_purpose,
        lifecycle_status=lifecycle_status,
        attestor_authority_reference=attestor_authority_reference,
        declared_jurisdiction=declared_jurisdiction,
        package_reference=package_reference,
        evaluation_record_reference=evaluation_record_reference,
        manifest_reference=manifest_reference,
        signature_reference=(
            None
            if signature_reference is None
            else AttestationSignatureReference(reference=signature_reference)
        ),
    )


# ---------------------------------------------------------------------------
# Per-field filters
# ---------------------------------------------------------------------------


def test_filter_by_attestation_id() -> None:
    a = _attestation(attestation_id="att:a")
    b = _attestation(attestation_id="att:b")
    engine = AttestationQueryEngine([a, b])
    assert engine.run(AttestationQuery(attestation_id="att:b")) == (b,)


def test_filter_by_attestation_version() -> None:
    v1 = _attestation(attestation_id="att:x", attestation_version="1")
    v2 = _attestation(attestation_id="att:x", attestation_version="2")
    engine = AttestationQueryEngine([v1, v2])
    assert engine.run(AttestationQuery(attestation_version="2")) == (v2,)


def test_filter_by_attestor_principal_id() -> None:
    a = _attestation(attestation_id="att:a", attestor_principal_id="prn:a")
    b = _attestation(attestation_id="att:b", attestor_principal_id="prn:b")
    engine = AttestationQueryEngine([a, b])
    assert engine.run(AttestationQuery(attestor_principal_id="prn:a")) == (a,)


def test_filter_by_attestor_authority_reference_when_present() -> None:
    a = _attestation(attestation_id="att:a", attestor_authority_reference="auth:1")
    b = _attestation(attestation_id="att:b")  # None
    engine = AttestationQueryEngine([a, b])
    assert engine.run(AttestationQuery(attestor_authority_reference="auth:1")) == (a,)


def test_filter_by_subject_type() -> None:
    a = _attestation(
        attestation_id="att:a", subject_type=AttestationSubjectType.AUTHORITY_RECORD
    )
    b = _attestation(
        attestation_id="att:b", subject_type=AttestationSubjectType.EVALUATION_RECORD
    )
    engine = AttestationQueryEngine([a, b])
    result = engine.run(
        AttestationQuery(subject_type=AttestationSubjectType.EVALUATION_RECORD)
    )
    assert result == (b,)


def test_filter_by_subject_reference_id() -> None:
    a = _attestation(attestation_id="att:a", subject_reference_id="sub:a")
    b = _attestation(attestation_id="att:b", subject_reference_id="sub:b")
    engine = AttestationQueryEngine([a, b])
    assert engine.run(AttestationQuery(subject_reference_id="sub:b")) == (b,)


def test_filter_by_claim_type() -> None:
    a = _attestation(attestation_id="att:a", claim_type=AttestationClaimType.ISSUED_BY)
    b = _attestation(attestation_id="att:b", claim_type=AttestationClaimType.REVOKES)
    engine = AttestationQueryEngine([a, b])
    assert engine.run(AttestationQuery(claim_type=AttestationClaimType.REVOKES)) == (b,)


def test_filter_by_claim_value() -> None:
    a = _attestation(attestation_id="att:a", claim_value="v:a")
    b = _attestation(attestation_id="att:b", claim_value="v:b")
    engine = AttestationQueryEngine([a, b])
    assert engine.run(AttestationQuery(claim_value="v:a")) == (a,)


def test_filter_by_claim_scope() -> None:
    a = _attestation(attestation_id="att:a", claim_scope="scope:a")
    b = _attestation(attestation_id="att:b", claim_scope="scope:b")
    engine = AttestationQueryEngine([a, b])
    assert engine.run(AttestationQuery(claim_scope="scope:b")) == (b,)


def test_filter_by_declared_purpose() -> None:
    a = _attestation(attestation_id="att:a", declared_purpose="purpose:a")
    b = _attestation(attestation_id="att:b", declared_purpose="purpose:b")
    engine = AttestationQueryEngine([a, b])
    assert engine.run(AttestationQuery(declared_purpose="purpose:a")) == (a,)


def test_filter_by_declared_jurisdiction_when_present() -> None:
    a = _attestation(attestation_id="att:a", declared_jurisdiction="jur:eu")
    b = _attestation(attestation_id="att:b")  # None
    engine = AttestationQueryEngine([a, b])
    assert engine.run(AttestationQuery(declared_jurisdiction="jur:eu")) == (a,)


def test_filter_by_lifecycle_status_exact_no_precedence() -> None:
    a = _attestation(
        attestation_id="att:a", lifecycle_status=AttestationLifecycleStatus.ACTIVE
    )
    b = _attestation(
        attestation_id="att:b", lifecycle_status=AttestationLifecycleStatus.WITHDRAWN
    )
    engine = AttestationQueryEngine([a, b])
    # Exact-value match only: withdrawn does not "dominate" active here.
    result = engine.run(
        AttestationQuery(lifecycle_status=AttestationLifecycleStatus.ACTIVE)
    )
    assert result == (a,)


def test_filter_by_package_reference_when_present() -> None:
    a = _attestation(attestation_id="att:a", package_reference="pkg:1")
    b = _attestation(attestation_id="att:b")
    engine = AttestationQueryEngine([a, b])
    assert engine.run(AttestationQuery(package_reference="pkg:1")) == (a,)


def test_filter_by_evaluation_record_reference_when_present() -> None:
    a = _attestation(attestation_id="att:a", evaluation_record_reference="rec:1")
    b = _attestation(attestation_id="att:b")
    engine = AttestationQueryEngine([a, b])
    assert engine.run(AttestationQuery(evaluation_record_reference="rec:1")) == (a,)


def test_filter_by_manifest_reference_when_present() -> None:
    a = _attestation(attestation_id="att:a", manifest_reference="man:1")
    b = _attestation(attestation_id="att:b")
    engine = AttestationQueryEngine([a, b])
    assert engine.run(AttestationQuery(manifest_reference="man:1")) == (a,)


def test_filter_by_signature_reference_when_present() -> None:
    a = _attestation(attestation_id="att:a", signature_reference="sig:1")
    b = _attestation(attestation_id="att:b")  # None
    engine = AttestationQueryEngine([a, b])
    # Matches the opaque signature locator - this is not signature verification.
    assert engine.run(AttestationQuery(signature_reference="sig:1")) == (a,)


# ---------------------------------------------------------------------------
# AND semantics, empty query, no-match, ordering
# ---------------------------------------------------------------------------


def test_combined_filters_use_and_semantics() -> None:
    a = _attestation(
        attestation_id="att:a",
        claim_type=AttestationClaimType.ISSUED_BY,
        declared_purpose="purpose:onboarding",
    )
    b = _attestation(
        attestation_id="att:b",
        claim_type=AttestationClaimType.ISSUED_BY,
        declared_purpose="purpose:reporting",
    )
    engine = AttestationQueryEngine([a, b])
    match = engine.run(
        AttestationQuery(
            claim_type=AttestationClaimType.ISSUED_BY,
            declared_purpose="purpose:onboarding",
        )
    )
    assert match == (a,)
    # A second clause that no record satisfies collapses the AND to empty.
    assert (
        engine.run(
            AttestationQuery(
                claim_type=AttestationClaimType.ISSUED_BY, claim_value="nope"
            )
        )
        == ()
    )


def test_empty_query_returns_all_in_source_order() -> None:
    a = _attestation(attestation_id="att:a")
    b = _attestation(attestation_id="att:b")
    c = _attestation(attestation_id="att:c")
    engine = AttestationQueryEngine([c, a, b])
    assert AttestationQuery().is_empty()
    assert engine.run(AttestationQuery()) == (c, a, b)


def test_no_match_returns_empty_tuple() -> None:
    engine = AttestationQueryEngine([_attestation()])
    assert engine.run(AttestationQuery(attestation_id="att:absent")) == ()


def test_query_preserves_source_order() -> None:
    a = _attestation(attestation_id="att:a", declared_purpose="p")
    b = _attestation(attestation_id="att:b", declared_purpose="p")
    c = _attestation(attestation_id="att:c", declared_purpose="p")
    engine = AttestationQueryEngine([c, b, a])
    assert engine.run(AttestationQuery(declared_purpose="p")) == (c, b, a)


def test_engine_runs_over_a_registry_in_insertion_order() -> None:
    a = _attestation(attestation_id="att:a")
    b = _attestation(attestation_id="att:b")
    registry = AttestationRegistry([a, b])
    engine = AttestationQueryEngine(registry)
    assert engine.attestations() == (a, b)
    assert engine.run(AttestationQuery()) == (a, b)
    assert len(engine) == 2


# ---------------------------------------------------------------------------
# Invalid query / malformed values / invalid source
# ---------------------------------------------------------------------------


def test_unsupported_query_field_fails_clearly() -> None:
    with pytest.raises(TypeError):
        AttestationQuery(unknown_field="x")  # type: ignore[call-arg]


def test_malformed_query_values_fail_clearly() -> None:
    with pytest.raises((TypeError, ValueError)):
        AttestationQuery(attestation_id="")
    with pytest.raises(TypeError):
        AttestationQuery(attestation_id=123)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        AttestationQuery(subject_type="authority_record")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        AttestationQuery(lifecycle_status="active")  # type: ignore[arg-type]


def test_run_rejects_non_query() -> None:
    engine = AttestationQueryEngine([_attestation()])
    with pytest.raises(TypeError):
        engine.run("att:0001")  # type: ignore[arg-type]


def test_engine_rejects_invalid_source() -> None:
    with pytest.raises(TypeError):
        AttestationQueryEngine([_attestation(), "not-an-attestation"])  # type: ignore[list-item]
    with pytest.raises(TypeError):
        AttestationQueryEngine("att:0001")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Boundary: candidate selection, not validation
# ---------------------------------------------------------------------------


def test_query_returns_the_same_objects_unmodified() -> None:
    att = _attestation(lifecycle_status=AttestationLifecycleStatus.WITHDRAWN)
    engine = AttestationQueryEngine([att])
    (result,) = engine.run(AttestationQuery())
    assert result is att
    assert result.lifecycle_status is AttestationLifecycleStatus.WITHDRAWN


def test_query_engine_has_no_validation_or_decision_surface() -> None:
    engine = AttestationQueryEngine([_attestation()])
    for attribute in (
        "validate",
        "verify",
        "verify_signature",
        "resolve_authority",
        "resolve_reference",
        "apply_trust_policy",
        "is_trusted",
        "is_authoritative",
        "authorize",
        "decide",
        "revoke",
    ):
        assert not hasattr(engine, attribute)


def test_query_does_not_treat_authority_revoked_as_revocation() -> None:
    # authority_revoked is just a filterable claim_type value; querying for it
    # selects the attestation as a candidate, nothing more.
    revoking = _attestation(
        attestation_id="att:rev", claim_type=AttestationClaimType.AUTHORITY_REVOKED
    )
    other = _attestation(attestation_id="att:other")
    engine = AttestationQueryEngine([revoking, other])
    result = engine.run(
        AttestationQuery(claim_type=AttestationClaimType.AUTHORITY_REVOKED)
    )
    assert result == (revoking,)
    assert not hasattr(engine, "revoke")
    assert "authority_status" not in result[0].to_dict()


def test_lifecycle_filter_does_not_compute_status_from_window() -> None:
    # A withdrawn attestation is only found by an exact withdrawn filter - the query
    # never derives lifecycle from any window and never applies precedence.
    withdrawn = _attestation(
        attestation_id="att:w", lifecycle_status=AttestationLifecycleStatus.WITHDRAWN
    )
    engine = AttestationQueryEngine([withdrawn])
    assert (
        engine.run(AttestationQuery(lifecycle_status=AttestationLifecycleStatus.ACTIVE))
        == ()
    )
    assert engine.run(
        AttestationQuery(lifecycle_status=AttestationLifecycleStatus.WITHDRAWN)
    ) == (withdrawn,)
