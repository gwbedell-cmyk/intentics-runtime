"""Tests for the authority record query mechanism (Sprint 28).

These tests pin *candidate selection only*: filtering ``AuthorityRecord`` objects
by explicit fields (AND-combined), deterministic source ordering, the documented
empty-query / no-match / invalid-query behavior, and — crucially — that the query
resolves, selects versions, and decides **nothing**. Querying candidates is not
resolving authority; a returned ``active`` record is neither trusted nor
authorized.

Consumers reach the query only through the public Runtime API; these tests import
it exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from intentics.runtime import (
    AuthorityPrincipalReference,
    AuthorityRecord,
    AuthorityRecordQuery,
    AuthorityRecordQueryEngine,
    AuthorityRecordRegistry,
    AuthorityScope,
    AuthorityStatus,
)

_SIGN = AuthorityScope(domain="manifest", operations=["sign"], resources=["*"])
_ATTEST = AuthorityScope(domain="manifest", operations=["attest"], resources=["*"])


def _record(
    authority_id: str = "auth:root:0001",
    authority_version: str = "1",
    issuer: str = "prn:issuer:root",
    subject: str = "prn:subject:alice",
    status: AuthorityStatus = AuthorityStatus.ACTIVE,
    purposes: tuple[str, ...] = ("purpose:onboarding",),
    scope: AuthorityScope = _SIGN,
    jurisdiction: str | None = None,
) -> AuthorityRecord:
    return AuthorityRecord(
        authority_id=authority_id,
        authority_version=authority_version,
        issuer_reference=AuthorityPrincipalReference(
            principal_id=issuer, principal_kind="issuer"
        ),
        subject_reference=AuthorityPrincipalReference(
            principal_id=subject, principal_kind="subject"
        ),
        status=status,
        scopes=(scope,),
        purposes=purposes,
        jurisdiction=jurisdiction,
    )


def _engine(*records: AuthorityRecord) -> AuthorityRecordQueryEngine:
    return AuthorityRecordQueryEngine(records)


# ---------------------------------------------------------------------------
# Filtering by each explicit field
# ---------------------------------------------------------------------------


def test_query_by_authority_id() -> None:
    a = _record(authority_id="auth:a")
    b = _record(authority_id="auth:b")
    engine = _engine(a, b)
    assert engine.run(AuthorityRecordQuery(authority_id="auth:a")) == (a,)


def test_query_by_authority_version() -> None:
    v1 = _record(authority_id="auth:x", authority_version="1")
    v2 = _record(authority_id="auth:x", authority_version="2")
    engine = _engine(v1, v2)
    assert engine.run(AuthorityRecordQuery(authority_version="2")) == (v2,)


def test_query_by_issuer_reference() -> None:
    a = _record(issuer="prn:issuer:root")
    b = _record(authority_id="auth:b", issuer="prn:issuer:other")
    engine = _engine(a, b)
    assert engine.run(AuthorityRecordQuery(issuer_principal_id="prn:issuer:root")) == (
        a,
    )


def test_query_by_subject_reference() -> None:
    a = _record(subject="prn:subject:alice")
    b = _record(authority_id="auth:b", subject="prn:subject:bob")
    engine = _engine(a, b)
    assert engine.run(AuthorityRecordQuery(subject_principal_id="prn:subject:bob")) == (
        b,
    )


def test_query_by_status() -> None:
    a = _record(authority_id="auth:a", status=AuthorityStatus.ACTIVE)
    b = _record(authority_id="auth:b", status=AuthorityStatus.REVOKED)
    engine = _engine(a, b)
    assert engine.run(AuthorityRecordQuery(status=AuthorityStatus.REVOKED)) == (b,)


def test_query_by_purpose() -> None:
    a = _record(authority_id="auth:a", purposes=("purpose:onboarding",))
    b = _record(authority_id="auth:b", purposes=("purpose:reporting",))
    c = _record(authority_id="auth:c", purposes=("purpose:onboarding", "purpose:audit"))
    engine = _engine(a, b, c)
    assert engine.run(AuthorityRecordQuery(purpose="purpose:onboarding")) == (a, c)


def test_query_by_scope() -> None:
    a = _record(authority_id="auth:a", scope=_SIGN)
    b = _record(authority_id="auth:b", scope=_ATTEST)
    engine = _engine(a, b)
    assert engine.run(AuthorityRecordQuery(scope=_ATTEST)) == (b,)


def test_query_by_jurisdiction_when_present() -> None:
    eu = _record(authority_id="auth:eu", jurisdiction="jur:eu")
    us = _record(authority_id="auth:us", jurisdiction="jur:us")
    none = _record(authority_id="auth:none", jurisdiction=None)
    engine = _engine(eu, us, none)
    assert engine.run(AuthorityRecordQuery(jurisdiction="jur:eu")) == (eu,)
    # A record without a jurisdiction never matches a jurisdiction filter.
    assert none not in engine.run(AuthorityRecordQuery(jurisdiction="jur:eu"))


# ---------------------------------------------------------------------------
# AND semantics for combined filters
# ---------------------------------------------------------------------------


def test_combined_filters_use_and_semantics() -> None:
    a = _record(
        authority_id="auth:a",
        subject="prn:subject:alice",
        status=AuthorityStatus.ACTIVE,
    )
    b = _record(
        authority_id="auth:a2",
        subject="prn:subject:alice",
        status=AuthorityStatus.REVOKED,
    )
    c = _record(
        authority_id="auth:c", subject="prn:subject:bob", status=AuthorityStatus.ACTIVE
    )
    engine = _engine(a, b, c)
    result = engine.run(
        AuthorityRecordQuery(
            subject_principal_id="prn:subject:alice", status=AuthorityStatus.ACTIVE
        )
    )
    # Only the record matching BOTH filters is returned.
    assert result == (a,)


def test_combined_filters_with_no_common_match_returns_empty() -> None:
    a = _record(subject="prn:subject:alice", status=AuthorityStatus.ACTIVE)
    engine = _engine(a)
    result = engine.run(
        AuthorityRecordQuery(
            subject_principal_id="prn:subject:alice", status=AuthorityStatus.REVOKED
        )
    )
    assert result == ()


# ---------------------------------------------------------------------------
# Empty-query and no-match behavior
# ---------------------------------------------------------------------------


def test_empty_query_returns_all_records_in_order() -> None:
    a = _record(authority_id="auth:a")
    b = _record(authority_id="auth:b")
    c = _record(authority_id="auth:c")
    engine = _engine(a, b, c)
    assert engine.run(AuthorityRecordQuery()) == (a, b, c)
    assert AuthorityRecordQuery().is_empty() is True
    assert AuthorityRecordQuery(authority_id="auth:a").is_empty() is False


def test_no_match_returns_empty_tuple_not_error() -> None:
    engine = _engine(_record(authority_id="auth:a"))
    result = engine.run(AuthorityRecordQuery(authority_id="auth:absent"))
    assert result == ()


def test_query_over_empty_source_returns_empty() -> None:
    engine = AuthorityRecordQueryEngine()
    assert engine.run(AuthorityRecordQuery()) == ()
    assert len(engine) == 0


# ---------------------------------------------------------------------------
# Sources: registry and iterable; deterministic ordering
# ---------------------------------------------------------------------------


def test_query_over_registry_preserves_insertion_order() -> None:
    a = _record(authority_id="auth:a")
    b = _record(authority_id="auth:b")
    c = _record(authority_id="auth:c")
    registry = AuthorityRecordRegistry([a, b, c])
    engine = AuthorityRecordQueryEngine(registry)
    assert engine.run(AuthorityRecordQuery()) == (a, b, c)


def test_query_preserves_list_order() -> None:
    a = _record(authority_id="auth:a", status=AuthorityStatus.ACTIVE)
    b = _record(authority_id="auth:b", status=AuthorityStatus.ACTIVE)
    c = _record(authority_id="auth:c", status=AuthorityStatus.ACTIVE)
    engine = _engine(c, a, b)  # deliberately not sorted
    assert engine.run(AuthorityRecordQuery(status=AuthorityStatus.ACTIVE)) == (c, a, b)


def test_engine_snapshot_is_independent_of_later_registry_mutation() -> None:
    a = _record(authority_id="auth:a")
    registry = AuthorityRecordRegistry([a])
    engine = AuthorityRecordQueryEngine(registry)
    registry.add(_record(authority_id="auth:b"))
    # The engine snapshotted at construction; the later add is not visible.
    assert engine.run(AuthorityRecordQuery()) == (a,)


# ---------------------------------------------------------------------------
# Invalid query and source behavior
# ---------------------------------------------------------------------------


def test_unsupported_query_field_fails_clearly() -> None:
    with pytest.raises(TypeError):
        AuthorityRecordQuery(role="issuer")  # type: ignore[call-arg]


def test_malformed_query_value_fails_clearly() -> None:
    with pytest.raises((TypeError, ValueError)):
        AuthorityRecordQuery(authority_id=123)  # type: ignore[arg-type]
    with pytest.raises((TypeError, ValueError)):
        AuthorityRecordQuery(authority_id="")
    with pytest.raises(TypeError):
        AuthorityRecordQuery(status="active")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        AuthorityRecordQuery(scope="manifest")  # type: ignore[arg-type]


def test_run_rejects_non_query() -> None:
    engine = _engine(_record())
    with pytest.raises(TypeError):
        engine.run("authority_id=auth:a")  # type: ignore[arg-type]


def test_engine_rejects_non_record_source_items() -> None:
    with pytest.raises(TypeError):
        AuthorityRecordQueryEngine([_record(), "not-a-record"])  # type: ignore[list-item]


def test_engine_rejects_non_iterable_source() -> None:
    with pytest.raises(TypeError):
        AuthorityRecordQueryEngine(42)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        AuthorityRecordQueryEngine("auth:a")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Candidate selection only — no resolution / version selection / inference
# ---------------------------------------------------------------------------


def test_query_returns_candidate_records_verbatim() -> None:
    a = _record(authority_id="auth:a")
    engine = _engine(a)
    (result,) = engine.run(AuthorityRecordQuery(authority_id="auth:a"))
    assert result is a


def test_query_does_not_select_highest_version_or_collapse() -> None:
    v1 = _record(authority_id="auth:x", authority_version="1")
    v2 = _record(authority_id="auth:x", authority_version="2")
    v3 = _record(authority_id="auth:x", authority_version="3")
    engine = _engine(v1, v2, v3)
    # All versions are returned; none is selected as "latest" and none collapsed.
    assert engine.run(AuthorityRecordQuery(authority_id="auth:x")) == (v1, v2, v3)


def test_query_does_not_apply_supersession() -> None:
    # A revoked newer version and an active older version both come back; the
    # query neither supersedes nor drops either.
    v1 = _record(
        authority_id="auth:x", authority_version="1", status=AuthorityStatus.ACTIVE
    )
    v2 = _record(
        authority_id="auth:x", authority_version="2", status=AuthorityStatus.REVOKED
    )
    engine = _engine(v1, v2)
    assert engine.run(AuthorityRecordQuery(authority_id="auth:x")) == (v1, v2)


def test_purpose_filter_is_literal_not_coverage() -> None:
    # A record whose purposes is ["*"] does NOT match a concrete purpose filter —
    # that would be RFC-0007 §13 coverage matching (resolution), not querying.
    wild = _record(authority_id="auth:wild", purposes=("*",))
    engine = _engine(wild)
    assert engine.run(AuthorityRecordQuery(purpose="purpose:onboarding")) == ()
    # It matches only a literal "*" purpose filter.
    assert engine.run(AuthorityRecordQuery(purpose="*")) == (wild,)


def test_jurisdiction_filter_is_literal_not_global_expansion() -> None:
    # A jur:global record does NOT match a jur:eu filter (no §15 expansion).
    glob = _record(authority_id="auth:g", jurisdiction="jur:global")
    engine = _engine(glob)
    assert engine.run(AuthorityRecordQuery(jurisdiction="jur:eu")) == ()
    assert engine.run(AuthorityRecordQuery(jurisdiction="jur:global")) == (glob,)


def test_status_filter_is_exact_not_precedence() -> None:
    # Filtering by status is exact-value equality; precedence is not applied.
    active = _record(authority_id="auth:a", status=AuthorityStatus.ACTIVE)
    revoked = _record(authority_id="auth:r", status=AuthorityStatus.REVOKED)
    engine = _engine(active, revoked)
    assert engine.run(AuthorityRecordQuery(status=AuthorityStatus.ACTIVE)) == (active,)


def test_query_does_not_compute_status_from_dates() -> None:
    # A record with a past window but stored status ACTIVE still matches an ACTIVE
    # filter and does NOT match an EXPIRED filter — no status is derived from time.
    past = AuthorityRecord(
        authority_id="auth:past",
        authority_version="1",
        issuer_reference=AuthorityPrincipalReference(
            principal_id="prn:issuer:root", principal_kind="issuer"
        ),
        subject_reference=AuthorityPrincipalReference(
            principal_id="prn:subject:alice", principal_kind="subject"
        ),
        status=AuthorityStatus.ACTIVE,
        scopes=(_SIGN,),
        purposes=("purpose:onboarding",),
        valid_from=datetime(2000, 1, 1, tzinfo=timezone.utc),
        valid_until=datetime(2001, 1, 1, tzinfo=timezone.utc),
    )
    engine = _engine(past)
    assert engine.run(AuthorityRecordQuery(status=AuthorityStatus.ACTIVE)) == (past,)
    assert engine.run(AuthorityRecordQuery(status=AuthorityStatus.EXPIRED)) == ()


def test_query_does_not_mutate_source_records() -> None:
    a = _record(authority_id="auth:a")
    records = [a]
    engine = AuthorityRecordQueryEngine(records)
    engine.run(AuthorityRecordQuery(authority_id="auth:a"))
    assert records == [a]
    assert engine.records() == (a,)


def test_query_has_no_resolution_or_decision_surface() -> None:
    engine = _engine(_record())
    query = AuthorityRecordQuery()
    for attribute in (
        "resolve",
        "resolve_authority",
        "select_latest",
        "latest",
        "supersede",
        "evaluate_chain",
        "check_revocation",
        "apply_trust_policy",
        "authorize",
        "allow",
        "deny",
        "decide",
        "is_trusted",
    ):
        assert not hasattr(engine, attribute)
        assert not hasattr(query, attribute)
