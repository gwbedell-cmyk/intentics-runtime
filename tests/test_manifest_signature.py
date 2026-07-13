"""Tests for the evaluation-manifest signature object (Sprint 22).

Everything here consumes the signature object through the **public** Runtime API
(``intentics.runtime``). The tests prove the Sprint 22 doctrine: the object is a
typed container for signature material — structurally validated, carrying an
operational timestamp and only *references* to signer/public key (never key
material), performing no cryptography, and exposing no verification / attestation /
decision surface.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest

from intentics.runtime import EvaluationManifestSignature

_NOW = datetime(2026, 7, 6, 12, 0, 0, tzinfo=timezone.utc)


def _signature(**overrides: Any) -> EvaluationManifestSignature:
    kwargs: dict[str, Any] = {
        "signature_id": "sig-1",
        "manifest_id": "man-1",
        "record_id": "rec-1",
        "trace_id": "req-1",
        "canonicalization": "intentics-canonical-json/1",
        "algorithm": "ed25519",
        "value": "c2lnbmF0dXJlLXZhbHVlLWJhc2U2NA==",
        "created_at": _NOW,
    }
    kwargs.update(overrides)
    return EvaluationManifestSignature(**kwargs)


# ---------------------------------------------------------------------------
# Construction and required fields
# ---------------------------------------------------------------------------


def test_valid_signature_constructs() -> None:
    sig = _signature()
    assert sig.signature_id == "sig-1"
    assert sig.manifest_id == "man-1"
    assert sig.record_id == "rec-1"
    assert sig.trace_id == "req-1"
    assert sig.canonicalization == "intentics-canonical-json/1"
    assert sig.algorithm == "ed25519"
    assert sig.value == "c2lnbmF0dXJlLXZhbHVlLWJhc2U2NA=="
    assert sig.created_at == _NOW
    assert sig.signer is None
    assert sig.public_key_reference is None
    assert dict(sig.metadata) == {}


@pytest.mark.parametrize(
    "field",
    [
        "signature_id",
        "manifest_id",
        "record_id",
        "trace_id",
        "canonicalization",
        "algorithm",
        "value",
    ],
)
def test_required_fields_reject_empty(field: str) -> None:
    with pytest.raises(ValueError):
        _signature(**{field: ""})


@pytest.mark.parametrize(
    "field",
    [
        "signature_id",
        "manifest_id",
        "record_id",
        "trace_id",
        "canonicalization",
        "algorithm",
        "value",
    ],
)
def test_required_fields_reject_non_str(field: str) -> None:
    with pytest.raises((TypeError, ValueError)):
        _signature(**{field: 123})


def test_metadata_rejects_non_string_values() -> None:
    with pytest.raises((TypeError, ValueError)):
        _signature(metadata={"count": 3})


# ---------------------------------------------------------------------------
# Timestamp behaviour
# ---------------------------------------------------------------------------


def test_carries_aware_timestamp() -> None:
    assert _signature(created_at=_NOW).created_at.tzinfo is not None


def test_naive_timestamp_is_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _signature(created_at=datetime(2026, 7, 6, 12, 0, 0))


# ---------------------------------------------------------------------------
# Signer / public-key reference (optional; references only)
# ---------------------------------------------------------------------------


def test_optional_signer_and_public_key_reference() -> None:
    sig = _signature(signer="did:example:issuer", public_key_reference="key-2026-01")
    assert sig.signer == "did:example:issuer"
    assert sig.public_key_reference == "key-2026-01"


def test_signer_when_present_must_be_non_empty() -> None:
    with pytest.raises(ValueError):
        _signature(signer="")


def test_public_key_reference_when_present_must_be_non_empty() -> None:
    with pytest.raises(ValueError):
        _signature(public_key_reference="")


# ---------------------------------------------------------------------------
# No cryptography, no secrets, no payload inspection
# ---------------------------------------------------------------------------


def test_does_not_validate_cryptographic_correctness() -> None:
    # Any non-empty value is accepted; correctness is not this object's concern.
    sig = _signature(value="not-a-real-signature")
    assert sig.value == "not-a-real-signature"


def test_no_private_key_or_secret_fields_accepted() -> None:
    for forbidden in ("private_key", "secret", "secret_key", "seed", "passphrase"):
        with pytest.raises(TypeError):
            _signature(**{forbidden: "sensitive"})


def test_no_key_material_or_operation_surface() -> None:
    sig = _signature()
    for forbidden in (
        "private_key",
        "secret",
        "secret_key",
        "seed",
        "sign",
        "verify",
        "generate_key",
        "keygen",
        "attest",
        "canonicalize",
    ):
        assert not hasattr(sig, forbidden)


def test_does_not_hold_or_inspect_canonical_bytes() -> None:
    sig = _signature()
    for forbidden in ("payload", "canonical_bytes", "manifest_bytes", "bytes"):
        assert not hasattr(sig, forbidden)


# ---------------------------------------------------------------------------
# No verification / attestation / decision surface
# ---------------------------------------------------------------------------


def test_no_verification_or_attestation_result_fields() -> None:
    sig = _signature()
    for forbidden in (
        "verified",
        "verification",
        "verifier",
        "attestation",
        "attested",
        "valid",
        "is_valid",
    ):
        assert not hasattr(sig, forbidden)


def test_no_decision_or_aggregate_surface() -> None:
    sig = _signature()
    for forbidden in (
        "verdict",
        "decision",
        "summary",
        "counts",
        "score",
        "allowed",
        "denied",
        "authorize",
        "compliant",
        "legitimacy",
        "enforce",
        "escalate",
    ):
        assert not hasattr(sig, forbidden)


# ---------------------------------------------------------------------------
# Purity and serialization
# ---------------------------------------------------------------------------


def test_does_not_mutate_caller_metadata() -> None:
    caller_metadata = {"env": "test"}
    _signature(metadata=caller_metadata)
    assert caller_metadata == {"env": "test"}


def test_is_frozen() -> None:
    sig = _signature()
    with pytest.raises((AttributeError, TypeError)):
        sig.value = "changed"  # type: ignore[misc]


def test_to_dict_serializes_all_fields() -> None:
    data = _signature(
        signer="issuer", public_key_reference="key-1", metadata={"env": "test"}
    ).to_dict()
    assert data["signature_id"] == "sig-1"
    assert data["manifest_id"] == "man-1"
    assert data["record_id"] == "rec-1"
    assert data["trace_id"] == "req-1"
    assert data["canonicalization"] == "intentics-canonical-json/1"
    assert data["algorithm"] == "ed25519"
    assert data["value"] == "c2lnbmF0dXJlLXZhbHVlLWJhc2U2NA=="
    assert data["signer"] == "issuer"
    assert data["public_key_reference"] == "key-1"
    assert data["created_at"] == _NOW.isoformat()
    assert data["metadata"] == {"env": "test"}


def test_to_dict_has_no_secret_or_decision_fields() -> None:
    data = _signature().to_dict()
    for forbidden in (
        "private_key",
        "secret",
        "seed",
        "verified",
        "attestation",
        "verifier",
        "verdict",
        "decision",
        "score",
    ):
        assert forbidden not in data


def test_to_dict_null_optional_references_when_absent() -> None:
    data = _signature().to_dict()
    assert data["signer"] is None
    assert data["public_key_reference"] is None
