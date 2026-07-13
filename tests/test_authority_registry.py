"""Tests for the authority record registry (Sprint 26).

These tests pin the *collection layer only*: that authority records can be added,
deduplicated, retrieved, listed, and checked for existence by their
``(authority_id, authority_version)`` identity; that the identity policy behaves
as documented; and — crucially — that the registry resolves, evaluates, and
decides **nothing**. Storing authority is not resolving it; a held ``active``
record is neither trusted nor authorized.

Consumers reach the registry only through the public Runtime API; these tests
import it exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

# Consume the registry and object model exactly as an application must: through
# the public Runtime API, never from intentics.runtime._internal.*.
from intentics.runtime import (
    AuthorityPrincipalReference,
    AuthorityRecord,
    AuthorityRecordNotFoundError,
    AuthorityRecordRegistry,
    AuthorityRecordRegistryError,
    AuthorityScope,
    AuthorityStatus,
    DuplicateAuthorityRecordError,
)

_T = datetime(2026, 7, 7, tzinfo=timezone.utc)


def _record(
    authority_id: str = "auth:root:0001",
    authority_version: str = "1",
    status: AuthorityStatus = AuthorityStatus.ACTIVE,
) -> AuthorityRecord:
    return AuthorityRecord(
        authority_id=authority_id,
        authority_version=authority_version,
        issuer_reference=AuthorityPrincipalReference(
            principal_id="prn:issuer:root", principal_kind="issuer"
        ),
        subject_reference=AuthorityPrincipalReference(
            principal_id="prn:subject:alice", principal_kind="subject"
        ),
        status=status,
        scopes=(
            AuthorityScope(domain="manifest", operations=["sign"], resources=["*"]),
        ),
        purposes=("purpose:onboarding",),
    )


# ---------------------------------------------------------------------------
# Adding, retrieving, listing, existence
# ---------------------------------------------------------------------------


def test_a_valid_authority_record_can_be_added() -> None:
    registry = AuthorityRecordRegistry()
    record = _record()
    registry.add(record)
    assert len(registry) == 1
    assert registry.get("auth:root:0001", "1") is record


def test_multiple_valid_records_can_be_added() -> None:
    registry = AuthorityRecordRegistry()
    a = _record(authority_id="auth:root:0001")
    b = _record(authority_id="auth:root:0002")
    registry.add_all([a, b])
    assert len(registry) == 2
    assert registry.records() == (a, b)


def test_records_can_be_added_via_constructor() -> None:
    a = _record(authority_id="auth:root:0001")
    b = _record(authority_id="auth:root:0002")
    registry = AuthorityRecordRegistry([a, b])
    assert registry.records() == (a, b)


def test_record_can_be_retrieved_by_identity() -> None:
    record = _record(authority_id="auth:scoped:0002", authority_version="3")
    registry = AuthorityRecordRegistry([record])
    assert registry.get("auth:scoped:0002", "3") is record


def test_all_records_can_be_listed_in_insertion_order() -> None:
    a = _record(authority_id="auth:a")
    b = _record(authority_id="auth:b")
    c = _record(authority_id="auth:c")
    registry = AuthorityRecordRegistry([a, b, c])
    assert registry.records() == (a, b, c)
    assert list(registry) == [a, b, c]
    assert registry.identities() == (
        ("auth:a", "1"),
        ("auth:b", "1"),
        ("auth:c", "1"),
    )


def test_existence_checks_work() -> None:
    registry = AuthorityRecordRegistry([_record()])
    assert registry.contains("auth:root:0001", "1") is True
    assert registry.contains("auth:root:0001", "2") is False
    assert registry.contains("auth:absent", "1") is False
    # The `in` operator accepts the identity pair.
    assert ("auth:root:0001", "1") in registry
    assert ("auth:root:0001", "2") not in registry


def test_empty_registry_has_no_records() -> None:
    registry = AuthorityRecordRegistry()
    assert len(registry) == 0
    assert registry.records() == ()
    assert registry.identities() == ()
    assert list(registry) == []


# ---------------------------------------------------------------------------
# Authority identity policy: (authority_id, authority_version)
# ---------------------------------------------------------------------------


def test_identity_is_authority_id_plus_version() -> None:
    # Same authority_id, different version => distinct identities, both stored.
    v1 = _record(authority_id="auth:root:0001", authority_version="1")
    v2 = _record(authority_id="auth:root:0001", authority_version="2")
    registry = AuthorityRecordRegistry([v1, v2])
    assert len(registry) == 2
    assert registry.get("auth:root:0001", "1") is v1
    assert registry.get("auth:root:0001", "2") is v2
    assert registry.identities() == (
        ("auth:root:0001", "1"),
        ("auth:root:0001", "2"),
    )


def test_duplicate_identity_fails_clearly() -> None:
    registry = AuthorityRecordRegistry([_record()])
    with pytest.raises(DuplicateAuthorityRecordError) as excinfo:
        registry.add(_record())
    assert excinfo.value.authority_id == "auth:root:0001"
    assert excinfo.value.authority_version == "1"
    # The duplicate is rejected; the registry is unchanged.
    assert len(registry) == 1


def test_duplicate_differing_only_by_content_still_fails() -> None:
    # Identity is (id, version) — a different *status* under the same identity is
    # still a duplicate; the registry does not merge, replace, or supersede.
    registry = AuthorityRecordRegistry([_record(status=AuthorityStatus.ACTIVE)])
    with pytest.raises(DuplicateAuthorityRecordError):
        registry.add(_record(status=AuthorityStatus.REVOKED))
    assert registry.get("auth:root:0001", "1").status is AuthorityStatus.ACTIVE


def test_duplicate_error_is_a_registry_error() -> None:
    assert issubclass(DuplicateAuthorityRecordError, AuthorityRecordRegistryError)
    assert issubclass(AuthorityRecordNotFoundError, AuthorityRecordRegistryError)


# ---------------------------------------------------------------------------
# Failure modes
# ---------------------------------------------------------------------------


def test_missing_lookup_fails_clearly() -> None:
    registry = AuthorityRecordRegistry([_record()])
    with pytest.raises(AuthorityRecordNotFoundError) as excinfo:
        registry.get("auth:absent", "1")
    assert excinfo.value.authority_id == "auth:absent"
    assert excinfo.value.authority_version == "1"


def test_missing_lookup_wrong_version_fails_clearly() -> None:
    registry = AuthorityRecordRegistry([_record(authority_version="1")])
    with pytest.raises(AuthorityRecordNotFoundError):
        registry.get("auth:root:0001", "2")


def test_invalid_record_object_fails_clearly() -> None:
    registry = AuthorityRecordRegistry()
    with pytest.raises(TypeError):
        registry.add("auth:root:0001")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        registry.add(object())  # type: ignore[arg-type]


def test_invalid_identifier_lookup_fails_clearly() -> None:
    registry = AuthorityRecordRegistry([_record()])
    with pytest.raises(TypeError):
        registry.get(123, "1")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        registry.get("auth:root:0001", 1)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        registry.contains(None, "1")  # type: ignore[arg-type]


def test_add_all_is_sequential_not_transactional() -> None:
    registry = AuthorityRecordRegistry()
    good = _record(authority_id="auth:a")
    dup_a = _record(authority_id="auth:a")
    with pytest.raises(DuplicateAuthorityRecordError):
        registry.add_all([good, dup_a])
    # The record preceding the duplicate was already added.
    assert registry.contains("auth:a", "1")
    assert len(registry) == 1


# ---------------------------------------------------------------------------
# RFC-0007 status values remain represented correctly (never recomputed)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", list(AuthorityStatus))
def test_all_rfc_0007_statuses_are_stored_verbatim(status: AuthorityStatus) -> None:
    record = _record(authority_id=f"auth:{status.value}", status=status)
    registry = AuthorityRecordRegistry([record])
    stored = registry.get(f"auth:{status.value}", "1")
    assert stored.status is status


def test_registry_does_not_recompute_status_from_content() -> None:
    # A record whose window is entirely in the past keeps its stored status; the
    # registry does not derive 'expired' (that would be resolution).
    record = _record()
    record_expired_window = AuthorityRecord(
        authority_id="auth:past",
        authority_version="1",
        issuer_reference=record.issuer_reference,
        subject_reference=record.subject_reference,
        status=AuthorityStatus.ACTIVE,
        scopes=record.scopes,
        purposes=record.purposes,
        valid_from=datetime(2000, 1, 1, tzinfo=timezone.utc),
        valid_until=datetime(2001, 1, 1, tzinfo=timezone.utc),
    )
    registry = AuthorityRecordRegistry([record_expired_window])
    assert registry.get("auth:past", "1").status is AuthorityStatus.ACTIVE


# ---------------------------------------------------------------------------
# Boundaries of the sprint: descriptive storage only.
# ---------------------------------------------------------------------------


def test_registry_does_not_resolve_authority() -> None:
    registry = AuthorityRecordRegistry([_record()])
    for attribute in (
        "resolve",
        "resolve_authority",
        "resolve_demand",
        "cover",
        "covers",
        "matches",
        "select",
    ):
        assert not hasattr(registry, attribute)


def test_registry_does_not_evaluate_delegation_chains() -> None:
    registry = AuthorityRecordRegistry([_record()])
    for attribute in (
        "evaluate",
        "evaluate_chain",
        "chain",
        "build_chain",
        "delegate",
        "attenuate",
    ):
        assert not hasattr(registry, attribute)


def test_registry_does_not_check_revocation() -> None:
    registry = AuthorityRecordRegistry([_record()])
    for attribute in ("check_revocation", "revoke", "is_revoked", "revocation"):
        assert not hasattr(registry, attribute)


def test_registry_does_not_treat_active_as_trusted() -> None:
    registry = AuthorityRecordRegistry([_record(status=AuthorityStatus.ACTIVE)])
    for attribute in ("is_trusted", "trusted", "trust", "apply_trust_policy"):
        assert not hasattr(registry, attribute)


def test_registry_does_not_treat_active_as_authorization() -> None:
    registry = AuthorityRecordRegistry([_record(status=AuthorityStatus.ACTIVE)])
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
        assert not hasattr(registry, attribute)


def test_registry_does_not_treat_signature_presence_as_authority() -> None:
    registry = AuthorityRecordRegistry([_record()])
    for attribute in ("verify", "verify_signature", "from_signature", "signature"):
        assert not hasattr(registry, attribute)


def test_registry_does_not_validate_attestations_or_packages() -> None:
    registry = AuthorityRecordRegistry([_record()])
    for attribute in (
        "validate_attestation",
        "attest",
        "evaluate_package",
        "load_package",
    ):
        assert not hasattr(registry, attribute)
