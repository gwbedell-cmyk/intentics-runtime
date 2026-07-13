"""Tests for the RFC-0007 authority record object model (Sprint 25).

These tests pin the *object model only*: that valid authority records and their
typed parts can be constructed and structurally validated; that the RFC-0007
status set and its §20.3 precedence are represented faithfully; and — crucially —
that this layer confers, resolves, evaluates, and decides **nothing**. Authority
is not identity, signature, attestation, trust, or an authorization decision.

Consumers reach the model only through the public Runtime API; these tests import
it exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

# Consume the authority object model exactly as an application must: through the
# public Runtime API, never from intentics.runtime._internal.*.
from intentics.runtime import (
    AuthorityBoundary,
    AuthorityDelegationReference,
    AuthorityEvidenceReference,
    AuthorityPrincipalReference,
    AuthorityRecord,
    AuthorityScope,
    AuthorityStatus,
    dominant_authority_status,
)

_T = datetime(2026, 7, 7, tzinfo=timezone.utc)


def _issuer() -> AuthorityPrincipalReference:
    return AuthorityPrincipalReference(
        principal_id="prn:issuer:root",
        principal_kind="issuer",
        key_reference="key:root:2026-01",
    )


def _subject() -> AuthorityPrincipalReference:
    return AuthorityPrincipalReference(
        principal_id="prn:subject:alice",
        principal_kind="subject",
    )


def _scope() -> AuthorityScope:
    return AuthorityScope(domain="manifest", operations=["sign"], resources=["*"])


def _record(**overrides: object) -> AuthorityRecord:
    """Construct a valid AuthorityRecord, applying any field overrides."""
    fields: dict[str, object] = {
        "authority_id": "auth:root:0001",
        "authority_version": "1",
        "issuer_reference": _issuer(),
        "subject_reference": _subject(),
        "status": AuthorityStatus.ACTIVE,
        "scopes": (_scope(),),
        "purposes": ("purpose:onboarding",),
    }
    fields.update(overrides)
    return AuthorityRecord(**fields)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Construction and structural validity
# ---------------------------------------------------------------------------


def test_valid_authority_record_can_be_constructed() -> None:
    record = _record()
    assert record.authority_id == "auth:root:0001"
    assert record.authority_version == "1"
    assert record.issuer_reference.principal_id == "prn:issuer:root"
    assert record.subject_reference.principal_id == "prn:subject:alice"
    assert record.status is AuthorityStatus.ACTIVE
    assert record.scopes == (_scope(),)
    assert record.purposes == ("purpose:onboarding",)


def test_full_authority_record_round_trips_to_dict() -> None:
    record = _record(
        boundaries=(AuthorityBoundary(kind="context", reference="ctx:region-eu"),),
        jurisdiction="jur:eu",
        valid_from=_T,
        valid_until=_T + timedelta(days=365),
        delegation_references=(
            AuthorityDelegationReference(authority_id="auth:parent:0000"),
        ),
        evidence_references=(
            AuthorityEvidenceReference(
                reference_type="manifest", value="manifest-0001"
            ),
        ),
        metadata={"note": "example"},
    )
    data = record.to_dict()
    assert data["authority_id"] == "auth:root:0001"
    assert data["status"] == "active"
    assert data["scopes"] == [
        {"domain": "manifest", "operations": ["sign"], "resources": ["*"]}
    ]
    assert data["purposes"] == ["purpose:onboarding"]
    assert data["boundaries"] == [
        {"kind": "context", "reference": "ctx:region-eu", "satisfied_by": None}
    ]
    assert data["jurisdiction"] == "jur:eu"
    assert data["valid_from"] == _T.isoformat()
    assert data["valid_until"] == (_T + timedelta(days=365)).isoformat()
    assert data["delegation_references"] == [
        {"authority_id": "auth:parent:0000", "authority_version": None}
    ]
    # Evidence reference serializes its opaque kind under the RFC-0007 key "type".
    assert data["evidence_references"] == [
        {"type": "manifest", "value": "manifest-0001"}
    ]
    assert data["metadata"] == {"note": "example"}


def test_authority_record_is_immutable() -> None:
    record = _record()
    with pytest.raises((AttributeError, TypeError)):
        record.authority_id = "changed"  # type: ignore[misc]


def test_optional_fields_default_to_empty() -> None:
    record = _record()
    assert record.boundaries == ()
    assert record.jurisdiction is None
    assert record.valid_from is None
    assert record.valid_until is None
    assert record.delegation_references == ()
    assert record.evidence_references == ()
    assert dict(record.metadata) == {}


# ---------------------------------------------------------------------------
# Status states (RFC-0007 §20.1)
# ---------------------------------------------------------------------------


def test_status_set_is_exactly_the_rfc_0007_states() -> None:
    assert {status.value for status in AuthorityStatus} == {
        "active",
        "expired",
        "revoked",
        "suspended",
        "indeterminate",
    }


@pytest.mark.parametrize("status", list(AuthorityStatus))
def test_each_rfc_0007_status_is_accepted(status: AuthorityStatus) -> None:
    record = _record(status=status)
    assert record.status is status
    assert record.to_dict()["status"] == status.value


def test_unsupported_status_value_fails_clearly() -> None:
    with pytest.raises(ValueError):
        AuthorityStatus("pending")


def test_non_status_value_for_status_fails_clearly() -> None:
    with pytest.raises(TypeError):
        _record(status="active")


# ---------------------------------------------------------------------------
# Required-field validation (RFC-0007 §9, §12, §13, §22)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad", ["", 123, None])
def test_authority_id_is_required(bad: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _record(authority_id=bad)


@pytest.mark.parametrize("bad", ["", 123, None])
def test_authority_version_is_required(bad: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _record(authority_version=bad)


def test_issuer_reference_is_required_and_typed() -> None:
    with pytest.raises(TypeError):
        _record(issuer_reference="prn:issuer:root")


def test_subject_reference_is_required_and_typed() -> None:
    with pytest.raises(TypeError):
        _record(subject_reference="prn:subject:alice")


def test_principal_reference_requires_valid_kind() -> None:
    with pytest.raises(ValueError):
        AuthorityPrincipalReference(principal_id="prn:x", principal_kind="overlord")


def test_principal_reference_requires_principal_id() -> None:
    with pytest.raises((TypeError, ValueError)):
        AuthorityPrincipalReference(principal_id="", principal_kind="issuer")


# ---------------------------------------------------------------------------
# Scope / purpose structural validation (RFC-0007 §12, §13)
# ---------------------------------------------------------------------------


def test_scopes_are_validated_structurally() -> None:
    valid = AuthorityScope(
        domain="manifest", operations=["sign", "attest"], resources=["*"]
    )
    assert valid.operations == ("sign", "attest")
    # A scope must carry a domain and non-empty operations/resources.
    with pytest.raises((TypeError, ValueError)):
        AuthorityScope(domain="", operations=["sign"], resources=["*"])
    with pytest.raises((TypeError, ValueError)):
        AuthorityScope(domain="manifest", operations=[], resources=["*"])
    with pytest.raises((TypeError, ValueError)):
        AuthorityScope(domain="manifest", operations=["sign"], resources=[])


def test_scopes_must_be_a_non_empty_sequence_of_scope_objects() -> None:
    with pytest.raises((TypeError, ValueError)):
        _record(scopes=())
    with pytest.raises(TypeError):
        _record(scopes=("manifest",))


def test_purposes_are_validated_structurally() -> None:
    record = _record(purposes=("purpose:onboarding", "purpose:reporting"))
    assert record.purposes == ("purpose:onboarding", "purpose:reporting")
    with pytest.raises((TypeError, ValueError)):
        _record(purposes=())
    with pytest.raises((TypeError, ValueError)):
        _record(purposes=("",))
    with pytest.raises(TypeError):
        _record(purposes="purpose:onboarding")


# ---------------------------------------------------------------------------
# Validity window (structural only — NOT expiry computation, RFC-0007 §18)
# ---------------------------------------------------------------------------


def test_validity_window_accepts_ordered_bounds() -> None:
    record = _record(valid_from=_T, valid_until=_T + timedelta(days=1))
    assert record.valid_from == _T
    assert record.valid_until == _T + timedelta(days=1)


def test_validity_window_rejects_until_before_from() -> None:
    with pytest.raises(ValueError):
        _record(valid_from=_T, valid_until=_T - timedelta(days=1))


def test_validity_window_requires_timezone_aware_datetimes() -> None:
    naive = datetime(2026, 7, 7)  # deliberately naive (no tzinfo) for the test
    with pytest.raises(ValueError):
        _record(valid_from=naive)


def test_validity_window_bounds_are_independently_optional() -> None:
    assert _record(valid_from=_T).valid_until is None
    assert _record(valid_until=_T).valid_from is None


def test_status_is_not_computed_from_the_window() -> None:
    # A past window does NOT make the status 'expired' — status is represented,
    # not computed. The caller-supplied status is preserved verbatim.
    record = _record(
        status=AuthorityStatus.ACTIVE,
        valid_from=_T - timedelta(days=365),
        valid_until=_T - timedelta(days=1),
    )
    assert record.status is AuthorityStatus.ACTIVE


# ---------------------------------------------------------------------------
# Metadata validation
# ---------------------------------------------------------------------------


def test_metadata_validation_accepts_string_map() -> None:
    record = _record(metadata={"issued_by": "root", "note": "example"})
    assert dict(record.metadata) == {"issued_by": "root", "note": "example"}


def test_metadata_validation_rejects_non_string_values() -> None:
    with pytest.raises(TypeError):
        _record(metadata={"count": 3})


def test_metadata_is_read_only() -> None:
    record = _record(metadata={"a": "b"})
    with pytest.raises(TypeError):
        record.metadata["a"] = "c"  # type: ignore[index]


# ---------------------------------------------------------------------------
# Boundaries / evidence / delegation references (structural only)
# ---------------------------------------------------------------------------


def test_boundary_requires_a_known_kind() -> None:
    assert (
        AuthorityBoundary(kind="jurisdiction", reference="jur:eu").kind
        == "jurisdiction"
    )
    with pytest.raises(ValueError):
        AuthorityBoundary(kind="galactic", reference="ctx:x")


def test_evidence_reference_is_opaque_type_and_value() -> None:
    ref = AuthorityEvidenceReference(reference_type="signature", value="signature-0001")
    assert ref.to_dict() == {"type": "signature", "value": "signature-0001"}
    with pytest.raises((TypeError, ValueError)):
        AuthorityEvidenceReference(reference_type="", value="x")


def test_delegation_reference_records_linkage_only() -> None:
    ref = AuthorityDelegationReference(
        authority_id="auth:parent:0000", authority_version="2"
    )
    assert ref.to_dict() == {
        "authority_id": "auth:parent:0000",
        "authority_version": "2",
    }
    with pytest.raises((TypeError, ValueError)):
        AuthorityDelegationReference(authority_id="")


# ---------------------------------------------------------------------------
# Status precedence (RFC-0007 §20.3) — pure ordering only
# ---------------------------------------------------------------------------


def test_status_precedence_ranks_match_rfc_0007() -> None:
    # revoked ► suspended ► expired ► indeterminate ► active
    ranks = [
        AuthorityStatus.REVOKED.precedence,
        AuthorityStatus.SUSPENDED.precedence,
        AuthorityStatus.EXPIRED.precedence,
        AuthorityStatus.INDETERMINATE.precedence,
        AuthorityStatus.ACTIVE.precedence,
    ]
    assert ranks == sorted(ranks, reverse=True)
    assert len(set(ranks)) == len(ranks)


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        (
            AuthorityStatus.REVOKED,
            AuthorityStatus.INDETERMINATE,
            AuthorityStatus.REVOKED,
        ),
        (
            AuthorityStatus.SUSPENDED,
            AuthorityStatus.INDETERMINATE,
            AuthorityStatus.SUSPENDED,
        ),
        (
            AuthorityStatus.EXPIRED,
            AuthorityStatus.INDETERMINATE,
            AuthorityStatus.EXPIRED,
        ),
        (
            AuthorityStatus.INDETERMINATE,
            AuthorityStatus.ACTIVE,
            AuthorityStatus.INDETERMINATE,
        ),
        (AuthorityStatus.REVOKED, AuthorityStatus.SUSPENDED, AuthorityStatus.REVOKED),
        (AuthorityStatus.ACTIVE, AuthorityStatus.ACTIVE, AuthorityStatus.ACTIVE),
    ],
)
def test_dominant_authority_status_follows_precedence(
    a: AuthorityStatus, b: AuthorityStatus, expected: AuthorityStatus
) -> None:
    assert dominant_authority_status(a, b) is expected
    # Precedence combination is commutative.
    assert dominant_authority_status(b, a) is expected


def test_dominant_authority_status_requires_status_values() -> None:
    with pytest.raises(TypeError):
        dominant_authority_status("revoked", AuthorityStatus.ACTIVE)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        dominant_authority_status(AuthorityStatus.ACTIVE, "active")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Boundaries of the sprint: authority is not trust / authorization / signature,
# and this layer resolves / evaluates / decides nothing.
# ---------------------------------------------------------------------------


def test_active_authority_is_not_treated_as_trusted() -> None:
    record = _record(status=AuthorityStatus.ACTIVE)
    # There is no trust surface anywhere on the model.
    for attribute in ("is_trusted", "trusted", "trust", "trust_level"):
        assert not hasattr(record, attribute)
    assert not hasattr(AuthorityStatus, "TRUSTED")


def test_active_authority_is_not_treated_as_authorization() -> None:
    record = _record(status=AuthorityStatus.ACTIVE)
    # No allow/deny/authorize/enforce/decide behaviour exists on the model.
    for attribute in (
        "authorize",
        "allow",
        "deny",
        "enforce",
        "decide",
        "is_authorized",
        "escalate",
        "score",
    ):
        assert not hasattr(record, attribute)


def test_signature_presence_is_not_treated_as_authority() -> None:
    # A principal key_reference is an opaque locator, not authority; and the model
    # exposes no way to derive authority from a signature.
    record = _record()
    assert record.issuer_reference.key_reference == "key:root:2026-01"
    for attribute in ("verify", "verify_signature", "from_signature", "signature"):
        assert not hasattr(record, attribute)


def test_authority_model_performs_no_resolution_or_evaluation() -> None:
    record = _record()
    # No resolution / chain / revocation / trust / attestation / package /
    # decision surface exists on the object model.
    for attribute in (
        "resolve",
        "resolve_authority",
        "evaluate",
        "evaluate_chain",
        "check_revocation",
        "revoke",
        "apply_trust_policy",
        "validate_attestation",
        "evaluate_package",
    ):
        assert not hasattr(record, attribute)


def test_dominant_helper_reads_no_external_fact() -> None:
    # The precedence helper combines two given statuses only; it takes no record,
    # no time, and no revocation material.
    import inspect

    signature = inspect.signature(dominant_authority_status)
    assert list(signature.parameters) == ["first", "second"]
