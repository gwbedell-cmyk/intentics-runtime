"""Tests for the evaluation-manifest signature verifier (Sprint 24).

Everything here consumes the verifier through the **public** Runtime API
(``intentics.runtime``). The tests prove the Sprint 24 doctrine: the verifier
canonicalizes the manifest (Sprint 21), rejects a signature that does not bind to
the manifest **before** any cryptographic check, delegates the check to a
caller-supplied callable (so no key material enters the Runtime), returns a
structured result reporting ``verified`` true/false, mutates nothing, and neither
attests, decides trust, manages keys, nor inspects constitutional verdicts.
"""

from __future__ import annotations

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
    EvaluationManifestSignatureVerificationResult,
    EvaluationManifestSignatureVerifier,
    EvaluationManifestSigner,
    EvaluationManifestVerificationError,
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


def _signature_for(manifest: Any, **overrides: Any) -> EvaluationManifestSignature:
    """A signature that binds to ``manifest`` (via the Sprint 23 signer)."""
    kwargs: dict[str, Any] = {
        "algorithm": "ed25519",
        "signing_function": lambda payload: "sig-value",
        "signature_id": "sig-1",
        "created_at": _NOW,
    }
    kwargs.update(overrides)
    return EvaluationManifestSigner().sign(manifest, **kwargs)


def _accept(payload: bytes, signature: EvaluationManifestSignature) -> bool:
    return True


def _reject(payload: bytes, signature: EvaluationManifestSignature) -> bool:
    return False


def _verify(manifest: Any, signature: Any, **overrides: Any) -> Any:
    kwargs: dict[str, Any] = {"verification_function": _accept}
    kwargs.update(overrides)
    return EvaluationManifestSignatureVerifier().verify(manifest, signature, **kwargs)


# ---------------------------------------------------------------------------
# Successful verification
# ---------------------------------------------------------------------------


def test_verifies_a_valid_pair_true() -> None:
    manifest = _manifest()
    signature = _signature_for(manifest)
    result = _verify(manifest, signature)
    assert isinstance(result, EvaluationManifestSignatureVerificationResult)
    assert result.verified is True
    assert result.error is None


def test_result_binds_identity_and_algorithm() -> None:
    manifest = _manifest(identifier="req-xyz")
    signature = _signature_for(manifest, algorithm="ecdsa-p256")
    result = _verify(manifest, signature)
    assert result.signature_id == "sig-1"
    assert result.manifest_id == "man-1"
    assert result.record_id == "rec-1"
    assert result.trace_id == "req-xyz"
    assert result.algorithm == "ecdsa-p256"


def test_verifier_uses_sprint21_canonical_bytes() -> None:
    manifest = _manifest()
    signature = _signature_for(manifest)
    captured: dict[str, bytes] = {}

    def capture(payload: bytes, sig: EvaluationManifestSignature) -> bool:
        captured["payload"] = payload
        return True

    _verify(manifest, signature, verification_function=capture)
    assert captured["payload"] == EvaluationManifestCanonicalizer().canonicalize(
        manifest
    )


def test_callable_receives_the_signature_object() -> None:
    manifest = _manifest()
    signature = _signature_for(manifest)
    seen: dict[str, Any] = {}

    def capture(payload: bytes, sig: EvaluationManifestSignature) -> bool:
        seen["sig"] = sig
        return True

    _verify(manifest, signature, verification_function=capture)
    assert seen["sig"] is signature


# ---------------------------------------------------------------------------
# False signature (clean cryptographic false)
# ---------------------------------------------------------------------------


def test_callable_false_produces_verified_false_no_error() -> None:
    manifest = _manifest()
    signature = _signature_for(manifest)
    result = _verify(manifest, signature, verification_function=_reject)
    assert result.verified is False
    assert result.error is None


# ---------------------------------------------------------------------------
# Binding precheck — fails before the callable is invoked
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "field",
    ["manifest_id", "record_id", "trace_id", "canonicalization"],
)
def test_binding_mismatch_fails_before_callable(field: str) -> None:
    manifest = _manifest()
    signature = _signature_for(manifest)
    # Tamper the signature's bound field so it no longer matches the manifest.
    object.__setattr__(signature, field, "tampered-value")

    called = {"n": 0}

    def spy(payload: bytes, sig: EvaluationManifestSignature) -> bool:
        called["n"] += 1
        return True

    result = _verify(manifest, signature, verification_function=spy)
    assert result.verified is False
    assert result.error is not None
    assert result.error.code == "binding_mismatch"
    assert result.error.details["field"] == field
    assert called["n"] == 0  # callable never invoked


# ---------------------------------------------------------------------------
# Structured errors (API misuse) — raised, not returned
# ---------------------------------------------------------------------------


def test_invalid_manifest_raises() -> None:
    signature = _signature_for(_manifest())
    with pytest.raises(EvaluationManifestVerificationError) as exc:
        EvaluationManifestSignatureVerifier().verify(
            {"not": "a manifest"}, signature, verification_function=_accept  # type: ignore[arg-type]
        )
    assert exc.value.code == "invalid_manifest"


def test_invalid_signature_raises() -> None:
    manifest = _manifest()
    with pytest.raises(EvaluationManifestVerificationError) as exc:
        EvaluationManifestSignatureVerifier().verify(
            manifest, {"not": "a signature"}, verification_function=_accept  # type: ignore[arg-type]
        )
    assert exc.value.code == "invalid_signature"


def test_missing_verification_function_raises() -> None:
    manifest = _manifest()
    signature = _signature_for(manifest)
    with pytest.raises(EvaluationManifestVerificationError) as exc:
        EvaluationManifestSignatureVerifier().verify(
            manifest, signature, verification_function=None
        )
    assert exc.value.code == "missing_verification_function"


def test_error_carries_structured_detail() -> None:
    try:
        EvaluationManifestSignatureVerifier().verify(
            None, _signature_for(_manifest()), verification_function=_accept  # type: ignore[arg-type]
        )
    except EvaluationManifestVerificationError as exc:
        assert exc.detail.code == "invalid_manifest"
        assert exc.detail.message
    else:  # pragma: no cover
        pytest.fail("expected EvaluationManifestVerificationError")


# ---------------------------------------------------------------------------
# Callable failure / bad return — reported on the result
# ---------------------------------------------------------------------------


def test_callable_failure_reported_on_result() -> None:
    manifest = _manifest()
    signature = _signature_for(manifest)

    def boom(payload: bytes, sig: EvaluationManifestSignature) -> bool:
        raise RuntimeError("verify backend down")

    result = _verify(manifest, signature, verification_function=boom)
    assert result.verified is False
    assert result.error is not None
    assert result.error.code == "verification_failed"


def test_non_bool_callable_return_reported_on_result() -> None:
    manifest = _manifest()
    signature = _signature_for(manifest)
    result = _verify(manifest, signature, verification_function=lambda p, s: "yes")
    assert result.verified is False
    assert result.error is not None
    assert result.error.code == "invalid_verification_result"


def test_canonicalization_failure_reported_on_result() -> None:
    manifest = _manifest()
    signature = _signature_for(manifest)
    object.__setattr__(manifest, "metadata", {"bad": object()})
    result = _verify(manifest, signature)
    assert result.verified is False
    assert result.error is not None
    assert result.error.code == "canonicalization_failed"


# ---------------------------------------------------------------------------
# No trust / attestation / decision surface
# ---------------------------------------------------------------------------


def test_result_has_no_trust_attestation_or_decision_fields() -> None:
    result = _verify(_manifest(), _signature_for(_manifest()))
    for forbidden in (
        "attestation",
        "attested",
        "trust",
        "trust_level",
        "signer_trust",
        "authority",
        "verifier_authority",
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
        assert not hasattr(result, forbidden)


def test_result_to_dict_has_only_intended_fields() -> None:
    data = _verify(_manifest(), _signature_for(_manifest())).to_dict()
    assert set(data) == {
        "signature_id",
        "manifest_id",
        "record_id",
        "trace_id",
        "algorithm",
        "verified",
        "error",
    }


def test_result_to_dict_serializes_error_detail() -> None:
    manifest = _manifest()
    signature = _signature_for(manifest)
    data = _verify(manifest, signature, verification_function=_reject).to_dict()
    assert data["verified"] is False
    assert data["error"] is None


# ---------------------------------------------------------------------------
# Purity and no key management
# ---------------------------------------------------------------------------


def test_does_not_mutate_the_manifest() -> None:
    manifest = _manifest()
    signature = _signature_for(manifest)
    before = manifest.to_dict()
    _verify(manifest, signature)
    assert manifest.to_dict() == before


def test_does_not_mutate_the_signature() -> None:
    manifest = _manifest()
    signature = _signature_for(manifest)
    before = signature.to_dict()
    _verify(manifest, signature)
    assert signature.to_dict() == before


def test_verifier_has_no_key_management_or_attestation_surface() -> None:
    verifier = EvaluationManifestSignatureVerifier()
    for forbidden in (
        "generate_key",
        "keygen",
        "store_key",
        "load_key",
        "rotate_key",
        "discover_key",
        "attest",
        "trust",
        "private_key",
        "secret",
        "evaluate",
        "decide",
    ):
        assert not hasattr(verifier, forbidden)
