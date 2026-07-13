"""Tests for the evaluation-manifest signer (Sprint 23).

Everything here consumes the signer through the **public** Runtime API
(``intentics.runtime``). The tests prove the Sprint 23 doctrine: the signer
canonicalizes the manifest (Sprint 21), delegates signing to a caller-supplied
callable (so no key material enters the Runtime), returns an
``EvaluationManifestSignature`` bound to the manifest/record/trace identity,
mutates nothing, and neither verifies, attests, manages keys, nor decides.
"""

from __future__ import annotations

import base64
from datetime import datetime, timezone
from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalEvaluationRecorder,
    ConstitutionalRequest,
    CRLExpression,
    CRLLiteral,
    CRLOperator,
    CRLRule,
    CRLRuleSet,
    CRLRuleSetEvaluator,
    CRLValueType,
    EvaluationInputProjector,
    EvaluationManifestCanonicalizer,
    EvaluationManifestSignature,
    EvaluationManifestSigner,
    EvaluationManifestSigningError,
    EvaluationRecordDigestor,
    EvaluationRecordManifestBuilder,
)

_META = "nact.action_specification.metadata"
_NOW = datetime(2026, 7, 6, 12, 0, 0, tzinfo=timezone.utc)


def _manifest(identifier: str = "req-1", *, manifest_id: str = "man-1") -> Any:
    request = ConstitutionalRequest(
        identifier=identifier,
        actor=ConstitutionalActor(identifier="alice"),
        action=ConstitutionalAction(identifier="act"),
        context=ConstitutionalContext(identifier="ctx"),
        metadata={"region": "EU"},
    )
    inp = EvaluationInputProjector().project(request)
    rule_set = CRLRuleSet(
        [
            CRLRule(
                crl_version="1",
                rule_id="r1",
                rule_version="1",
                expression=CRLExpression(
                    operator=CRLOperator.EQUALS,
                    field=f"{_META}.region",
                    value=CRLLiteral(CRLValueType.STRING, "EU"),
                ),
            )
        ]
    )
    result = CRLRuleSetEvaluator().evaluate(rule_set, inp)
    record = ConstitutionalEvaluationRecorder().record(
        inp, result, record_id="rec-1", created_at=_NOW
    )
    digest = EvaluationRecordDigestor().digest(record)
    return EvaluationRecordManifestBuilder().build(
        digest, manifest_id=manifest_id, created_at=_NOW
    )


def _fake_sign(payload: bytes) -> str:
    """A deterministic stand-in signing callable (NOT real cryptography)."""
    return base64.b64encode(b"sig:" + payload[:8]).decode("ascii")


def _sign(manifest: Any, **overrides: Any) -> EvaluationManifestSignature:
    kwargs: dict[str, Any] = {
        "algorithm": "ed25519",
        "signing_function": _fake_sign,
        "created_at": _NOW,
    }
    kwargs.update(overrides)
    return EvaluationManifestSigner().sign(manifest, **kwargs)


# ---------------------------------------------------------------------------
# Signing
# ---------------------------------------------------------------------------


def test_signs_a_valid_manifest() -> None:
    manifest = _manifest()
    sig = _sign(manifest, signature_id="sig-1")
    assert isinstance(sig, EvaluationManifestSignature)
    assert sig.signature_id == "sig-1"
    assert sig.manifest_id == manifest.manifest_id
    assert sig.record_id == manifest.record_id
    assert sig.trace_id == manifest.trace_id
    assert sig.canonicalization == manifest.canonicalization
    assert sig.algorithm == "ed25519"
    assert sig.value  # non-empty
    assert sig.created_at == _NOW


def test_signer_uses_sprint21_canonical_bytes() -> None:
    manifest = _manifest()
    captured: dict[str, bytes] = {}

    def capture(payload: bytes) -> str:
        captured["payload"] = payload
        return "sig-value"

    _sign(manifest, signing_function=capture)
    assert captured["payload"] == EvaluationManifestCanonicalizer().canonicalize(
        manifest
    )


def test_binds_manifest_record_and_trace_identity() -> None:
    manifest = _manifest(identifier="req-xyz")
    sig = _sign(manifest)
    assert sig.manifest_id == "man-1"
    assert sig.record_id == "rec-1"
    assert sig.trace_id == "req-xyz"


def test_value_format_is_whatever_the_callable_returns() -> None:
    manifest = _manifest()
    sig = _sign(manifest, signing_function=lambda payload: "deadbeefCAFE==")
    assert sig.value == "deadbeefCAFE=="


def test_optional_signer_and_public_key_reference() -> None:
    sig = _sign(_manifest(), signer="did:example:issuer", public_key_reference="key-1")
    assert sig.signer == "did:example:issuer"
    assert sig.public_key_reference == "key-1"


# ---------------------------------------------------------------------------
# Signature identifier policy
# ---------------------------------------------------------------------------


def test_generates_signature_id_when_omitted() -> None:
    manifest = _manifest()
    a = _sign(manifest)
    b = _sign(manifest)
    assert a.signature_id and b.signature_id
    assert a.signature_id != b.signature_id


def test_caller_supplied_signature_id_is_used() -> None:
    assert _sign(_manifest(), signature_id="my-sig").signature_id == "my-sig"


def test_generates_timestamp_when_omitted() -> None:
    sig = EvaluationManifestSigner().sign(
        _manifest(), algorithm="ed25519", signing_function=_fake_sign
    )
    assert sig.created_at.tzinfo is not None


# ---------------------------------------------------------------------------
# Structured errors
# ---------------------------------------------------------------------------


def test_invalid_manifest_fails_clearly() -> None:
    with pytest.raises(EvaluationManifestSigningError) as exc:
        EvaluationManifestSigner().sign(
            {"not": "a manifest"}, algorithm="ed25519", signing_function=_fake_sign  # type: ignore[arg-type]
        )
    assert exc.value.code == "invalid_manifest"


def test_missing_signing_function_fails_clearly() -> None:
    with pytest.raises(EvaluationManifestSigningError) as exc:
        EvaluationManifestSigner().sign(
            _manifest(), algorithm="ed25519", signing_function=None
        )
    assert exc.value.code == "missing_signing_function"


def test_canonicalization_failure_fails_clearly() -> None:
    manifest = _manifest()
    object.__setattr__(manifest, "metadata", {"bad": object()})
    with pytest.raises(EvaluationManifestSigningError) as exc:
        _sign(manifest)
    assert exc.value.code == "canonicalization_failed"


def test_signing_function_failure_fails_clearly() -> None:
    def boom(payload: bytes) -> str:
        raise RuntimeError("hsm offline")

    with pytest.raises(EvaluationManifestSigningError) as exc:
        _sign(_manifest(), signing_function=boom)
    assert exc.value.code == "signing_failed"


@pytest.mark.parametrize("bad", ["", b"bytes-not-str", None, 123])
def test_invalid_signature_value_fails_clearly(bad: Any) -> None:
    with pytest.raises(EvaluationManifestSigningError) as exc:
        _sign(_manifest(), signing_function=lambda payload: bad)
    assert exc.value.code == "invalid_signature_value"


def test_invalid_metadata_fails_clearly() -> None:
    with pytest.raises(EvaluationManifestSigningError) as exc:
        _sign(_manifest(), metadata={"count": 3})
    assert exc.value.code == "invalid_signature_fields"


def test_error_carries_structured_detail() -> None:
    try:
        EvaluationManifestSigner().sign(
            None, algorithm="ed25519", signing_function=_fake_sign  # type: ignore[arg-type]
        )
    except EvaluationManifestSigningError as exc:
        assert exc.detail.code == "invalid_manifest"
        assert exc.detail.message
    else:  # pragma: no cover
        pytest.fail("expected EvaluationManifestSigningError")


# ---------------------------------------------------------------------------
# Purity and no key management
# ---------------------------------------------------------------------------


def test_does_not_mutate_the_manifest() -> None:
    manifest = _manifest()
    before = manifest.to_dict()
    _sign(manifest)
    assert manifest.to_dict() == before


def test_does_not_mutate_caller_metadata() -> None:
    caller_metadata = {"env": "test"}
    _sign(_manifest(), metadata=caller_metadata)
    assert caller_metadata == {"env": "test"}


def test_signer_has_no_key_management_or_verify_surface() -> None:
    signer = EvaluationManifestSigner()
    for forbidden in (
        "generate_key",
        "keygen",
        "store_key",
        "load_key",
        "rotate_key",
        "discover_key",
        "verify",
        "attest",
        "private_key",
        "secret",
    ):
        assert not hasattr(signer, forbidden)


def test_signer_has_no_decision_surface() -> None:
    signer = EvaluationManifestSigner()
    for forbidden in (
        "decide",
        "verdict",
        "decision",
        "score",
        "allow",
        "deny",
        "authorize",
        "enforce",
        "escalate",
    ):
        assert not hasattr(signer, forbidden)
