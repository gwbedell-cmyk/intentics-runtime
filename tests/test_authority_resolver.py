"""Tests for the direct authority resolver (Sprint 31).

These tests pin the *first resolver behavior*: resolving an
``AuthorityResolutionInput`` into an ``AuthorityResolutionResult`` by direct
matching over the input's candidate records only, combining matched statuses under
the RFC-0007 precedence, and — crucially — doing nothing more. No delegation
chains, no revocation lookup, no version selection, no clock, no registry, no
trust, no decision. A matched ``active`` record is neither trusted nor authorized.

Consumers reach the resolver only through the public Runtime API; these tests
import it exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from intentics.runtime import (
    AuthorityPrincipalReference,
    AuthorityRecord,
    AuthorityResolutionInput,
    AuthorityResolutionResult,
    AuthorityScope,
    AuthorityStatus,
    DirectAuthorityResolver,
)

_T = datetime(2026, 7, 7, tzinfo=timezone.utc)
_SIGN = AuthorityScope(domain="manifest", operations=["sign"], resources=["*"])
_ATTEST = AuthorityScope(domain="manifest", operations=["attest"], resources=["*"])


def _record(
    authority_id: str = "auth:root:0001",
    authority_version: str = "1",
    subject: str = "prn:subject:alice",
    status: AuthorityStatus = AuthorityStatus.ACTIVE,
    purposes: tuple[str, ...] = ("purpose:onboarding",),
    scope: AuthorityScope = _SIGN,
    jurisdiction: str | None = None,
    valid_from: datetime | None = None,
    valid_until: datetime | None = None,
) -> AuthorityRecord:
    return AuthorityRecord(
        authority_id=authority_id,
        authority_version=authority_version,
        issuer_reference=AuthorityPrincipalReference(
            principal_id="prn:issuer:root", principal_kind="issuer"
        ),
        subject_reference=AuthorityPrincipalReference(
            principal_id=subject, principal_kind="subject"
        ),
        status=status,
        scopes=(scope,),
        purposes=purposes,
        jurisdiction=jurisdiction,
        valid_from=valid_from,
        valid_until=valid_until,
    )


def _input(
    candidates: tuple[AuthorityRecord, ...],
    subject: str = "prn:subject:alice",
    required_purpose: str = "purpose:onboarding",
    required_scope: AuthorityScope | None = None,
    required_jurisdiction: str | None = None,
    evaluation_time: datetime | None = None,
) -> AuthorityResolutionInput:
    return AuthorityResolutionInput(
        resolution_id="res:0001",
        trace_id="trace:0001",
        subject_principal_id=subject,
        required_purpose=required_purpose,
        candidate_authority_records=candidates,
        required_scope=required_scope,
        required_jurisdiction=required_jurisdiction,
        evaluation_time=evaluation_time,
    )


def _resolve(**kwargs: object) -> AuthorityResolutionResult:
    return DirectAuthorityResolver().resolve(_input(**kwargs))  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Single direct match resolves to that record's stored status
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", list(AuthorityStatus))
def test_single_direct_match_resolves_to_its_stored_status(
    status: AuthorityStatus,
) -> None:
    record = _record(status=status)
    result = _resolve(candidates=(record,))
    assert result.resolved_status is status
    assert result.matched_authority_records == (record,)
    assert result.unresolved_reasons == ()


def test_result_echoes_the_demand() -> None:
    result = _resolve(candidates=(_record(),))
    assert result.resolution_id == "res:0001"
    assert result.trace_id == "trace:0001"
    assert result.subject_principal_id == "prn:subject:alice"
    assert result.required_purpose == "purpose:onboarding"
    assert isinstance(result, AuthorityResolutionResult)


# ---------------------------------------------------------------------------
# Multiple matches combine by RFC-0007 precedence
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "dominant",
    [
        AuthorityStatus.REVOKED,
        AuthorityStatus.SUSPENDED,
        AuthorityStatus.EXPIRED,
        AuthorityStatus.INDETERMINATE,
    ],
)
def test_dominant_status_dominates_active(dominant: AuthorityStatus) -> None:
    active = _record(authority_id="auth:a", status=AuthorityStatus.ACTIVE)
    other = _record(authority_id="auth:b", status=dominant)
    result = _resolve(candidates=(active, other))
    assert result.resolved_status is dominant
    # Both matching records are cited (no selection, no collapse).
    assert result.matched_authority_records == (active, other)


def test_multiple_records_combine_by_precedence() -> None:
    records = (
        _record(authority_id="auth:a", status=AuthorityStatus.ACTIVE),
        _record(authority_id="auth:b", status=AuthorityStatus.EXPIRED),
        _record(authority_id="auth:c", status=AuthorityStatus.REVOKED),
        _record(authority_id="auth:d", status=AuthorityStatus.ACTIVE),
    )
    result = _resolve(candidates=records)
    assert result.resolved_status is AuthorityStatus.REVOKED
    assert result.matched_authority_records == records


def test_all_active_matches_resolve_active() -> None:
    records = (
        _record(authority_id="auth:a", status=AuthorityStatus.ACTIVE),
        _record(authority_id="auth:b", status=AuthorityStatus.ACTIVE),
    )
    result = _resolve(candidates=records)
    assert result.resolved_status is AuthorityStatus.ACTIVE


# ---------------------------------------------------------------------------
# No-match behavior: indeterminate + structured reason
# ---------------------------------------------------------------------------


def test_no_candidate_records_returns_indeterminate_with_reason() -> None:
    result = _resolve(candidates=())
    assert result.resolved_status is AuthorityStatus.INDETERMINATE
    assert result.matched_authority_records == ()
    assert len(result.unresolved_reasons) == 1
    assert result.unresolved_reasons[0].code == "no_candidate_records"


def test_subject_mismatch_returns_indeterminate_with_reason() -> None:
    record = _record(subject="prn:subject:bob")
    result = _resolve(candidates=(record,), subject="prn:subject:alice")
    assert result.resolved_status is AuthorityStatus.INDETERMINATE
    assert result.matched_authority_records == ()
    assert result.unresolved_reasons[0].code == "no_matching_authority"


def test_purpose_mismatch_returns_indeterminate_with_reason() -> None:
    record = _record(purposes=("purpose:reporting",))
    result = _resolve(candidates=(record,), required_purpose="purpose:onboarding")
    assert result.resolved_status is AuthorityStatus.INDETERMINATE
    assert result.unresolved_reasons[0].code == "no_matching_authority"


def test_scope_mismatch_returns_indeterminate_with_reason() -> None:
    record = _record(scope=_SIGN)
    result = _resolve(candidates=(record,), required_scope=_ATTEST)
    assert result.resolved_status is AuthorityStatus.INDETERMINATE
    assert result.unresolved_reasons[0].code == "no_matching_authority"


def test_jurisdiction_mismatch_returns_indeterminate_with_reason() -> None:
    record = _record(jurisdiction="jur:us")
    result = _resolve(candidates=(record,), required_jurisdiction="jur:eu")
    assert result.resolved_status is AuthorityStatus.INDETERMINATE
    assert result.unresolved_reasons[0].code == "no_matching_authority"


def test_scope_and_jurisdiction_match_when_present() -> None:
    record = _record(scope=_SIGN, jurisdiction="jur:eu")
    result = _resolve(
        candidates=(record,), required_scope=_SIGN, required_jurisdiction="jur:eu"
    )
    assert result.resolved_status is AuthorityStatus.ACTIVE
    assert result.matched_authority_records == (record,)


# ---------------------------------------------------------------------------
# Version policy: preserve order, keep all versions, no selection/supersession
# ---------------------------------------------------------------------------


def test_resolver_preserves_matched_ordering() -> None:
    a = _record(authority_id="auth:a", status=AuthorityStatus.ACTIVE)
    b = _record(authority_id="auth:b", status=AuthorityStatus.ACTIVE)
    c = _record(authority_id="auth:c", status=AuthorityStatus.ACTIVE)
    result = _resolve(candidates=(c, a, b))  # deliberately unsorted
    assert result.matched_authority_records == (c, a, b)


def test_resolver_preserves_all_matching_versions() -> None:
    v1 = _record(
        authority_id="auth:x", authority_version="1", status=AuthorityStatus.ACTIVE
    )
    v2 = _record(
        authority_id="auth:x", authority_version="2", status=AuthorityStatus.ACTIVE
    )
    result = _resolve(candidates=(v1, v2))
    assert result.matched_authority_records == (v1, v2)


def test_resolver_does_not_select_latest_version_or_supersede() -> None:
    # An active older version and a revoked newer version both match; the resolver
    # neither selects the "latest" nor supersedes — it combines by precedence.
    v1 = _record(
        authority_id="auth:x", authority_version="1", status=AuthorityStatus.ACTIVE
    )
    v2 = _record(
        authority_id="auth:x", authority_version="2", status=AuthorityStatus.REVOKED
    )
    result = _resolve(candidates=(v1, v2))
    assert result.matched_authority_records == (v1, v2)
    # Precedence (revoked dominates active), NOT latest-version selection.
    assert result.resolved_status is AuthorityStatus.REVOKED


# ---------------------------------------------------------------------------
# Status is stored, never computed from dates; no clock
# ---------------------------------------------------------------------------


def test_resolver_does_not_compute_expired_from_valid_until() -> None:
    # Stored status ACTIVE with a window entirely in the past → resolves ACTIVE,
    # NOT expired. The resolver reads the stored status and computes nothing.
    record = _record(
        status=AuthorityStatus.ACTIVE,
        valid_from=_T - timedelta(days=365),
        valid_until=_T - timedelta(days=1),
    )
    result = _resolve(candidates=(record,), evaluation_time=_T)
    assert result.resolved_status is AuthorityStatus.ACTIVE


def test_resolver_ignores_evaluation_time_for_status() -> None:
    record = _record(status=AuthorityStatus.ACTIVE, valid_until=_T - timedelta(days=1))
    with_time = _resolve(candidates=(record,), evaluation_time=_T)
    without_time = _resolve(candidates=(record,))
    assert with_time.resolved_status is without_time.resolved_status
    assert with_time.resolved_status is AuthorityStatus.ACTIVE


# ---------------------------------------------------------------------------
# Purity: no mutation, no clock/registry, closed over the input
# ---------------------------------------------------------------------------


def test_resolver_does_not_mutate_input() -> None:
    record = _record()
    resolution_input = _input(candidates=(record,))
    DirectAuthorityResolver().resolve(resolution_input)
    assert resolution_input.candidate_authority_records == (record,)
    assert resolution_input.resolution_id == "res:0001"
    assert resolution_input.subject_principal_id == "prn:subject:alice"


def test_resolver_does_not_mutate_records() -> None:
    record = _record()
    result = _resolve(candidates=(record,))
    # The matched record is the very same object, unmodified.
    assert result.matched_authority_records[0] is record
    assert record.status is AuthorityStatus.ACTIVE


def test_resolver_rejects_non_input() -> None:
    with pytest.raises(TypeError):
        DirectAuthorityResolver().resolve("res:0001")  # type: ignore[arg-type]


def test_resolver_module_reads_no_clock_and_no_registry() -> None:
    # The resolver's defining module imports no clock and no registry: it cannot
    # read time or look up an AuthorityRecordRegistry.
    globals_ = DirectAuthorityResolver.resolve.__globals__
    assert "datetime" not in globals_
    assert "AuthorityRecordRegistry" not in globals_


def test_resolver_has_no_trust_or_decision_surface() -> None:
    resolver = DirectAuthorityResolver()
    for attribute in (
        "evaluate_chain",
        "check_revocation",
        "select_latest",
        "supersede",
        "apply_trust_policy",
        "is_trusted",
        "authorize",
        "allow",
        "deny",
        "decide",
        "is_authorized",
        "enforce",
        "escalate",
        "score",
    ):
        assert not hasattr(resolver, attribute)


def test_resolver_is_deterministic() -> None:
    records = (
        _record(authority_id="auth:a", status=AuthorityStatus.ACTIVE),
        _record(authority_id="auth:b", status=AuthorityStatus.SUSPENDED),
    )
    first = DirectAuthorityResolver().resolve(_input(records))
    second = DirectAuthorityResolver().resolve(_input(records))
    assert first.resolved_status is second.resolved_status is AuthorityStatus.SUSPENDED
