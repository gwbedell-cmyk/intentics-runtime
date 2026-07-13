"""Tests for the coverage-aware authority resolver (Sprint 33).

These tests pin the *second resolver behavior*: resolving an
``AuthorityResolutionInput`` into an ``AuthorityResolutionResult`` by
coverage-aware direct matching (RFC-0007 wildcard purpose/scope + global
jurisdiction, via the Sprint 32 ``AuthorityCoverageMatcher``) over the input's
candidate records only, combining matched statuses under the RFC-0007 precedence.
It does nothing more: no chains, no revocation, no version selection, no clock, no
registry, no trust, no decision. A covering ``active`` record is neither trusted
nor authorized. The Sprint 31 direct resolver's literal semantics stay unchanged.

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
    CoverageAwareAuthorityResolver,
    DirectAuthorityResolver,
)

_T = datetime(2026, 7, 7, tzinfo=timezone.utc)
_SIGN = AuthorityScope(domain="manifest", operations=["sign"], resources=["report"])
_SIGN_ANY = AuthorityScope(domain="manifest", operations=["*"], resources=["*"])
_LEDGER = AuthorityScope(domain="ledger", operations=["sign"], resources=["report"])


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
    return CoverageAwareAuthorityResolver().resolve(_input(**kwargs))  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Purpose coverage
# ---------------------------------------------------------------------------


def test_exact_purpose_resolves() -> None:
    record = _record(purposes=("purpose:onboarding",))
    result = _resolve(candidates=(record,), required_purpose="purpose:onboarding")
    assert result.resolved_status is AuthorityStatus.ACTIVE
    assert result.matched_authority_records == (record,)


def test_purpose_wildcard_resolves() -> None:
    record = _record(purposes=("*",))
    result = _resolve(candidates=(record,), required_purpose="purpose:anything")
    assert result.resolved_status is AuthorityStatus.ACTIVE
    assert result.matched_authority_records == (record,)


def test_nonmatching_purpose_returns_indeterminate() -> None:
    record = _record(purposes=("purpose:reporting",))
    result = _resolve(candidates=(record,), required_purpose="purpose:onboarding")
    assert result.resolved_status is AuthorityStatus.INDETERMINATE
    assert result.matched_authority_records == ()
    assert result.unresolved_reasons[0].code == "no_matching_authority"


# ---------------------------------------------------------------------------
# Scope coverage
# ---------------------------------------------------------------------------


def test_exact_scope_resolves() -> None:
    result = _resolve(candidates=(_record(scope=_SIGN),), required_scope=_SIGN)
    assert result.resolved_status is AuthorityStatus.ACTIVE


def test_scope_wildcard_resolves() -> None:
    required = AuthorityScope(
        domain="manifest", operations=["publish"], resources=["ledger"]
    )
    result = _resolve(candidates=(_record(scope=_SIGN_ANY),), required_scope=required)
    assert result.resolved_status is AuthorityStatus.ACTIVE


def test_nonmatching_scope_returns_indeterminate() -> None:
    required = AuthorityScope(
        domain="manifest", operations=["publish"], resources=["report"]
    )
    result = _resolve(candidates=(_record(scope=_SIGN),), required_scope=required)
    assert result.resolved_status is AuthorityStatus.INDETERMINATE
    assert result.unresolved_reasons[0].code == "no_matching_authority"


def test_no_domain_wildcard_is_applied() -> None:
    # A "*" operation/resource grant in a *different domain* still does not cover.
    ledger_any = AuthorityScope(domain="ledger", operations=["*"], resources=["*"])
    result = _resolve(candidates=(_record(scope=ledger_any),), required_scope=_SIGN)
    assert result.resolved_status is AuthorityStatus.INDETERMINATE


# ---------------------------------------------------------------------------
# Jurisdiction coverage
# ---------------------------------------------------------------------------


def test_exact_jurisdiction_resolves() -> None:
    result = _resolve(
        candidates=(_record(jurisdiction="jur:eu"),), required_jurisdiction="jur:eu"
    )
    assert result.resolved_status is AuthorityStatus.ACTIVE


def test_global_jurisdiction_resolves() -> None:
    result = _resolve(
        candidates=(_record(jurisdiction="jur:global"),),
        required_jurisdiction="jur:eu",
    )
    assert result.resolved_status is AuthorityStatus.ACTIVE


def test_jurisdiction_matching_is_asymmetric() -> None:
    # An eu grant does NOT cover a global demand (only authority-side global is
    # wildcard); the reverse (global grant, eu demand) does.
    not_covered = _resolve(
        candidates=(_record(jurisdiction="jur:eu"),),
        required_jurisdiction="jur:global",
    )
    assert not_covered.resolved_status is AuthorityStatus.INDETERMINATE
    covered = _resolve(
        candidates=(_record(jurisdiction="jur:global"),),
        required_jurisdiction="jur:eu",
    )
    assert covered.resolved_status is AuthorityStatus.ACTIVE


# ---------------------------------------------------------------------------
# Combined AND semantics and subject matching
# ---------------------------------------------------------------------------


def test_combined_coverage_uses_and_semantics() -> None:
    record = _record(purposes=("*",), scope=_SIGN_ANY, jurisdiction="jur:global")
    ok = _resolve(
        candidates=(record,),
        required_purpose="purpose:x",
        required_scope=_SIGN,
        required_jurisdiction="jur:eu",
    )
    assert ok.resolved_status is AuthorityStatus.ACTIVE
    # Break exactly one dimension (jurisdiction) -> whole AND fails.
    record_eu = _record(purposes=("*",), scope=_SIGN_ANY, jurisdiction="jur:us")
    fail = _resolve(
        candidates=(record_eu,),
        required_purpose="purpose:x",
        required_scope=_SIGN,
        required_jurisdiction="jur:eu",
    )
    assert fail.resolved_status is AuthorityStatus.INDETERMINATE


def test_subject_mismatch_returns_indeterminate() -> None:
    record = _record(subject="prn:subject:bob")
    result = _resolve(candidates=(record,), subject="prn:subject:alice")
    assert result.resolved_status is AuthorityStatus.INDETERMINATE
    assert result.unresolved_reasons[0].code == "no_matching_authority"


def test_no_candidate_records_returns_indeterminate_with_reason() -> None:
    result = _resolve(candidates=())
    assert result.resolved_status is AuthorityStatus.INDETERMINATE
    assert result.matched_authority_records == ()
    assert result.unresolved_reasons[0].code == "no_candidate_records"


# ---------------------------------------------------------------------------
# Status combination by RFC-0007 precedence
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
    assert result.matched_authority_records == (active, other)


def test_multiple_records_combine_by_precedence() -> None:
    records = (
        _record(authority_id="auth:a", status=AuthorityStatus.ACTIVE),
        _record(authority_id="auth:b", status=AuthorityStatus.EXPIRED),
        _record(authority_id="auth:c", status=AuthorityStatus.REVOKED),
    )
    result = _resolve(candidates=records)
    assert result.resolved_status is AuthorityStatus.REVOKED
    assert result.matched_authority_records == records


# ---------------------------------------------------------------------------
# Version policy: order, all versions, no selection/supersession
# ---------------------------------------------------------------------------


def test_resolver_preserves_matched_ordering() -> None:
    a = _record(authority_id="auth:a")
    b = _record(authority_id="auth:b")
    c = _record(authority_id="auth:c")
    result = _resolve(candidates=(c, a, b))
    assert result.matched_authority_records == (c, a, b)


def test_resolver_preserves_all_matching_versions_no_selection() -> None:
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
# Status is stored, never computed; no clock
# ---------------------------------------------------------------------------


def test_resolver_does_not_compute_expired_from_valid_until() -> None:
    record = _record(
        status=AuthorityStatus.ACTIVE,
        valid_from=_T - timedelta(days=365),
        valid_until=_T - timedelta(days=1),
    )
    result = _resolve(candidates=(record,), evaluation_time=_T)
    assert result.resolved_status is AuthorityStatus.ACTIVE


# ---------------------------------------------------------------------------
# Purity and boundary
# ---------------------------------------------------------------------------


def test_resolver_does_not_mutate_input_or_records() -> None:
    record = _record()
    resolution_input = _input(candidates=(record,))
    result = CoverageAwareAuthorityResolver().resolve(resolution_input)
    assert resolution_input.candidate_authority_records == (record,)
    assert result.matched_authority_records[0] is record
    assert record.status is AuthorityStatus.ACTIVE


def test_resolver_rejects_non_input() -> None:
    with pytest.raises(TypeError):
        CoverageAwareAuthorityResolver().resolve("res:0001")  # type: ignore[arg-type]


def test_resolver_module_reads_no_clock_and_no_registry() -> None:
    globals_ = CoverageAwareAuthorityResolver.resolve.__globals__
    assert "datetime" not in globals_
    assert "AuthorityRecordRegistry" not in globals_


def test_resolver_uses_coverage_matcher() -> None:
    # The module imports the coverage matcher (its applicability engine).
    globals_ = CoverageAwareAuthorityResolver.resolve.__globals__
    assert "AuthorityCoverageMatcher" in globals_


def test_resolver_has_no_trust_or_decision_surface() -> None:
    resolver = CoverageAwareAuthorityResolver()
    for attribute in (
        "evaluate_chain",
        "check_revocation",
        "apply_trust_policy",
        "is_trusted",
        "authorize",
        "allow",
        "deny",
        "decide",
        "enforce",
        "escalate",
        "score",
    ):
        assert not hasattr(resolver, attribute)


# ---------------------------------------------------------------------------
# Sprint 31 direct resolver semantics remain unchanged
# ---------------------------------------------------------------------------


def test_direct_resolver_still_literal_where_coverage_differs() -> None:
    # A wildcard-purpose record: the coverage-aware resolver matches it; the direct
    # (literal) resolver does NOT. This proves Sprint 31 behavior is unchanged and
    # that the two resolvers differ exactly at coverage.
    record = _record(purposes=("*",))
    resolution_input = _input(
        candidates=(record,), required_purpose="purpose:onboarding"
    )
    coverage = CoverageAwareAuthorityResolver().resolve(resolution_input)
    direct = DirectAuthorityResolver().resolve(resolution_input)
    assert coverage.resolved_status is AuthorityStatus.ACTIVE
    assert coverage.matched_authority_records == (record,)
    assert direct.resolved_status is AuthorityStatus.INDETERMINATE
    assert direct.matched_authority_records == ()


def test_direct_and_coverage_agree_on_exact_match() -> None:
    record = _record(purposes=("purpose:onboarding",))
    resolution_input = _input(
        candidates=(record,), required_purpose="purpose:onboarding"
    )
    coverage = CoverageAwareAuthorityResolver().resolve(resolution_input)
    direct = DirectAuthorityResolver().resolve(resolution_input)
    assert coverage.resolved_status is direct.resolved_status is AuthorityStatus.ACTIVE
    assert (
        coverage.matched_authority_records
        == direct.matched_authority_records
        == (record,)
    )
