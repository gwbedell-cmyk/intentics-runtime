"""Tests for the constitution-package integrity verifier (Sprint 63).

Everything here consumes the verifier through the **public** Runtime API
(``intentics.runtime``), exactly as an application would. The tests pin the
Sprint 63 doctrine: the verifier ORCHESTRATES the existing chain components — it
recomputes the package digest with the Sprint 57 digestor, compares it against the
manifest's recorded digest metadata, checks versioned-identity and
canonicalization-policy consistency across the package/manifest/signature, and
verifies the detached signature via the reused Sprint 62 verifier — introducing no
new serialization, digest, canonicalization, signing, or cryptographic path. It
reports a three-valued status (verified / not_verified / indeterminate) and
establishes authenticity of BINDING only, never trust, authority, package validity,
or a decision. API misuse raises; every actual attempt returns a result. Keys stay
with the caller; nothing is mutated.

All verification callables here are deterministic, non-secret fakes — no keys are
generated and no real cryptography is performed.
"""

from __future__ import annotations

from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionPackage,
    ConstitutionPackageDigestor,
    ConstitutionPackageIntegrityStatus,
    ConstitutionPackageIntegrityVerificationError,
    ConstitutionPackageIntegrityVerificationResult,
    ConstitutionPackageIntegrityVerifier,
    ConstitutionPackageIssuerReference,
    ConstitutionPackageManifest,
    ConstitutionPackageManifestBuilder,
    ConstitutionPackageManifestCanonicalizer,
    ConstitutionPackageManifestSignature,
    ConstitutionPackageManifestSigner,
    CRLRuleSet,
    RuntimeErrorDetail,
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


def _manifest(package: ConstitutionPackage) -> ConstitutionPackageManifest:
    digest = ConstitutionPackageDigestor().digest(package)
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


def _signed(
    manifest: ConstitutionPackageManifest,
) -> ConstitutionPackageManifestSignature:
    """A signature produced by a deterministic fake signer (no real crypto)."""

    def fake_sign(canonical: bytes) -> str:
        return f"fake:{len(canonical)}"

    return ConstitutionPackageManifestSigner().sign(
        manifest,
        signature_id="sig-1",
        algorithm="fake",
        signing_function=fake_sign,
    )


def _fake_verify(canonical: bytes, sig: ConstitutionPackageManifestSignature) -> bool:
    """The verification counterpart of ``_signed`` (recomputes the fake signature)."""
    return sig.value == f"fake:{len(canonical)}"


def _verify(
    package: ConstitutionPackage,
    manifest: ConstitutionPackageManifest,
    signature: ConstitutionPackageManifestSignature,
    **kwargs: Any,
) -> ConstitutionPackageIntegrityVerificationResult:
    kwargs.setdefault("verification_function", _accept)
    return ConstitutionPackageIntegrityVerifier().verify(
        package, manifest, signature, **kwargs
    )


# ---------------------------------------------------------------------------
# Successful (intact) integrity binding
# ---------------------------------------------------------------------------


def test_verifies_an_intact_binding() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    result = _verify(pkg, manifest, _signature(manifest))
    assert isinstance(result, ConstitutionPackageIntegrityVerificationResult)
    assert result.status is ConstitutionPackageIntegrityStatus.VERIFIED
    assert result.digest_verified is True
    assert result.signature_verified is True
    assert result.error is None


def test_intact_binding_carries_the_versioned_identity() -> None:
    pkg = _pkg(package_id="cpkg:x", package_version="2.3.4")
    manifest = _manifest(pkg)
    result = _verify(pkg, manifest, _signature(manifest))
    assert result.package_id == "cpkg:x"
    assert result.package_version == "2.3.4"


def test_full_round_trip_with_a_deterministic_fake_signer() -> None:
    # Sign with a deterministic fake, then verify by recomputing it — a full
    # sign/verify round trip orchestrated end to end, no real cryptography.
    pkg = _pkg()
    manifest = _manifest(pkg)
    signature = _signed(manifest)
    result = _verify(pkg, manifest, signature, verification_function=_fake_verify)
    assert result.status is ConstitutionPackageIntegrityStatus.VERIFIED


def test_signature_callable_receives_exact_canonical_manifest_bytes() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    expected = ConstitutionPackageManifestCanonicalizer().canonicalize(manifest)
    seen: list[bytes] = []

    def capture(canonical: bytes, _: ConstitutionPackageManifestSignature) -> bool:
        seen.append(canonical)
        return True

    _verify(pkg, manifest, _signature(manifest), verification_function=capture)
    assert seen == [expected]


# ---------------------------------------------------------------------------
# Determinate breaks — status not_verified
# ---------------------------------------------------------------------------


def test_identity_mismatch_between_package_and_manifest() -> None:
    manifest = _manifest(_pkg(package_id="cpkg:a"))
    other = _pkg(package_id="cpkg:b")
    result = _verify(other, manifest, _signature(manifest))
    assert result.status is ConstitutionPackageIntegrityStatus.NOT_VERIFIED
    assert result.error is not None
    assert result.error.code == "identity_mismatch"
    assert result.error.details.get("field") == "package_id"


def test_identity_mismatch_on_package_version() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    sig = _signature(manifest, package_version="9.9.9")
    result = _verify(pkg, manifest, sig)
    assert result.status is ConstitutionPackageIntegrityStatus.NOT_VERIFIED
    assert result.error is not None
    assert result.error.code == "identity_mismatch"
    assert result.error.details.get("field") == "package_version"


def test_identity_mismatch_on_manifest_id_between_manifest_and_signature() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    sig = _signature(manifest, manifest_id="man-OTHER")
    result = _verify(pkg, manifest, sig)
    assert result.status is ConstitutionPackageIntegrityStatus.NOT_VERIFIED
    assert result.error is not None
    assert result.error.code == "identity_mismatch"
    assert result.error.details.get("field") == "manifest_id"


def test_digest_mismatch_on_changed_content_same_identity() -> None:
    # Same package identity, different content — the recomputed digest no longer
    # matches the manifest's recorded digest value.
    pkg = _pkg()
    manifest = _manifest(pkg)
    tampered = _pkg(declared_purpose="purpose:TAMPERED")
    result = _verify(tampered, manifest, _signature(manifest))
    assert result.status is ConstitutionPackageIntegrityStatus.NOT_VERIFIED
    assert result.digest_verified is False
    assert result.signature_verified is None  # never reached the signature step
    assert result.error is not None
    assert result.error.code == "digest_mismatch"
    assert result.error.details.get("field") == "digest_value"


def test_digest_mismatch_on_algorithm() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    object.__setattr__(manifest, "digest_algorithm", "sha-512")
    result = _verify(pkg, manifest, _signature(manifest))
    assert result.status is ConstitutionPackageIntegrityStatus.NOT_VERIFIED
    assert result.error is not None
    assert result.error.code == "digest_mismatch"
    assert result.error.details.get("field") == "digest_algorithm"


def test_canonicalization_policy_mismatch_on_manifest() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    object.__setattr__(manifest, "canonicalization", "other-policy/9")
    result = _verify(pkg, manifest, _signature(manifest))
    assert result.status is ConstitutionPackageIntegrityStatus.NOT_VERIFIED
    assert result.error is not None
    assert result.error.code == "canonicalization_policy_mismatch"
    assert result.error.details.get("source") == "manifest"


def test_canonicalization_policy_mismatch_on_signature() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    sig = _signature(manifest, canonicalization="other-policy/9")
    result = _verify(pkg, manifest, sig)
    assert result.status is ConstitutionPackageIntegrityStatus.NOT_VERIFIED
    assert result.error is not None
    assert result.error.code == "canonicalization_policy_mismatch"
    assert result.error.details.get("source") == "signature"


def test_signature_not_verified_is_a_determinate_break() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    result = _verify(pkg, manifest, _signature(manifest), verification_function=_reject)
    assert result.status is ConstitutionPackageIntegrityStatus.NOT_VERIFIED
    assert result.digest_verified is True
    assert result.signature_verified is False
    assert result.error is not None
    assert result.error.code == "signature_not_verified"


def test_tampered_signature_value_fails_the_binding() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    good = _signed(manifest)
    tampered = _signature(manifest, value="fake:0", algorithm="fake")
    assert (
        _verify(pkg, manifest, good, verification_function=_fake_verify).status
        is ConstitutionPackageIntegrityStatus.VERIFIED
    )
    tampered_result = _verify(
        pkg, manifest, tampered, verification_function=_fake_verify
    )
    assert tampered_result.status is ConstitutionPackageIntegrityStatus.NOT_VERIFIED
    assert tampered_result.signature_verified is False


# ---------------------------------------------------------------------------
# Indeterminate — the binding could not be determined
# ---------------------------------------------------------------------------


def test_digest_calculation_failure_is_indeterminate() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    # Make the package uncanonicalizable so the digestor fails.
    broken = _pkg()
    object.__setattr__(broken, "declared_purpose", object())
    result = _verify(broken, manifest, _signature(manifest))
    assert result.status is ConstitutionPackageIntegrityStatus.INDETERMINATE
    assert result.digest_verified is None
    assert result.signature_verified is None
    assert result.error is not None
    assert result.error.code == "digest_calculation_failed"
    assert result.error.details.get("cause") == "canonicalization_failed"


def test_signature_machinery_failure_is_indeterminate() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)

    def boom(_: bytes, __: ConstitutionPackageManifestSignature) -> bool:
        raise RuntimeError("public key path /keys/leaked.pem exploded")

    result = _verify(pkg, manifest, _signature(manifest), verification_function=boom)
    assert result.status is ConstitutionPackageIntegrityStatus.INDETERMINATE
    assert result.digest_verified is True
    assert result.signature_verified is None
    assert result.error is not None
    assert result.error.code == "signature_verification_failed"
    assert result.error.details.get("cause") == "verification_failed"


def test_non_bool_signature_result_is_indeterminate() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    result = _verify(
        pkg,
        manifest,
        _signature(manifest),
        verification_function=lambda _c, _s: "yes",
    )
    assert result.status is ConstitutionPackageIntegrityStatus.INDETERMINATE
    assert result.error is not None
    assert result.error.code == "signature_verification_failed"
    assert result.error.details.get("cause") == "invalid_verification_result"


def test_unexpected_digestor_failure_maps_to_integrity_verification_failed() -> None:
    # Defensive generic-catch path: if the digestor raises something other than the
    # structured ConstitutionPackageDigestError, it is reported as an indeterminate
    # integrity_verification_failed with only the exception type.
    pkg = _pkg()
    manifest = _manifest(pkg)
    verifier = ConstitutionPackageIntegrityVerifier()

    class _BoomDigestor:
        def digest(self, _package: ConstitutionPackage) -> Any:
            raise ValueError("secret internal detail")

    verifier._digestor = _BoomDigestor()  # type: ignore[assignment]
    result = verifier.verify(
        pkg, manifest, _signature(manifest), verification_function=_accept
    )
    assert result.status is ConstitutionPackageIntegrityStatus.INDETERMINATE
    assert result.error is not None
    assert result.error.code == "integrity_verification_failed"
    assert "secret internal detail" not in result.error.message


# ---------------------------------------------------------------------------
# No leaked cryptographic / serializer detail
# ---------------------------------------------------------------------------


def test_signature_machinery_failure_does_not_leak_raw_message() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)

    def boom(_: bytes, __: ConstitutionPackageManifestSignature) -> bool:
        raise RuntimeError("public key path /keys/leaked.pem exploded")

    result = _verify(pkg, manifest, _signature(manifest), verification_function=boom)
    assert result.error is not None
    assert "leaked.pem" not in result.error.message
    assert "/keys" not in result.error.message


# ---------------------------------------------------------------------------
# API misuse — raises
# ---------------------------------------------------------------------------


def test_invalid_package_raises() -> None:
    manifest = _manifest(_pkg())
    with pytest.raises(ConstitutionPackageIntegrityVerificationError) as exc:
        ConstitutionPackageIntegrityVerifier().verify(
            {"not": "a package"},  # type: ignore[arg-type]
            manifest,
            _signature(manifest),
            verification_function=_accept,
        )
    assert exc.value.code == "invalid_package"


def test_invalid_manifest_raises() -> None:
    pkg = _pkg()
    with pytest.raises(ConstitutionPackageIntegrityVerificationError) as exc:
        ConstitutionPackageIntegrityVerifier().verify(
            pkg,
            {"not": "a manifest"},  # type: ignore[arg-type]
            _signature(_manifest(pkg)),
            verification_function=_accept,
        )
    assert exc.value.code == "invalid_manifest"


def test_invalid_signature_raises() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    with pytest.raises(ConstitutionPackageIntegrityVerificationError) as exc:
        ConstitutionPackageIntegrityVerifier().verify(
            pkg,
            manifest,
            {"not": "a signature"},  # type: ignore[arg-type]
            verification_function=_accept,
        )
    assert exc.value.code == "invalid_signature"


def test_missing_verifier_raises() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    with pytest.raises(ConstitutionPackageIntegrityVerificationError) as exc:
        ConstitutionPackageIntegrityVerifier().verify(
            pkg, manifest, _signature(manifest), verification_function=None
        )
    assert exc.value.code == "invalid_verifier"


def test_non_callable_verifier_raises() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    with pytest.raises(ConstitutionPackageIntegrityVerificationError) as exc:
        ConstitutionPackageIntegrityVerifier().verify(
            pkg,
            manifest,
            _signature(manifest),
            verification_function="nope",  # type: ignore[arg-type]
        )
    assert exc.value.code == "invalid_verifier"


# ---------------------------------------------------------------------------
# Result object contract
# ---------------------------------------------------------------------------


def test_result_to_dict_shape() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    data = _verify(pkg, manifest, _signature(manifest)).to_dict()
    assert set(data) == {
        "package_id",
        "package_version",
        "status",
        "digest_verified",
        "signature_verified",
        "error",
    }
    assert data["status"] == "verified"
    assert data["digest_verified"] is True
    assert data["signature_verified"] is True
    assert data["error"] is None


def test_result_to_dict_serializes_error_and_status() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    data = _verify(
        pkg, manifest, _signature(manifest), verification_function=_reject
    ).to_dict()
    assert data["status"] == "not_verified"
    assert data["error"]["code"] == "signature_not_verified"


def test_result_is_frozen() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    result = _verify(pkg, manifest, _signature(manifest))
    with pytest.raises((AttributeError, TypeError)):
        result.status = ConstitutionPackageIntegrityStatus.NOT_VERIFIED  # type: ignore[misc]


def test_verified_status_cannot_carry_error() -> None:
    with pytest.raises(ValueError):
        ConstitutionPackageIntegrityVerificationResult(
            package_id="cpkg:x",
            package_version="1.0.0",
            status=ConstitutionPackageIntegrityStatus.VERIFIED,
            digest_verified=True,
            signature_verified=True,
            error=RuntimeErrorDetail(code="x", message="y"),
        )


def test_verified_status_requires_both_axes_true() -> None:
    with pytest.raises(ValueError):
        ConstitutionPackageIntegrityVerificationResult(
            package_id="cpkg:x",
            package_version="1.0.0",
            status=ConstitutionPackageIntegrityStatus.VERIFIED,
            digest_verified=True,
            signature_verified=None,
        )


def test_non_verified_status_requires_an_error() -> None:
    with pytest.raises(ValueError):
        ConstitutionPackageIntegrityVerificationResult(
            package_id="cpkg:x",
            package_version="1.0.0",
            status=ConstitutionPackageIntegrityStatus.NOT_VERIFIED,
            digest_verified=True,
            signature_verified=False,
        )


def test_invalid_status_type_rejected() -> None:
    with pytest.raises(TypeError):
        ConstitutionPackageIntegrityVerificationResult(
            package_id="cpkg:x",
            package_version="1.0.0",
            status="verified",  # type: ignore[arg-type]
        )


def test_non_bool_axis_rejected() -> None:
    with pytest.raises(TypeError):
        ConstitutionPackageIntegrityVerificationResult(
            package_id="cpkg:x",
            package_version="1.0.0",
            status=ConstitutionPackageIntegrityStatus.INDETERMINATE,
            digest_verified="yes",  # type: ignore[arg-type]
            error=RuntimeErrorDetail(code="x", message="y"),
        )


def test_status_enum_values() -> None:
    assert ConstitutionPackageIntegrityStatus.VERIFIED.value == "verified"
    assert ConstitutionPackageIntegrityStatus.NOT_VERIFIED.value == "not_verified"
    assert ConstitutionPackageIntegrityStatus.INDETERMINATE.value == "indeterminate"


# ---------------------------------------------------------------------------
# Determinism / purity / immutability
# ---------------------------------------------------------------------------


def test_verification_is_deterministic() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    sig = _signature(manifest)
    first = _verify(pkg, manifest, sig).to_dict()
    second = _verify(pkg, manifest, sig).to_dict()
    assert first == second


def test_does_not_mutate_inputs() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    sig = _signature(manifest)
    p_before = pkg.to_dict()
    m_before = manifest.to_dict()
    s_before = sig.to_dict()
    _verify(pkg, manifest, sig)
    assert pkg.to_dict() == p_before
    assert manifest.to_dict() == m_before
    assert sig.to_dict() == s_before


# ---------------------------------------------------------------------------
# Boundaries — integrity is not trust / authority / decision
# ---------------------------------------------------------------------------


def test_intact_binding_has_no_trust_authority_or_decision_surface() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    result = _verify(pkg, manifest, _signature(manifest))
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
        "valid",
        "score",
    ):
        assert not hasattr(result, forbidden)


def test_verifier_has_no_trust_resolve_or_decision_surface() -> None:
    verifier = ConstitutionPackageIntegrityVerifier()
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
    verifier = ConstitutionPackageIntegrityVerifier()
    for forbidden in ("private_key", "public_key", "key", "keys", "secret"):
        assert not hasattr(verifier, forbidden)


def test_an_intact_binding_does_not_imply_trust() -> None:
    pkg = _pkg()
    manifest = _manifest(pkg)
    result = _verify(pkg, manifest, _signature(manifest))
    assert result.status is ConstitutionPackageIntegrityStatus.VERIFIED
    assert not hasattr(result, "trusted")
    assert not hasattr(result, "authorized")


def test_module_imports_no_crypto_library_clock_or_io() -> None:
    import intentics.runtime._internal.constitution_package_integrity_verification as m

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


def test_only_intended_sprint63_symbols_exposed() -> None:
    import intentics.runtime as runtime

    symbols = {
        name for name in runtime.__all__ if "ConstitutionPackageIntegrity" in name
    }
    assert symbols == {
        "ConstitutionPackageIntegrityVerifier",
        "ConstitutionPackageIntegrityVerificationResult",
        "ConstitutionPackageIntegrityVerificationError",
        "ConstitutionPackageIntegrityStatus",
    }
