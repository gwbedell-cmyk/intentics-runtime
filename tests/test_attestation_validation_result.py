"""Tests for the attestation validation result (Sprint 39).

These tests pin the *output shape* a future attestation validator returns: that a
valid ``AttestationValidationResult`` can be constructed, carries the four RFC-0009
axes **separately**, keeps reasons distinct from errors, and - crucially - computes
and decides **nothing**. Representing that a validator found something valid/trusted
is not computing it, and the four axes are never collapsed into a decision.

Consumers reach the result only through the public Runtime API; these tests import
it exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from intentics.runtime import (
    AttestationLifecycleStatus,
    AttestationStructuralStatus,
    AttestationTrustStatus,
    AttestationValidationReason,
    AttestationValidationResult,
    AuthorityStatus,
    ResultStatus,
    RuntimeErrorDetail,
    RuntimeResult,
)

_T = datetime(2026, 7, 7, tzinfo=timezone.utc)


def _result(**overrides: object) -> AttestationValidationResult:
    fields: dict[str, object] = {
        "validation_id": "val:0001",
        "trace_id": "trace:0001",
        "attestation_id": "att:0001",
        "attestation_version": "1",
        "structural_status": AttestationStructuralStatus.VALID,
        "lifecycle_status": AttestationLifecycleStatus.ACTIVE,
        "attestor_authority_status": AuthorityStatus.INDETERMINATE,
        "trust_status": AttestationTrustStatus.INDETERMINATE,
    }
    fields.update(overrides)
    return AttestationValidationResult(**fields)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Construction and round-trip
# ---------------------------------------------------------------------------


def test_valid_result_can_be_constructed() -> None:
    result = _result()
    assert result.structural_status is AttestationStructuralStatus.VALID
    assert result.lifecycle_status is AttestationLifecycleStatus.ACTIVE
    assert result.attestor_authority_status is AuthorityStatus.INDETERMINATE
    assert result.trust_status is AttestationTrustStatus.INDETERMINATE
    assert result.signature_verification_result is None
    assert result.reasons == ()
    assert result.errors == ()
    assert dict(result.metadata) == {}


def test_full_result_round_trips_to_dict() -> None:
    reason = AttestationValidationReason(code="lifecycle_active", message="live")
    error = RuntimeErrorDetail(code="malformed", message="bad attempt")
    sig = RuntimeResult(
        status=ResultStatus.SUCCESS, trace_id="trace:0001", created_at=_T
    )
    result = _result(
        structural_status=AttestationStructuralStatus.INVALID,
        lifecycle_status=AttestationLifecycleStatus.WITHDRAWN,
        attestor_authority_status=AuthorityStatus.ACTIVE,
        trust_status=AttestationTrustStatus.NOT_TRUSTED,
        signature_verification_result=sig,
        reasons=(reason,),
        errors=(error,),
        metadata={"note": "example"},
    )
    data = result.to_dict()
    assert data["structural_status"] == "invalid"
    assert data["lifecycle_status"] == "withdrawn"
    assert data["attestor_authority_status"] == "active"
    assert data["trust_status"] == "not_trusted"
    assert data["signature_verification_result"]["status"] == "success"
    assert data["reasons"] == [reason.to_dict()]
    assert data["errors"] == [error.to_dict()]
    assert data["metadata"] == {"note": "example"}


def test_result_is_immutable() -> None:
    result = _result()
    with pytest.raises((AttributeError, TypeError)):
        result.trust_status = AttestationTrustStatus.TRUSTED  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Required fields
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "field",
    ["validation_id", "trace_id", "attestation_id", "attestation_version"],
)
@pytest.mark.parametrize("bad", ["", 123, None])
def test_required_string_fields_are_required(field: str, bad: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _result(**{field: bad})


# ---------------------------------------------------------------------------
# Axis vocabularies
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", list(AttestationStructuralStatus))
def test_each_structural_status_accepted(status: AttestationStructuralStatus) -> None:
    result = _result(structural_status=status)
    assert result.structural_status is status
    assert result.to_dict()["structural_status"] == status.value


def test_unsupported_structural_status_fails() -> None:
    with pytest.raises(TypeError):
        _result(structural_status="valid")
    with pytest.raises(TypeError):
        _result(structural_status=AttestationLifecycleStatus.ACTIVE)


@pytest.mark.parametrize("status", list(AttestationLifecycleStatus))
def test_each_lifecycle_status_accepted(status: AttestationLifecycleStatus) -> None:
    result = _result(lifecycle_status=status)
    assert result.lifecycle_status is status


def test_unsupported_lifecycle_status_fails() -> None:
    with pytest.raises(TypeError):
        _result(lifecycle_status="active")


@pytest.mark.parametrize("status", list(AttestationTrustStatus))
def test_each_trust_status_accepted(status: AttestationTrustStatus) -> None:
    result = _result(trust_status=status)
    assert result.trust_status is status
    assert result.to_dict()["trust_status"] == status.value


def test_unsupported_trust_status_fails() -> None:
    with pytest.raises(TypeError):
        _result(trust_status="trusted")
    with pytest.raises(TypeError):
        _result(trust_status=AttestationStructuralStatus.VALID)


@pytest.mark.parametrize("status", list(AuthorityStatus))
def test_each_attestor_authority_status_accepted(status: AuthorityStatus) -> None:
    result = _result(attestor_authority_status=status)
    assert result.attestor_authority_status is status


def test_unsupported_attestor_authority_status_fails() -> None:
    with pytest.raises(TypeError):
        _result(attestor_authority_status="active")


# ---------------------------------------------------------------------------
# Optional signature result, reasons, errors, metadata
# ---------------------------------------------------------------------------


def test_signature_verification_result_optional_and_typed() -> None:
    assert _result().signature_verification_result is None
    sig = RuntimeResult(
        status=ResultStatus.SUCCESS, trace_id="trace:0001", created_at=_T
    )
    assert (
        _result(signature_verification_result=sig).signature_verification_result is sig
    )
    with pytest.raises(TypeError):
        _result(signature_verification_result="verified")


def test_reasons_validation() -> None:
    with pytest.raises(TypeError):
        _result(reasons=(RuntimeErrorDetail(code="x", message="y"),))
    with pytest.raises(TypeError):
        _result(reasons="reason")


def test_reason_code_and_message_required() -> None:
    with pytest.raises((TypeError, ValueError)):
        AttestationValidationReason(code="", message="m")
    with pytest.raises((TypeError, ValueError)):
        AttestationValidationReason(code="c", message="")


def test_errors_validation() -> None:
    with pytest.raises(TypeError):
        _result(errors=(AttestationValidationReason(code="c", message="m"),))
    with pytest.raises(TypeError):
        _result(errors="error")


def test_metadata_validation() -> None:
    with pytest.raises(TypeError):
        _result(metadata={"k": 5})


# ---------------------------------------------------------------------------
# Four axes stay separate; reasons vs errors stay separate; no decision
# ---------------------------------------------------------------------------


def test_four_axes_are_independent() -> None:
    # A structurally valid, active, authoritative attestation can still be
    # not_trusted - the axes do not imply one another.
    result = _result(
        structural_status=AttestationStructuralStatus.VALID,
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
        attestor_authority_status=AuthorityStatus.ACTIVE,
        trust_status=AttestationTrustStatus.NOT_TRUSTED,
    )
    assert result.structural_status is AttestationStructuralStatus.VALID
    assert result.lifecycle_status is AttestationLifecycleStatus.ACTIVE
    assert result.attestor_authority_status is AuthorityStatus.ACTIVE
    assert result.trust_status is AttestationTrustStatus.NOT_TRUSTED


def test_reasons_and_errors_remain_separate() -> None:
    reason = AttestationValidationReason(code="honest", message="indeterminate axis")
    error = RuntimeErrorDetail(code="process", message="evaluation failed")
    result = _result(reasons=(reason,), errors=(error,))
    assert result.reasons == (reason,)
    assert result.errors == (error,)
    # The two are carried in distinct, differently-typed fields (reasons hold
    # AttestationValidationReason; errors hold RuntimeErrorDetail).
    assert type(result.reasons[0]) is AttestationValidationReason
    assert type(result.errors[0]) is RuntimeErrorDetail


def test_no_aggregate_decision_surface() -> None:
    result = _result(
        structural_status=AttestationStructuralStatus.VALID,
        trust_status=AttestationTrustStatus.TRUSTED,
    )
    data = result.to_dict()
    for forbidden in (
        "valid_attestation",
        "allow",
        "deny",
        "authorized",
        "decision",
        "verdict",
    ):
        assert forbidden not in data
    for attribute in (
        "is_valid",
        "is_trusted",
        "is_authorized",
        "authorize",
        "allow",
        "deny",
        "decide",
        "validate",
        "verify_signature",
        "resolve_authority",
    ):
        assert not hasattr(result, attribute)


def test_trusted_is_not_authorization_and_valid_is_not_trust() -> None:
    # trust_status trusted carries no authorization; structural valid carries no
    # trust - each is only its own axis value.
    trusted = _result(trust_status=AttestationTrustStatus.TRUSTED)
    assert trusted.trust_status is AttestationTrustStatus.TRUSTED
    assert "authorized" not in trusted.to_dict()

    structurally_valid = _result(structural_status=AttestationStructuralStatus.VALID)
    assert structurally_valid.trust_status is AttestationTrustStatus.INDETERMINATE


def test_signature_result_is_not_trust_or_authorization() -> None:
    sig = RuntimeResult(
        status=ResultStatus.SUCCESS, trace_id="trace:0001", created_at=_T
    )
    result = _result(signature_verification_result=sig)
    # A present, successful signature result does not move the trust axis.
    assert result.trust_status is AttestationTrustStatus.INDETERMINATE
    assert "authorized" not in result.to_dict()
