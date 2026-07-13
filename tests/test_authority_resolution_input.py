"""Tests for the authority resolution input (Sprint 29).

These tests pin the *closed resolver input only*: that a valid
``AuthorityResolutionInput`` can be constructed and structurally validated, that it
preserves candidate records verbatim without selecting/collapsing/mutating them,
and — crucially — that it answers **nothing**. Defining the resolution question is
not resolving it; a candidate ``active`` record is neither trusted nor authorized.

Consumers reach the input only through the public Runtime API; these tests import
it exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from intentics.runtime import (
    AuthorityPrincipalReference,
    AuthorityRecord,
    AuthorityRecordRegistry,
    AuthorityResolutionInput,
    AuthorityScope,
    AuthorityStatus,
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


def _input(**overrides: object) -> AuthorityResolutionInput:
    fields: dict[str, object] = {
        "resolution_id": "res:0001",
        "trace_id": "trace:0001",
        "subject_principal_id": "prn:subject:alice",
        "required_purpose": "purpose:onboarding",
        "candidate_authority_records": (_record(),),
    }
    fields.update(overrides)
    return AuthorityResolutionInput(**fields)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Construction and structural validity
# ---------------------------------------------------------------------------


def test_valid_resolution_input_can_be_constructed() -> None:
    record = _record()
    inp = _input(candidate_authority_records=(record,))
    assert inp.resolution_id == "res:0001"
    assert inp.trace_id == "trace:0001"
    assert inp.subject_principal_id == "prn:subject:alice"
    assert inp.required_purpose == "purpose:onboarding"
    assert inp.candidate_authority_records == (record,)
    assert inp.required_scope is None
    assert inp.required_jurisdiction is None
    assert inp.evaluation_time is None
    assert dict(inp.metadata) == {}


def test_full_resolution_input_round_trips_to_dict() -> None:
    record = _record()
    inp = _input(
        candidate_authority_records=(record,),
        required_scope=_SIGN,
        required_jurisdiction="jur:eu",
        evaluation_time=_T,
        metadata={"note": "example"},
    )
    data = inp.to_dict()
    assert data["resolution_id"] == "res:0001"
    assert data["subject_principal_id"] == "prn:subject:alice"
    assert data["required_purpose"] == "purpose:onboarding"
    assert data["candidate_authority_records"] == [record.to_dict()]
    assert data["required_scope"] == _SIGN.to_dict()
    assert data["required_jurisdiction"] == "jur:eu"
    assert data["evaluation_time"] == _T.isoformat()
    assert data["metadata"] == {"note": "example"}


def test_resolution_input_is_immutable() -> None:
    inp = _input()
    with pytest.raises((AttributeError, TypeError)):
        inp.resolution_id = "changed"  # type: ignore[misc]


def test_empty_candidate_records_are_permitted() -> None:
    # A resolution with no admitted candidates is a valid closed input.
    inp = _input(candidate_authority_records=())
    assert inp.candidate_authority_records == ()


# ---------------------------------------------------------------------------
# Required-field validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad", ["", 123, None])
def test_resolution_id_is_required(bad: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _input(resolution_id=bad)


@pytest.mark.parametrize("bad", ["", 123, None])
def test_trace_id_is_required(bad: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _input(trace_id=bad)


@pytest.mark.parametrize("bad", ["", 123, None])
def test_subject_principal_id_is_required(bad: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _input(subject_principal_id=bad)


@pytest.mark.parametrize("bad", ["", 123, None])
def test_required_purpose_is_required(bad: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _input(required_purpose=bad)


def test_candidate_records_field_is_required() -> None:
    with pytest.raises(TypeError):
        AuthorityResolutionInput(
            resolution_id="res:0001",
            trace_id="trace:0001",
            subject_principal_id="prn:subject:alice",
            required_purpose="purpose:onboarding",
        )  # type: ignore[call-arg]


def test_invalid_candidate_records_fail_clearly() -> None:
    with pytest.raises(TypeError):
        _input(candidate_authority_records=(_record(), "not-a-record"))
    with pytest.raises(TypeError):
        _input(candidate_authority_records="auth:root:0001")
    with pytest.raises(TypeError):
        _input(candidate_authority_records=42)


# ---------------------------------------------------------------------------
# Optional-field validation
# ---------------------------------------------------------------------------


def test_required_scope_validation_when_present() -> None:
    assert _input(required_scope=_SIGN).required_scope is _SIGN
    with pytest.raises(TypeError):
        _input(required_scope="manifest")


def test_required_jurisdiction_validation_when_present() -> None:
    assert _input(required_jurisdiction="jur:eu").required_jurisdiction == "jur:eu"
    with pytest.raises((TypeError, ValueError)):
        _input(required_jurisdiction="")
    with pytest.raises((TypeError, ValueError)):
        _input(required_jurisdiction=123)


def test_evaluation_time_validation_when_present() -> None:
    assert _input(evaluation_time=_T).evaluation_time == _T
    # Naive datetimes are rejected; timezone-aware required.
    with pytest.raises(ValueError):
        _input(evaluation_time=datetime(2026, 7, 7))  # no tzinfo
    with pytest.raises(TypeError):
        _input(evaluation_time="2026-07-07")


def test_metadata_validation() -> None:
    assert dict(_input(metadata={"a": "b"}).metadata) == {"a": "b"}
    with pytest.raises(TypeError):
        _input(metadata={"count": 3})
    with pytest.raises(TypeError):
        _input().metadata["a"] = "c"  # type: ignore[index]


# ---------------------------------------------------------------------------
# Candidate policy: preserve order, versions, and duplicates; no selection
# ---------------------------------------------------------------------------


def test_candidate_record_ordering_is_preserved() -> None:
    a = _record(authority_id="auth:a")
    b = _record(authority_id="auth:b")
    c = _record(authority_id="auth:c")
    inp = _input(candidate_authority_records=(c, a, b))  # deliberately unsorted
    assert inp.candidate_authority_records == (c, a, b)


def test_candidate_versions_are_preserved() -> None:
    v1 = _record(authority_id="auth:x", authority_version="1")
    v2 = _record(authority_id="auth:x", authority_version="2")
    inp = _input(candidate_authority_records=(v1, v2))
    # Both versions kept; none selected as latest and none collapsed.
    assert inp.candidate_authority_records == (v1, v2)


def test_duplicate_candidates_are_preserved() -> None:
    # Documented policy: duplicates are preserved verbatim (the input records what
    # was admitted; deduplication/selection is a resolver concern).
    record = _record()
    inp = _input(candidate_authority_records=(record, record))
    assert inp.candidate_authority_records == (record, record)
    assert len(inp.candidate_authority_records) == 2


def test_input_accepts_records_from_a_list() -> None:
    a = _record(authority_id="auth:a")
    b = _record(authority_id="auth:b")
    inp = _input(candidate_authority_records=[a, b])
    # Normalized to an immutable tuple, order preserved.
    assert inp.candidate_authority_records == (a, b)


def test_input_does_not_mutate_candidate_records() -> None:
    a = _record(authority_id="auth:a")
    b = _record(authority_id="auth:b")
    source = [a, b]
    inp = _input(candidate_authority_records=source)
    assert source == [a, b]
    # The stored records are the very same objects, unmodified.
    assert inp.candidate_authority_records[0] is a
    assert inp.candidate_authority_records[1] is b


# ---------------------------------------------------------------------------
# Closedness: no clock, no registry, no inference, no resolution
# ---------------------------------------------------------------------------


def test_input_does_not_access_clock() -> None:
    # Omitting evaluation_time leaves it None — nothing auto-fills it from a clock.
    assert _input().evaluation_time is None


def test_input_does_not_infer_missing_fields() -> None:
    inp = _input()
    # Absent optionals stay absent; nothing is guessed.
    assert inp.required_scope is None
    assert inp.required_jurisdiction is None
    assert inp.evaluation_time is None
    assert dict(inp.metadata) == {}


def test_input_stores_status_without_recomputing() -> None:
    # A candidate with a past window but stored status ACTIVE keeps that status;
    # the input computes no status from time or any other signal.
    record = AuthorityRecord(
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
    inp = _input(candidate_authority_records=(record,), evaluation_time=_T)
    assert inp.candidate_authority_records[0].status is AuthorityStatus.ACTIVE


def test_input_has_no_resolution_or_decision_surface() -> None:
    inp = _input()
    for attribute in (
        "resolve",
        "resolve_authority",
        "select",
        "select_latest",
        "latest",
        "supersede",
        "evaluate_chain",
        "check_revocation",
        "apply_trust_policy",
        "combine_status",
        "authorize",
        "allow",
        "deny",
        "decide",
        "is_trusted",
        "is_authorized",
    ):
        assert not hasattr(inp, attribute)


def test_input_can_be_built_from_registry_records_via_public_api() -> None:
    # A caller may draw candidates from a registry (Sprint 26) and hand them to the
    # input — but the input never accesses the registry itself.
    a = _record(authority_id="auth:a")
    b = _record(authority_id="auth:b")
    registry = AuthorityRecordRegistry([a, b])
    inp = _input(candidate_authority_records=registry.records())
    assert inp.candidate_authority_records == (a, b)
