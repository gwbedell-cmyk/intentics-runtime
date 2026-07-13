"""Tests for the authority resolution result (Sprint 30).

These tests pin the *output shape only*: that a valid ``AuthorityResolutionResult``
can be constructed and structurally validated, that it preserves matched records
without mutation, that its per-status matched-record policy holds, and — crucially
— that it computes and decides **nothing**. Shaping the answer is not resolving it;
a matched ``active`` record is neither trusted nor authorized.

Consumers reach the result only through the public Runtime API; these tests import
it exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from intentics.runtime import (
    AuthorityPrincipalReference,
    AuthorityRecord,
    AuthorityResolutionReason,
    AuthorityResolutionResult,
    AuthorityScope,
    AuthorityStatus,
    RuntimeErrorDetail,
)

_T = datetime(2026, 7, 7, tzinfo=timezone.utc)
_SIGN = AuthorityScope(domain="manifest", operations=["sign"], resources=["*"])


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
        scopes=(_SIGN,),
        purposes=("purpose:onboarding",),
    )


def _result(**overrides: object) -> AuthorityResolutionResult:
    fields: dict[str, object] = {
        "resolution_id": "res:0001",
        "trace_id": "trace:0001",
        "subject_principal_id": "prn:subject:alice",
        "required_purpose": "purpose:onboarding",
        "resolved_status": AuthorityStatus.ACTIVE,
        "matched_authority_records": (_record(),),
    }
    fields.update(overrides)
    return AuthorityResolutionResult(**fields)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Construction and structural validity
# ---------------------------------------------------------------------------


def test_valid_resolution_result_can_be_constructed() -> None:
    record = _record()
    result = _result(matched_authority_records=(record,))
    assert result.resolution_id == "res:0001"
    assert result.trace_id == "trace:0001"
    assert result.subject_principal_id == "prn:subject:alice"
    assert result.required_purpose == "purpose:onboarding"
    assert result.resolved_status is AuthorityStatus.ACTIVE
    assert result.matched_authority_records == (record,)
    assert result.unresolved_reasons == ()
    assert result.error is None
    assert dict(result.metadata) == {}


def test_full_resolution_result_round_trips_to_dict() -> None:
    reason = AuthorityResolutionReason(
        code="no_covering_grant", message="no grant covers the demand"
    )
    result = AuthorityResolutionResult(
        resolution_id="res:0001",
        trace_id="trace:0001",
        subject_principal_id="prn:subject:alice",
        required_purpose="purpose:onboarding",
        resolved_status=AuthorityStatus.INDETERMINATE,
        required_scope=_SIGN,
        required_jurisdiction="jur:eu",
        matched_authority_records=(),
        unresolved_reasons=(reason,),
        error=RuntimeErrorDetail(code="malformed", message="bad attempt"),
        metadata={"note": "example"},
    )
    data = result.to_dict()
    assert data["resolved_status"] == "indeterminate"
    assert data["required_scope"] == _SIGN.to_dict()
    assert data["required_jurisdiction"] == "jur:eu"
    assert data["matched_authority_records"] == []
    assert data["unresolved_reasons"] == [reason.to_dict()]
    assert data["error"] == {
        "code": "malformed",
        "message": "bad attempt",
        "details": {},
    }
    assert data["metadata"] == {"note": "example"}


def test_resolution_result_is_immutable() -> None:
    result = _result()
    with pytest.raises((AttributeError, TypeError)):
        result.resolved_status = AuthorityStatus.REVOKED  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Required-field validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "field", ["resolution_id", "trace_id", "subject_principal_id", "required_purpose"]
)
@pytest.mark.parametrize("bad", ["", 123, None])
def test_required_string_fields_are_required(field: str, bad: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _result(**{field: bad})


def test_resolved_status_is_required() -> None:
    with pytest.raises(TypeError):
        AuthorityResolutionResult(
            resolution_id="res:0001",
            trace_id="trace:0001",
            subject_principal_id="prn:subject:alice",
            required_purpose="purpose:onboarding",
        )  # type: ignore[call-arg]


# ---------------------------------------------------------------------------
# resolved_status: each RFC-0007 state accepted; invalid fails clearly
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", list(AuthorityStatus))
def test_each_rfc_0007_resolved_status_is_accepted(status: AuthorityStatus) -> None:
    # Determinate statuses must cite a matched record; indeterminate need not.
    matched = () if status is AuthorityStatus.INDETERMINATE else (_record(),)
    result = _result(resolved_status=status, matched_authority_records=matched)
    assert result.resolved_status is status
    assert result.to_dict()["resolved_status"] == status.value


def test_invalid_resolved_status_fails_clearly() -> None:
    with pytest.raises(TypeError):
        _result(resolved_status="active")
    with pytest.raises(TypeError):
        _result(resolved_status="bogus")


# ---------------------------------------------------------------------------
# Matched-record policy (per status) and validation
# ---------------------------------------------------------------------------


def test_empty_matched_records_allowed_for_indeterminate() -> None:
    result = _result(
        resolved_status=AuthorityStatus.INDETERMINATE, matched_authority_records=()
    )
    assert result.matched_authority_records == ()


@pytest.mark.parametrize(
    "status",
    [
        AuthorityStatus.ACTIVE,
        AuthorityStatus.EXPIRED,
        AuthorityStatus.REVOKED,
        AuthorityStatus.SUSPENDED,
    ],
)
def test_determinate_status_requires_at_least_one_matched_record(
    status: AuthorityStatus,
) -> None:
    with pytest.raises(ValueError):
        _result(resolved_status=status, matched_authority_records=())


def test_matched_authority_records_validation() -> None:
    with pytest.raises(TypeError):
        _result(matched_authority_records=(_record(), "not-a-record"))
    with pytest.raises(TypeError):
        _result(matched_authority_records="auth:root:0001")


def test_matched_records_preserve_order_and_versions() -> None:
    v1 = _record(authority_id="auth:x", authority_version="1")
    v2 = _record(authority_id="auth:x", authority_version="2")
    result = _result(matched_authority_records=(v2, v1))  # deliberately unsorted
    # Order preserved; both versions kept, none selected or collapsed.
    assert result.matched_authority_records == (v2, v1)


# ---------------------------------------------------------------------------
# Unresolved reasons
# ---------------------------------------------------------------------------


def test_unresolved_reasons_validation() -> None:
    reason = AuthorityResolutionReason(code="broken_chain", message="parent missing")
    result = _result(
        resolved_status=AuthorityStatus.INDETERMINATE,
        matched_authority_records=(),
        unresolved_reasons=(reason,),
    )
    assert result.unresolved_reasons == (reason,)
    with pytest.raises(TypeError):
        _result(unresolved_reasons=("no_covering_grant",))


def test_resolution_reason_requires_code_and_message() -> None:
    assert AuthorityResolutionReason(code="c", message="m").code == "c"
    with pytest.raises((TypeError, ValueError)):
        AuthorityResolutionReason(code="", message="m")
    with pytest.raises((TypeError, ValueError)):
        AuthorityResolutionReason(code="c", message="")


def test_reason_details_validation() -> None:
    reason = AuthorityResolutionReason(
        code="c", message="m", details={"authority_id": "auth:x"}
    )
    assert dict(reason.details) == {"authority_id": "auth:x"}
    with pytest.raises(TypeError):
        AuthorityResolutionReason(code="c", message="m", details={"n": 1})  # type: ignore[dict-item]


# ---------------------------------------------------------------------------
# Error detail and metadata
# ---------------------------------------------------------------------------


def test_error_detail_is_optional_and_typed() -> None:
    assert _result().error is None
    err = RuntimeErrorDetail(code="malformed_input", message="bad")
    assert _result(error=err).error is err
    with pytest.raises(TypeError):
        _result(error="malformed")


def test_metadata_validation() -> None:
    assert dict(_result(metadata={"a": "b"}).metadata) == {"a": "b"}
    with pytest.raises(TypeError):
        _result(metadata={"count": 3})
    with pytest.raises(TypeError):
        _result().metadata["a"] = "c"  # type: ignore[index]


# ---------------------------------------------------------------------------
# Shape only: no computation, no resolution, no trust/decision surface
# ---------------------------------------------------------------------------


def test_result_does_not_mutate_matched_records() -> None:
    a = _record(authority_id="auth:a")
    b = _record(authority_id="auth:b")
    source = [a, b]
    result = _result(matched_authority_records=source)
    assert source == [a, b]
    assert result.matched_authority_records[0] is a
    assert result.matched_authority_records[1] is b


def test_result_stores_status_without_recomputing() -> None:
    # A matched record with a past window but stored status ACTIVE keeps its status;
    # the result computes nothing and never contradicts the supplied resolved_status.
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
        valid_from=_T - timedelta(days=365),
        valid_until=_T - timedelta(days=1),
    )
    # Caller may even label the resolution ACTIVE despite the past window — the
    # result does not second-guess or recompute it.
    result = _result(
        resolved_status=AuthorityStatus.ACTIVE, matched_authority_records=(past,)
    )
    assert result.resolved_status is AuthorityStatus.ACTIVE
    assert result.matched_authority_records[0].status is AuthorityStatus.ACTIVE


def test_result_exposes_no_trust_decision_or_resolution_surface() -> None:
    result = _result()
    for attribute in (
        # resolution behavior
        "resolve",
        "resolve_authority",
        "select",
        "select_latest",
        "supersede",
        "evaluate_chain",
        "check_revocation",
        "combine_status",
        "apply_precedence",
        # trust / attestation / decision
        "trust_status",
        "is_trusted",
        "apply_trust_policy",
        "attestation_status",
        "decision",
        "allow",
        "deny",
        "authorize",
        "is_authorized",
        "enforce",
        "escalate",
        "score",
        "legitimacy",
    ):
        assert not hasattr(result, attribute)


def test_result_to_dict_has_no_forbidden_fields() -> None:
    keys = set(_result().to_dict())
    for forbidden in (
        "trust_status",
        "attestation_status",
        "decision",
        "allow",
        "deny",
        "authorize",
        "enforce",
        "escalate",
        "score",
        "legitimacy",
    ):
        assert forbidden not in keys
