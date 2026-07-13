"""Tests for the authority coverage matcher (Sprint 32).

These tests pin RFC-0007 coverage semantics — wildcard purpose, wildcard scope
operations/resources, global jurisdiction — as a *pure* helper, and the boundary
around it: it matches declared coverage only. It resolves nothing, never inspects
or combines ``AuthorityStatus``, and coverage is neither trust nor authorization.

Consumers reach the matcher only through the public Runtime API; these tests import
it exactly as an application would.
"""

from __future__ import annotations

import pytest

from intentics.runtime import (
    AuthorityCoverageError,
    AuthorityCoverageMatcher,
    AuthorityPrincipalReference,
    AuthorityRecord,
    AuthorityScope,
    AuthorityStatus,
)

_SIGN = AuthorityScope(domain="manifest", operations=["sign"], resources=["report"])
_SIGN_ANY_OP = AuthorityScope(domain="manifest", operations=["*"], resources=["report"])
_SIGN_ANY_RES = AuthorityScope(domain="manifest", operations=["sign"], resources=["*"])
_SIGN_ANY = AuthorityScope(domain="manifest", operations=["*"], resources=["*"])
_LEDGER = AuthorityScope(domain="ledger", operations=["sign"], resources=["report"])


def _matcher() -> AuthorityCoverageMatcher:
    return AuthorityCoverageMatcher()


def _record(
    status: AuthorityStatus = AuthorityStatus.ACTIVE,
    purposes: tuple[str, ...] = ("purpose:onboarding",),
    scope: AuthorityScope = _SIGN,
    jurisdiction: str | None = None,
) -> AuthorityRecord:
    return AuthorityRecord(
        authority_id="auth:root:0001",
        authority_version="1",
        issuer_reference=AuthorityPrincipalReference(
            principal_id="prn:issuer:root", principal_kind="issuer"
        ),
        subject_reference=AuthorityPrincipalReference(
            principal_id="prn:subject:alice", principal_kind="subject"
        ),
        status=status,
        scopes=(scope,),
        purposes=purposes,
        jurisdiction=jurisdiction,
    )


# ---------------------------------------------------------------------------
# Purpose coverage (RFC-0007 §13)
# ---------------------------------------------------------------------------


def test_exact_purpose_covers() -> None:
    assert _matcher().covers_purpose(("purpose:onboarding",), "purpose:onboarding")


def test_purpose_wildcard_covers_any_purpose() -> None:
    assert _matcher().covers_purpose(("*",), "purpose:onboarding")
    assert _matcher().covers_purpose(("purpose:x", "*"), "purpose:anything")


def test_nonmatching_purpose_does_not_cover() -> None:
    assert not _matcher().covers_purpose(("purpose:reporting",), "purpose:onboarding")


def test_empty_authority_purposes_do_not_cover() -> None:
    assert not _matcher().covers_purpose((), "purpose:onboarding")


def test_malformed_required_purpose_fails_clearly() -> None:
    with pytest.raises(AuthorityCoverageError) as exc:
        _matcher().covers_purpose(("purpose:onboarding",), "")
    assert exc.value.code == "malformed_required_purpose"
    with pytest.raises(AuthorityCoverageError):
        _matcher().covers_purpose(("purpose:onboarding",), 123)


def test_malformed_authority_purposes_fail_clearly() -> None:
    with pytest.raises(AuthorityCoverageError) as exc:
        _matcher().covers_purpose("purpose:onboarding", "purpose:onboarding")
    assert exc.value.code == "malformed_authority_purposes"
    with pytest.raises(AuthorityCoverageError):
        _matcher().covers_purpose(("purpose:onboarding", 5), "purpose:onboarding")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Scope coverage (RFC-0007 §12)
# ---------------------------------------------------------------------------


def test_exact_scope_covers() -> None:
    assert _matcher().covers_scope((_SIGN,), _SIGN)


def test_scope_wildcard_operation_covers_required_operation() -> None:
    required = AuthorityScope(
        domain="manifest", operations=["sign"], resources=["report"]
    )
    assert _matcher().covers_scope((_SIGN_ANY_OP,), required)


def test_scope_wildcard_resource_covers_required_resource() -> None:
    required = AuthorityScope(
        domain="manifest", operations=["sign"], resources=["report"]
    )
    assert _matcher().covers_scope((_SIGN_ANY_RES,), required)


def test_full_wildcard_scope_covers_required_scope() -> None:
    required = AuthorityScope(
        domain="manifest", operations=["publish"], resources=["ledger"]
    )
    assert _matcher().covers_scope((_SIGN_ANY,), required)


def test_nonmatching_scope_operation_does_not_cover() -> None:
    required = AuthorityScope(
        domain="manifest", operations=["publish"], resources=["report"]
    )
    assert not _matcher().covers_scope((_SIGN,), required)


def test_nonmatching_scope_domain_does_not_cover() -> None:
    # No domain wildcard in RFC-0007: a different domain never covers.
    assert not _matcher().covers_scope((_LEDGER,), _SIGN)


def test_wildcard_operation_demand_needs_wildcard_authority() -> None:
    # A demand for *all* operations is covered only by an all-operations grant.
    demand_all = AuthorityScope(
        domain="manifest", operations=["*"], resources=["report"]
    )
    assert not _matcher().covers_scope((_SIGN,), demand_all)
    assert _matcher().covers_scope((_SIGN_ANY_OP,), demand_all)


def test_any_member_scope_covers() -> None:
    assert _matcher().covers_scope((_LEDGER, _SIGN), _SIGN)


def test_missing_authority_scope_does_not_cover_required_scope() -> None:
    assert not _matcher().covers_scope((), _SIGN)


def test_missing_required_scope_is_vacuously_covered() -> None:
    # Documented policy: no scope demand => nothing to cover => covered.
    assert _matcher().covers_scope((), None)
    assert _matcher().covers_scope((_SIGN,), None)


def test_malformed_required_scope_fails_clearly() -> None:
    with pytest.raises(AuthorityCoverageError) as exc:
        _matcher().covers_scope((_SIGN,), "manifest")
    assert exc.value.code == "malformed_required_scope"


def test_malformed_authority_scopes_fail_clearly() -> None:
    with pytest.raises(AuthorityCoverageError) as exc:
        _matcher().covers_scope([_SIGN, "not-a-scope"], _SIGN)  # type: ignore[list-item]
    assert exc.value.code == "malformed_authority_scopes"
    with pytest.raises(AuthorityCoverageError):
        _matcher().covers_scope(_SIGN, _SIGN)  # type: ignore[arg-type]  # a bare scope, not a sequence


# ---------------------------------------------------------------------------
# Jurisdiction coverage (RFC-0007 §15)
# ---------------------------------------------------------------------------


def test_exact_jurisdiction_covers() -> None:
    assert _matcher().covers_jurisdiction("jur:eu", "jur:eu")


def test_global_jurisdiction_covers_any() -> None:
    assert _matcher().covers_jurisdiction("jur:global", "jur:eu")
    assert _matcher().covers_jurisdiction("jur:global", "jur:us")


def test_nonmatching_jurisdiction_does_not_cover() -> None:
    assert not _matcher().covers_jurisdiction("jur:us", "jur:eu")


def test_missing_authority_jurisdiction_does_not_cover() -> None:
    # Documented policy: absence on the authority side is never read as coverage.
    assert not _matcher().covers_jurisdiction(None, "jur:eu")


def test_missing_required_jurisdiction_is_vacuously_covered() -> None:
    # Documented policy: no jurisdiction demand => covered, regardless of authority.
    assert _matcher().covers_jurisdiction(None, None)
    assert _matcher().covers_jurisdiction("jur:eu", None)


def test_malformed_jurisdiction_fails_clearly() -> None:
    with pytest.raises(AuthorityCoverageError) as exc:
        _matcher().covers_jurisdiction("jur:eu", "")
    assert exc.value.code == "malformed_required_jurisdiction"
    with pytest.raises(AuthorityCoverageError) as exc2:
        _matcher().covers_jurisdiction(5, "jur:eu")
    assert exc2.value.code == "malformed_authority_jurisdiction"


# ---------------------------------------------------------------------------
# Combined coverage (AND semantics)
# ---------------------------------------------------------------------------


def test_combined_coverage_uses_and_semantics() -> None:
    record = _record(
        purposes=("purpose:onboarding",), scope=_SIGN, jurisdiction="jur:eu"
    )
    matcher = _matcher()
    assert matcher.covers(
        record,
        "purpose:onboarding",
        required_scope=_SIGN,
        required_jurisdiction="jur:eu",
    )
    # Any single failing dimension fails the whole AND.
    assert not matcher.covers(record, "purpose:other", required_scope=_SIGN)
    assert not matcher.covers(record, "purpose:onboarding", required_scope=_LEDGER)
    assert not matcher.covers(
        record, "purpose:onboarding", required_jurisdiction="jur:us"
    )


def test_combined_coverage_with_only_required_purpose() -> None:
    record = _record(purposes=("purpose:onboarding",))
    # No scope/jurisdiction demand: purpose alone decides.
    assert _matcher().covers(record, "purpose:onboarding")


def test_combined_malformed_record_fails_clearly() -> None:
    with pytest.raises(AuthorityCoverageError) as exc:
        _matcher().covers("not-a-record", "purpose:onboarding")
    assert exc.value.code == "malformed_authority_record"


# ---------------------------------------------------------------------------
# Coverage is not status, resolution, trust, or authorization
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", list(AuthorityStatus))
def test_coverage_ignores_authority_status(status: AuthorityStatus) -> None:
    # A revoked/suspended/expired/indeterminate record covers exactly as an active
    # one does: coverage reads declared purpose/scope/jurisdiction, never status.
    record = _record(status=status)
    assert _matcher().covers(record, "purpose:onboarding")


def test_matcher_module_does_not_import_status_clock_or_registry() -> None:
    globals_ = AuthorityCoverageMatcher.covers.__globals__
    assert "AuthorityStatus" not in globals_
    assert "datetime" not in globals_
    assert "AuthorityRecordRegistry" not in globals_


def test_matcher_has_no_resolution_or_decision_surface() -> None:
    matcher = _matcher()
    for attribute in (
        "resolve",
        "combine_status",
        "select_latest",
        "supersede",
        "evaluate_chain",
        "check_revocation",
        "compute_expiry",
        "apply_trust_policy",
        "is_trusted",
        "authorize",
        "allow",
        "deny",
        "decide",
    ):
        assert not hasattr(matcher, attribute)


def test_matcher_does_not_mutate_inputs() -> None:
    purposes = ("purpose:onboarding",)
    scopes = (_SIGN,)
    record = _record()
    matcher = _matcher()
    matcher.covers_purpose(purposes, "purpose:onboarding")
    matcher.covers_scope(scopes, _SIGN)
    matcher.covers(record, "purpose:onboarding", required_scope=_SIGN)
    assert purposes == ("purpose:onboarding",)
    assert scopes == (_SIGN,)
    assert record.purposes == ("purpose:onboarding",)
    assert record.scopes == (_SIGN,)
    assert record.status is AuthorityStatus.ACTIVE
