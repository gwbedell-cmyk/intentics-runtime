"""Tests for the constitution-package-manifest signer (Sprint 61).

Everything here consumes the signer through the **public** Runtime API
(``intentics.runtime``), exactly as an application would. The tests pin the
Sprint 61 doctrine: the signer canonicalizes a ConstitutionPackageManifest via the
reused Sprint 59 canonicalizer, hands the canonical bytes to a caller-supplied
signing callable (keys stay with the caller), and returns a
ConstitutionPackageManifestSignature bound to the manifest identity — deterministic,
clock-free, key-free, verifying nothing and deciding nothing. Failures are
structured, never raw.

All signing callables here are deterministic, non-secret fakes — no keys are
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
    ConstitutionPackageManifestSigner,
    ConstitutionPackageManifestSigningError,
    CRLRuleSet,
)

# A deterministic, non-secret fake "signature" for a given canonical payload.
_FIXED_SIG = "fixed-signature-value"


def _fixed_signer(_: bytes) -> str:
    return _FIXED_SIG


def _echo_signer(canonical: bytes) -> str:
    # Deterministic function of the canonical bytes (still not real crypto).
    return f"sig:{len(canonical)}"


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


def _sign(manifest: ConstitutionPackageManifest, **overrides: Any) -> Any:
    kwargs: dict[str, Any] = {
        "signature_id": "sig-1",
        "algorithm": "ed25519",
        "signing_function": _fixed_signer,
    }
    kwargs.update(overrides)
    return ConstitutionPackageManifestSigner().sign(manifest, **kwargs)


# ---------------------------------------------------------------------------
# Successful signing
# ---------------------------------------------------------------------------


def test_signs_a_valid_manifest() -> None:
    manifest = _manifest()
    sig = _sign(manifest)
    assert isinstance(sig, ConstitutionPackageManifestSignature)
    assert sig.signature_id == "sig-1"
    assert sig.algorithm == "ed25519"
    assert sig.value == _FIXED_SIG


def test_preserves_package_identity() -> None:
    manifest = _manifest(package_id="cpkg:x", package_version="2.3.4")
    sig = _sign(manifest)
    assert sig.package_id == "cpkg:x"
    assert sig.package_version == "2.3.4"


def test_preserves_manifest_id_and_canonicalization() -> None:
    manifest = _manifest()
    sig = _sign(manifest)
    assert sig.manifest_id == manifest.manifest_id
    assert sig.canonicalization == manifest.canonicalization


def test_preserves_signer_and_key_reference() -> None:
    sig = _sign(
        _manifest(),
        signer="prn:issuer:root",
        public_key_reference="key:root:2026-01",
    )
    assert sig.signer == "prn:issuer:root"
    assert sig.public_key_reference == "key:root:2026-01"


def test_optional_references_default_to_none() -> None:
    sig = _sign(_manifest())
    assert sig.signer is None
    assert sig.public_key_reference is None


# ---------------------------------------------------------------------------
# Canonicalization reuse / exact bytes to the signer
# ---------------------------------------------------------------------------


def test_signer_receives_exact_canonicalizer_bytes() -> None:
    manifest = _manifest()
    expected = ConstitutionPackageManifestCanonicalizer().canonicalize(manifest)
    seen: list[bytes] = []

    def capture(canonical: bytes) -> str:
        seen.append(canonical)
        return "sig"

    ConstitutionPackageManifestSigner().sign(
        manifest,
        signature_id="sig-1",
        algorithm="ed25519",
        signing_function=capture,
    )
    assert seen == [expected]


def test_reuses_canonicalizer_no_second_serialization() -> None:
    # The value the callable signs is derived purely from the Sprint 59 canonical
    # bytes; an echo signer over those bytes matches an independent canonicalization.
    manifest = _manifest()
    expected = ConstitutionPackageManifestCanonicalizer().canonicalize(manifest)
    sig = _sign(manifest, signing_function=_echo_signer)
    assert sig.value == f"sig:{len(expected)}"


# ---------------------------------------------------------------------------
# Determinism and immutability
# ---------------------------------------------------------------------------


def test_deterministic_with_fixed_id_and_deterministic_signer() -> None:
    manifest = _manifest()
    a = _sign(manifest)
    b = _sign(manifest)
    assert a == b
    assert a.to_dict() == b.to_dict()


def test_does_not_mutate_the_manifest() -> None:
    manifest = _manifest()
    before = manifest.to_dict()
    _sign(manifest)
    assert manifest.to_dict() == before


def test_produces_expected_signature_object() -> None:
    manifest = _manifest()
    sig = _sign(manifest, signer="prn:issuer:root", public_key_reference="key:1")
    assert sig.to_dict() == {
        "signature_id": "sig-1",
        "package_id": manifest.package_id,
        "package_version": manifest.package_version,
        "manifest_id": manifest.manifest_id,
        "canonicalization": manifest.canonicalization,
        "algorithm": "ed25519",
        "value": _FIXED_SIG,
        "signer": "prn:issuer:root",
        "public_key_reference": "key:1",
    }


def test_identity_consistency_with_manifest() -> None:
    manifest = _manifest(package_id="cpkg:y", package_version="9.9.9")
    sig = _sign(manifest)
    assert (sig.package_id, sig.package_version, sig.manifest_id) == (
        manifest.package_id,
        manifest.package_version,
        manifest.manifest_id,
    )


# ---------------------------------------------------------------------------
# Structured errors
# ---------------------------------------------------------------------------


def test_invalid_manifest_input_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestSigningError) as exc:
        ConstitutionPackageManifestSigner().sign(
            {"not": "a manifest"},  # type: ignore[arg-type]
            signature_id="sig-1",
            algorithm="ed25519",
            signing_function=_fixed_signer,
        )
    assert exc.value.code == "invalid_manifest"


def test_missing_signing_function_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestSigningError) as exc:
        ConstitutionPackageManifestSigner().sign(
            _manifest(),
            signature_id="sig-1",
            algorithm="ed25519",
            signing_function=None,
        )
    assert exc.value.code == "missing_signing_function"


def test_non_callable_signing_function_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestSigningError) as exc:
        ConstitutionPackageManifestSigner().sign(
            _manifest(),
            signature_id="sig-1",
            algorithm="ed25519",
            signing_function="not-callable",  # type: ignore[arg-type]
        )
    assert exc.value.code == "missing_signing_function"


def test_canonicalization_failure_mapped_to_structured_error() -> None:
    manifest = _manifest()
    # Force unserializable content past the manifest's own validation.
    object.__setattr__(manifest, "digest_value", object())
    with pytest.raises(ConstitutionPackageManifestSigningError) as exc:
        _sign(manifest)
    assert exc.value.code == "canonicalization_failed"
    assert exc.value.detail.details.get("cause") == "unserializable_manifest"


def test_signer_exception_mapped_to_signing_failed() -> None:
    def boom(_: bytes) -> str:
        raise RuntimeError("private key on fire: /secret/key.pem")

    with pytest.raises(ConstitutionPackageManifestSigningError) as exc:
        _sign(_manifest(), signing_function=boom)
    assert exc.value.code == "signing_failed"
    # The raw exception message (which could leak a key path) is NOT exposed.
    assert "secret" not in exc.value.detail.message
    assert "/secret/key.pem" not in str(exc.value)


def test_empty_signer_output_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestSigningError) as exc:
        _sign(_manifest(), signing_function=lambda _: "")
    assert exc.value.code == "invalid_signature_value"


def test_non_string_signer_output_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestSigningError) as exc:
        _sign(_manifest(), signing_function=lambda _: b"bytes-not-str")
    assert exc.value.code == "invalid_signature_value"


def test_empty_algorithm_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestSigningError) as exc:
        _sign(_manifest(), algorithm="")
    assert exc.value.code == "invalid_signature_fields"


def test_empty_signature_id_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestSigningError) as exc:
        _sign(_manifest(), signature_id="")
    assert exc.value.code == "invalid_signature_fields"


def test_empty_signer_reference_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestSigningError) as exc:
        _sign(_manifest(), signer="")
    assert exc.value.code == "invalid_signature_fields"


def test_empty_key_reference_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestSigningError) as exc:
        _sign(_manifest(), public_key_reference="")
    assert exc.value.code == "invalid_signature_fields"


def test_error_carries_structured_detail() -> None:
    try:
        ConstitutionPackageManifestSigner().sign(
            None,  # type: ignore[arg-type]
            signature_id="sig-1",
            algorithm="ed25519",
            signing_function=_fixed_signer,
        )
    except ConstitutionPackageManifestSigningError as exc:
        assert exc.detail.code == "invalid_manifest"
        assert exc.detail.message
    else:  # pragma: no cover
        pytest.fail("expected ConstitutionPackageManifestSigningError")


# ---------------------------------------------------------------------------
# Opaque algorithm (RFC-0008 §22 / Sprint 60 ruling — no vocabulary)
# ---------------------------------------------------------------------------


def test_unknown_algorithm_is_accepted_opaquely() -> None:
    # No supported-algorithm vocabulary exists; an unknown label signs fine.
    sig = _sign(_manifest(), algorithm="some-future-alg-2099")
    assert sig.algorithm == "some-future-alg-2099"


# ---------------------------------------------------------------------------
# Boundaries — no keys, no verification, no trust/authority/decision
# ---------------------------------------------------------------------------


def test_signer_holds_no_key_material() -> None:
    signer = ConstitutionPackageManifestSigner()
    for forbidden in (
        "private_key",
        "public_key",
        "key",
        "keys",
        "secret",
        "keystore",
    ):
        assert not hasattr(signer, forbidden)


def test_signature_object_stores_no_key_material() -> None:
    sig = _sign(_manifest(), public_key_reference="key:1")
    for forbidden in ("private_key", "public_key", "secret", "key_bytes"):
        assert not hasattr(sig, forbidden)


def test_signer_has_no_verify_trust_or_decision_surface() -> None:
    signer = ConstitutionPackageManifestSigner()
    for forbidden in (
        "verify",
        "validate",
        "resolve",
        "trust",
        "authorize",
        "authority",
        "decide",
        "revoke",
        "certificate",
    ):
        assert not hasattr(signer, forbidden)


def test_module_imports_no_crypto_library_clock_or_io() -> None:
    import intentics.runtime._internal.constitution_package_manifest_signing as module

    for forbidden in (
        "hashlib",
        "hmac",
        "secrets",
        "cryptography",
        "uuid",
        "datetime",
        "timezone",
        "socket",
        "urllib",
        "requests",
    ):
        assert forbidden not in vars(module)


def test_no_package_contents_embedded_in_signature() -> None:
    # The signature references identity + canonicalization only; the CRL rule set,
    # boundaries, constraints, and issuer of the package are NOT copied in.
    manifest = _manifest()
    data = _sign(manifest).to_dict()
    assert set(data) == {
        "signature_id",
        "package_id",
        "package_version",
        "manifest_id",
        "canonicalization",
        "algorithm",
        "value",
        "signer",
        "public_key_reference",
    }


def test_only_intended_sprint61_symbols_exposed() -> None:
    import intentics.runtime as runtime

    symbols = {
        name
        for name in runtime.__all__
        if "ConstitutionPackageManifestSign" in name and "Signature" not in name
    }
    assert symbols == {
        "ConstitutionPackageManifestSigner",
        "ConstitutionPackageManifestSigningError",
    }


def test_signer_is_distinct_from_the_verifier() -> None:
    # The verifier arrives in Sprint 62; the signer (this sprint) is a separate
    # operation and does not itself verify.
    import intentics.runtime as runtime

    assert hasattr(runtime, "ConstitutionPackageManifestSigner")
    signer = runtime.ConstitutionPackageManifestSigner()
    assert not hasattr(signer, "verify")
