"""Tests for the constitution-package-manifest signature verifier (Sprint 62).

Everything here consumes the verifier through the **public** Runtime API
(``intentics.runtime``), exactly as an application would. The tests pin the
Sprint 62 doctrine: the verifier canonicalizes a ConstitutionPackageManifest via the
reused Sprint 59 canonicalizer, asks a caller-supplied verification callable whether
a signature matches those canonical bytes, and returns a structured result — it
establishes ONLY that the signature matches the canonical bytes, never trust,
authority, package validity, or a decision. API misuse raises; every actual attempt
returns a result. Keys stay with the caller; nothing is mutated.

All verification callables here are deterministic, non-secret fakes — no keys are
generated and no real cryptography is performed.
"""

from __future__ import annotations

from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionPackage,
    ConstitutionPackageDigestor,
    ConstitutionPackageIssuerReference,
    ConstitutionPackageManifest,
    ConstitutionPackageManifestBuilder,
    ConstitutionPackageManifestCanonicalizer,
    ConstitutionPackageManifestSignature,
    ConstitutionPackageManifestSignatureVerificationResult,
    ConstitutionPackageManifestSignatureVerifier,
    ConstitutionPackageManifestSigner,
    ConstitutionPackageManifestVerificationError,
    CRLRuleSet,
)


def _pkg(**overrides: object) -> ConstitutionPackage:
    fields: dict[str, object] = {
        "package_id": "cpkg:onboarding",
        "package_version": "1.0.0",
        "declared_purpose": "purpose:onboarding",
        "issuer_reference": ConstitutionPackageIssuerReference("prn:issuer:root"),
        "canonicalization": "intentics-canonical-json/1",
        "boundaries": (),
        "constraints": (),
        "crl_rule_set": CRLRuleSet(),
    }
    fields.update(overrides)
    return ConstitutionPackage(**fields)  # type: ignore[arg-type]


def _manifest(**pkg_overrides: object) -> ConstitutionPackageManifest:
    digest = ConstitutionPackageDigestor().digest(_pkg(**pkg_overrides))
    return ConstitutionPackageManifestBuilder().build(digest, manifest_id="man-1")


def _signature(
    manifest: ConstitutionPackageManifest, **overrides: Any
) -> ConstitutionPackageManifestSignature:
    fields: dict[str, Any] = {
        "signature_id": "sig-1",
        "package_id": manifest.package_id,
        "package_version": manifest.package_version,
        "manifest_id": manifest.manifest_id,
        "canonicalization": manifest.canonicalization,
        "algorithm": "ed25519",
        "value": "opaque-signature-value",
    }
    fields.update(overrides)
    return ConstitutionPackageManifestSignature(**fields)


def _accept(_: bytes, __: ConstitutionPackageManifestSignature) -> bool:
    return True


def _reject(_: bytes, __: ConstitutionPackageManifestSignature) -> bool:
    return False


def _verify(
    manifest: ConstitutionPackageManifest,
    signature: ConstitutionPackageManifestSignature,
    **kwargs: Any,
) -> ConstitutionPackageManifestSignatureVerificationResult:
    kwargs.setdefault("verification_function", _accept)
    return ConstitutionPackageManifestSignatureVerifier().verify(
        manifest, signature, **kwargs
    )


# ---------------------------------------------------------------------------
# Successful verification
# ---------------------------------------------------------------------------


def test_verifies_a_matching_signature() -> None:
    manifest = _manifest()
    result = _verify(manifest, _signature(manifest))
    assert isinstance(result, ConstitutionPackageManifestSignatureVerificationResult)
    assert result.verified is True
    assert result.error is None


def test_clean_false_when_callable_rejects() -> None:
    manifest = _manifest()
    result = _verify(manifest, _signature(manifest), verification_function=_reject)
    assert result.verified is False
    assert result.error is None  # a clean cryptographic False carries no error


def test_preserves_identity_and_algorithm() -> None:
    manifest = _manifest(package_id="cpkg:x", package_version="2.3.4")
    sig = _signature(manifest, algorithm="rsa-pss-sha256")
    result = _verify(manifest, sig)
    assert result.signature_id == "sig-1"
    assert result.package_id == "cpkg:x"
    assert result.package_version == "2.3.4"
    assert result.manifest_id == manifest.manifest_id
    assert result.algorithm == "rsa-pss-sha256"


# ---------------------------------------------------------------------------
# Canonicalization reuse / deterministic bytes to the verifier
# ---------------------------------------------------------------------------


def test_verifier_receives_exact_canonicalizer_bytes() -> None:
    manifest = _manifest()
    expected = ConstitutionPackageManifestCanonicalizer().canonicalize(manifest)
    seen: list[bytes] = []

    def capture(canonical: bytes, _: ConstitutionPackageManifestSignature) -> bool:
        seen.append(canonical)
        return True

    _verify(manifest, _signature(manifest), verification_function=capture)
    assert seen == [expected]


def test_canonicalization_is_deterministic_across_verify_calls() -> None:
    manifest = _manifest()
    seen: list[bytes] = []

    def capture(canonical: bytes, _: ConstitutionPackageManifestSignature) -> bool:
        seen.append(canonical)
        return True

    _verify(manifest, _signature(manifest), verification_function=capture)
    _verify(manifest, _signature(manifest), verification_function=capture)
    assert seen[0] == seen[1]


def test_round_trip_with_a_deterministic_fake_signer_and_verifier() -> None:
    # Sign with a deterministic fake, then verify by recomputing the same "signature"
    # over the canonical bytes — a full sign/verify round trip, no real crypto.
    manifest = _manifest()

    def fake_sign(canonical: bytes) -> str:
        return f"fake:{len(canonical)}"

    signature = ConstitutionPackageManifestSigner().sign(
        manifest,
        signature_id="sig-1",
        algorithm="fake",
        signing_function=fake_sign,
    )

    def fake_verify(
        canonical: bytes, sig: ConstitutionPackageManifestSignature
    ) -> bool:
        return sig.value == f"fake:{len(canonical)}"

    result = _verify(manifest, signature, verification_function=fake_verify)
    assert result.verified is True


# ---------------------------------------------------------------------------
# Tamper detection (via a recompute-based fake verifier)
# ---------------------------------------------------------------------------


def test_modified_manifest_fails_verification() -> None:
    manifest = _manifest()

    def fake_sign(canonical: bytes) -> str:
        return f"fake:{len(canonical)}"

    signature = ConstitutionPackageManifestSigner().sign(
        manifest,
        signature_id="sig-1",
        algorithm="fake",
        signing_function=fake_sign,
    )

    def fake_verify(
        canonical: bytes, sig: ConstitutionPackageManifestSignature
    ) -> bool:
        return sig.value == f"fake:{len(canonical)}"

    # A different manifest body (different digest_value length is not guaranteed, so
    # bind via a value that no longer matches by using a longer package id).
    other = _manifest(package_id="cpkg:onboarding-EXTENDED-DIFFERENT-LENGTH")
    # The signature still names the original identity, so binding mismatch triggers
    # first — proving the signature does not transfer to a different package.
    result = _verify(other, signature, verification_function=fake_verify)
    assert result.verified is False
    assert result.error is not None
    assert result.error.code == "binding_mismatch"


def test_modified_signature_value_fails_verification() -> None:
    manifest = _manifest()
    good = _signature(manifest, value="fixed")

    def only_fixed(_: bytes, sig: ConstitutionPackageManifestSignature) -> bool:
        return sig.value == "fixed"

    tampered = _signature(manifest, value="tampered")
    assert _verify(manifest, good, verification_function=only_fixed).verified is True
    assert (
        _verify(manifest, tampered, verification_function=only_fixed).verified is False
    )


# ---------------------------------------------------------------------------
# Binding precheck (identity consistency) — before the callable
# ---------------------------------------------------------------------------


def test_binding_mismatch_on_package_id_short_circuits_callable() -> None:
    manifest = _manifest()
    sig = _signature(manifest, package_id="cpkg:other")
    called = False

    def spy(_: bytes, __: ConstitutionPackageManifestSignature) -> bool:
        nonlocal called
        called = True
        return True

    result = _verify(manifest, sig, verification_function=spy)
    assert result.verified is False
    assert result.error is not None
    assert result.error.code == "binding_mismatch"
    assert result.error.details.get("field") == "package_id"
    assert called is False  # the callable is never invoked on a binding mismatch


def test_binding_mismatch_on_manifest_id() -> None:
    manifest = _manifest()
    sig = _signature(manifest, manifest_id="man-OTHER")
    result = _verify(manifest, sig)
    assert result.verified is False
    assert result.error is not None
    assert result.error.details.get("field") == "manifest_id"


def test_binding_mismatch_on_canonicalization() -> None:
    manifest = _manifest()
    sig = _signature(manifest, canonicalization="other-policy/9")
    result = _verify(manifest, sig)
    assert result.error is not None
    assert result.error.details.get("field") == "canonicalization"


# ---------------------------------------------------------------------------
# API misuse — raises
# ---------------------------------------------------------------------------


def test_invalid_manifest_raises() -> None:
    with pytest.raises(ConstitutionPackageManifestVerificationError) as exc:
        ConstitutionPackageManifestSignatureVerifier().verify(
            {"not": "a manifest"},  # type: ignore[arg-type]
            _signature(_manifest()),
            verification_function=_accept,
        )
    assert exc.value.code == "invalid_manifest"


def test_invalid_signature_raises() -> None:
    with pytest.raises(ConstitutionPackageManifestVerificationError) as exc:
        ConstitutionPackageManifestSignatureVerifier().verify(
            _manifest(),
            {"not": "a signature"},  # type: ignore[arg-type]
            verification_function=_accept,
        )
    assert exc.value.code == "invalid_signature"


def test_missing_verification_function_raises() -> None:
    manifest = _manifest()
    with pytest.raises(ConstitutionPackageManifestVerificationError) as exc:
        ConstitutionPackageManifestSignatureVerifier().verify(
            manifest, _signature(manifest), verification_function=None
        )
    assert exc.value.code == "missing_verification_function"


def test_non_callable_verification_function_raises() -> None:
    manifest = _manifest()
    with pytest.raises(ConstitutionPackageManifestVerificationError) as exc:
        ConstitutionPackageManifestSignatureVerifier().verify(
            manifest,
            _signature(manifest),
            verification_function="nope",  # type: ignore[arg-type]
        )
    assert exc.value.code == "missing_verification_function"


# ---------------------------------------------------------------------------
# Attempt failures — returned on the result
# ---------------------------------------------------------------------------


def test_canonicalization_failure_returns_result_not_raise() -> None:
    manifest = _manifest()
    object.__setattr__(manifest, "digest_value", object())
    called = False

    def spy(_: bytes, __: ConstitutionPackageManifestSignature) -> bool:
        nonlocal called
        called = True
        return True

    result = _verify(manifest, _signature(manifest), verification_function=spy)
    assert result.verified is False
    assert result.error is not None
    assert result.error.code == "canonicalization_failed"
    assert result.error.details.get("cause") == "unserializable_manifest"
    assert called is False


def test_verifier_exception_mapped_to_verification_failed() -> None:
    manifest = _manifest()

    def boom(_: bytes, __: ConstitutionPackageManifestSignature) -> bool:
        raise RuntimeError("public key path /keys/leaked.pem exploded")

    result = _verify(manifest, _signature(manifest), verification_function=boom)
    assert result.verified is False
    assert result.error is not None
    assert result.error.code == "verification_failed"
    # The raw exception message is NOT surfaced (no crypto/path leak).
    assert "leaked.pem" not in result.error.message
    assert "/keys" not in result.error.message


def test_non_bool_return_mapped_to_invalid_verification_result() -> None:
    manifest = _manifest()
    result = _verify(
        manifest,
        _signature(manifest),
        verification_function=lambda _c, _s: "yes",
    )
    assert result.verified is False
    assert result.error is not None
    assert result.error.code == "invalid_verification_result"


# ---------------------------------------------------------------------------
# Result object contract
# ---------------------------------------------------------------------------


def test_result_to_dict_shape() -> None:
    manifest = _manifest()
    data = _verify(manifest, _signature(manifest)).to_dict()
    assert set(data) == {
        "signature_id",
        "package_id",
        "package_version",
        "manifest_id",
        "algorithm",
        "verified",
        "error",
    }
    assert data["verified"] is True
    assert data["error"] is None


def test_result_is_frozen() -> None:
    result = _verify(_manifest(), _signature(_manifest()))
    with pytest.raises((AttributeError, TypeError)):
        result.verified = False  # type: ignore[misc]


def test_verified_true_cannot_carry_error() -> None:
    from intentics.runtime import RuntimeErrorDetail

    with pytest.raises(ValueError):
        ConstitutionPackageManifestSignatureVerificationResult(
            signature_id="sig-1",
            package_id="cpkg:x",
            package_version="1.0.0",
            manifest_id="man-1",
            algorithm="ed25519",
            verified=True,
            error=RuntimeErrorDetail(code="x", message="y"),
        )


# ---------------------------------------------------------------------------
# Purity / immutability
# ---------------------------------------------------------------------------


def test_does_not_mutate_manifest_or_signature() -> None:
    manifest = _manifest()
    sig = _signature(manifest)
    m_before = manifest.to_dict()
    s_before = sig.to_dict()
    _verify(manifest, sig)
    assert manifest.to_dict() == m_before
    assert sig.to_dict() == s_before


# ---------------------------------------------------------------------------
# Boundaries — verification is not trust / authority / decision
# ---------------------------------------------------------------------------


def test_verified_result_has_no_trust_authority_or_decision_surface() -> None:
    result = _verify(_manifest(), _signature(_manifest()))
    for forbidden in (
        "trust",
        "trusted",
        "authority",
        "authorized",
        "issuer",
        "certificate",
        "chain",
        "revoked",
        "decision",
        "admit",
        "allowed",
        "denied",
        "legitimacy",
        "score",
    ):
        assert not hasattr(result, forbidden)


def test_verifier_has_no_trust_resolve_or_decision_surface() -> None:
    verifier = ConstitutionPackageManifestSignatureVerifier()
    for forbidden in (
        "trust",
        "authorize",
        "authority",
        "resolve",
        "load",
        "registry",
        "revoke",
        "decide",
        "admit",
        "certificate",
    ):
        assert not hasattr(verifier, forbidden)


def test_verifier_holds_no_key_material() -> None:
    verifier = ConstitutionPackageManifestSignatureVerifier()
    for forbidden in ("private_key", "public_key", "key", "keys", "secret"):
        assert not hasattr(verifier, forbidden)


def test_module_imports_no_crypto_library_clock_or_io() -> None:
    import intentics.runtime._internal.constitution_package_manifest_verification as m

    for forbidden in (
        "hashlib",
        "hmac",
        "secrets",
        "cryptography",
        "uuid",
        "datetime",
        "socket",
        "urllib",
        "requests",
        "ConstitutionPackageRegistry",
        "DirectConstitutionPackageValidator",
    ):
        assert forbidden not in vars(m)


def test_a_verified_signature_does_not_imply_trust() -> None:
    # The whole point: verified=True is a byte-match fact, nothing about trust. There
    # is deliberately no trusted/authorized flag to read.
    result = _verify(_manifest(), _signature(_manifest()))
    assert result.verified is True
    assert not hasattr(result, "trusted")
    assert not hasattr(result, "authorized")


def test_only_intended_sprint62_symbols_exposed() -> None:
    import intentics.runtime as runtime

    symbols = {
        name for name in runtime.__all__ if "ConstitutionPackageManifest" in name
    } & {
        name
        for name in runtime.__all__
        if "Verif" in name and "ConstitutionPackage" in name
    }
    assert symbols == {
        "ConstitutionPackageManifestSignatureVerifier",
        "ConstitutionPackageManifestSignatureVerificationResult",
        "ConstitutionPackageManifestVerificationError",
    }
