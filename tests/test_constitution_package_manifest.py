"""Tests for the constitution-package manifest (Sprint 58).

Everything here consumes the manifest through the **public** Runtime API
(``intentics.runtime``), exactly as an application would. The tests pin the
Sprint 58 doctrine: a manifest is a portable, deterministic description of one
versioned package's digest provenance — built consistently from a
`ConstitutionPackageDigest`, naming a package revision `(package_id,
package_version)`, clock-free and runtime-version-free, enforcing a supported
digest algorithm — and it is a description only (no timestamp / signature /
attestation / trust / authority / verifier / decision surface).
"""

from __future__ import annotations

from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionPackage,
    ConstitutionPackageDigest,
    ConstitutionPackageDigestor,
    ConstitutionPackageIssuerReference,
    ConstitutionPackageManifest,
    ConstitutionPackageManifestBuilder,
    ConstitutionPackageManifestError,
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


def _digest(**overrides: object) -> ConstitutionPackageDigest:
    return ConstitutionPackageDigestor().digest(_pkg(**overrides))


def _manifest(**overrides: Any) -> ConstitutionPackageManifest:
    digest = overrides.pop("digest", None) or _digest()
    kwargs: dict[str, Any] = {"manifest_id": "man-1"}
    kwargs.update(overrides)
    return ConstitutionPackageManifestBuilder().build(digest, **kwargs)


# ---------------------------------------------------------------------------
# Construction from a digest
# ---------------------------------------------------------------------------


def test_builds_a_valid_manifest_from_a_digest() -> None:
    digest = _digest()
    manifest = ConstitutionPackageManifestBuilder().build(digest, manifest_id="man-1")
    assert isinstance(manifest, ConstitutionPackageManifest)
    assert manifest.manifest_id == "man-1"
    assert manifest.package_id == digest.package_id
    assert manifest.package_version == digest.package_version
    assert manifest.digest_algorithm == digest.algorithm
    assert manifest.digest_value == digest.value
    assert manifest.canonicalization == digest.canonicalization


def test_preserves_package_identity() -> None:
    digest = _digest(package_id="cpkg:x", package_version="2.3.4")
    manifest = _manifest(digest=digest)
    assert manifest.package_id == "cpkg:x"
    assert manifest.package_version == "2.3.4"


def test_preserves_digest_and_canonicalization() -> None:
    digest = _digest()
    manifest = _manifest(digest=digest)
    assert manifest.digest_algorithm == "sha-256"
    assert manifest.digest_value == digest.value
    assert manifest.canonicalization == "intentics-canonical-json/1"


def test_integration_with_sprint57_digest_end_to_end() -> None:
    # A package -> its Sprint 57 digest -> its Sprint 58 manifest, with no recompute
    # or mutation of the package in between.
    package = _pkg()
    digest = ConstitutionPackageDigestor().digest(package)
    manifest = ConstitutionPackageManifestBuilder().build(digest, manifest_id="m")
    assert manifest.digest_value == digest.value
    assert manifest.package_id == package.package_id
    assert manifest.package_version == package.package_version


# ---------------------------------------------------------------------------
# Determinism / equality / serialization
# ---------------------------------------------------------------------------


def test_equivalent_manifests_are_equal() -> None:
    assert _manifest() == _manifest()


def test_manifests_over_different_packages_differ() -> None:
    a = _manifest(digest=_digest(package_id="cpkg:a"))
    b = _manifest(digest=_digest(package_id="cpkg:b"))
    assert a != b


def test_to_dict_serializes_all_fields_deterministically() -> None:
    digest = _digest()
    data = _manifest(digest=digest).to_dict()
    assert data == {
        "manifest_id": "man-1",
        "package_id": "cpkg:onboarding",
        "package_version": "1.0.0",
        "digest_algorithm": "sha-256",
        "digest_value": digest.value,
        "canonicalization": "intentics-canonical-json/1",
    }
    # Repeated serialization is identical (no time / no ambient state).
    assert _manifest(digest=digest).to_dict() == data


def test_manifest_carries_no_timestamp_or_runtime_version() -> None:
    manifest = _manifest()
    assert not hasattr(manifest, "created_at")
    assert not hasattr(manifest, "runtime_version")
    assert "created_at" not in manifest.to_dict()
    assert "runtime_version" not in manifest.to_dict()


# ---------------------------------------------------------------------------
# Immutability
# ---------------------------------------------------------------------------


def test_manifest_is_frozen() -> None:
    manifest = _manifest()
    with pytest.raises((AttributeError, TypeError)):
        manifest.manifest_id = "changed"  # type: ignore[misc]


def test_build_does_not_mutate_the_digest() -> None:
    digest = _digest()
    before = digest.to_dict()
    ConstitutionPackageManifestBuilder().build(digest, manifest_id="m")
    assert digest.to_dict() == before


# ---------------------------------------------------------------------------
# Value-object validation (direct construction — plain TypeError/ValueError)
# ---------------------------------------------------------------------------


def _direct(**overrides: Any) -> ConstitutionPackageManifest:
    fields: dict[str, Any] = {
        "manifest_id": "man-1",
        "package_id": "cpkg:onboarding",
        "package_version": "1.0.0",
        "digest_algorithm": "sha-256",
        "digest_value": "ab" * 32,
        "canonicalization": "intentics-canonical-json/1",
    }
    fields.update(overrides)
    return ConstitutionPackageManifest(**fields)


def test_direct_construction_succeeds_with_valid_fields() -> None:
    manifest = _direct()
    assert manifest.digest_value == "ab" * 32


def test_malformed_manifest_id_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _direct(manifest_id="")


def test_malformed_package_id_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _direct(package_id="")


def test_malformed_package_version_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _direct(package_version="")


def test_missing_canonicalization_policy_id_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _direct(canonicalization="")


def test_unsupported_digest_algorithm_rejected() -> None:
    with pytest.raises(ValueError):
        _direct(digest_algorithm="sha-512")


def test_non_string_field_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _direct(package_id=123)


def test_uppercase_digest_value_rejected() -> None:
    with pytest.raises(ValueError):
        _direct(digest_value="AB" * 32)


def test_non_hex_digest_value_rejected() -> None:
    with pytest.raises(ValueError):
        _direct(digest_value="zz" * 32)


def test_truncated_but_hex_digest_value_is_accepted_as_lowercase_hex() -> None:
    # This model validates *lowercase-hex-ness*, not length (length is the digest's
    # algorithm concern, already enforced by Sprint 57). A short hex string is still
    # structurally a lowercase-hex value.
    manifest = _direct(digest_value="abcd")
    assert manifest.digest_value == "abcd"


def test_empty_digest_value_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _direct(digest_value="")


# ---------------------------------------------------------------------------
# Builder: structured errors
# ---------------------------------------------------------------------------


def test_builder_rejects_non_digest_with_structured_error() -> None:
    with pytest.raises(ConstitutionPackageManifestError) as exc:
        ConstitutionPackageManifestBuilder().build({"value": "x"}, manifest_id="m")  # type: ignore[arg-type]
    assert exc.value.code == "invalid_digest"
    assert exc.value.detail.code == "invalid_digest"


def test_builder_rejects_none_digest() -> None:
    with pytest.raises(ConstitutionPackageManifestError) as exc:
        ConstitutionPackageManifestBuilder().build(None, manifest_id="m")  # type: ignore[arg-type]
    assert exc.value.code == "invalid_digest"


def test_asserted_identity_matching_digest_succeeds() -> None:
    digest = _digest()
    manifest = ConstitutionPackageManifestBuilder().build(
        digest,
        manifest_id="m",
        package_id=digest.package_id,
        package_version=digest.package_version,
        digest_algorithm=digest.algorithm,
        digest_value=digest.value,
    )
    assert manifest.digest_value == digest.value


def test_mismatched_package_id_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestError) as exc:
        _manifest(package_id="cpkg:wrong")
    assert exc.value.code == "manifest_identity_mismatch"
    assert exc.value.detail.details.get("field") == "package_id"


def test_mismatched_package_version_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestError) as exc:
        _manifest(package_version="9.9.9")
    assert exc.value.code == "manifest_identity_mismatch"
    assert exc.value.detail.details.get("field") == "package_version"


def test_mismatched_digest_algorithm_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestError) as exc:
        _manifest(digest_algorithm="sha-512")
    assert exc.value.code == "manifest_identity_mismatch"
    assert exc.value.detail.details.get("field") == "digest_algorithm"


def test_mismatched_digest_value_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestError) as exc:
        _manifest(digest_value="deadbeef")
    assert exc.value.code == "manifest_identity_mismatch"
    assert exc.value.detail.details.get("field") == "digest_value"


# ---------------------------------------------------------------------------
# Boundaries — description only, no signature/verification/decision surface
# ---------------------------------------------------------------------------


def test_manifest_has_no_signature_or_key_fields() -> None:
    manifest = _manifest()
    for forbidden in (
        "signature",
        "signer",
        "public_key",
        "publickey",
        "private_key",
        "privatekey",
        "attestation",
        "trust",
        "authority",
        "verifier",
        "verification",
    ):
        assert not hasattr(manifest, forbidden)


def test_manifest_has_no_decision_or_aggregate_surface() -> None:
    manifest = _manifest()
    for forbidden in (
        "verdict",
        "decision",
        "summary",
        "counts",
        "score",
        "allowed",
        "denied",
        "authorize",
        "valid",
        "package_valid",
        "legitimacy",
        "enforce",
        "escalate",
    ):
        assert not hasattr(manifest, forbidden)


def test_to_dict_adds_no_signature_or_decision_fields() -> None:
    data = _manifest().to_dict()
    for forbidden in (
        "signature",
        "signer",
        "public_key",
        "private_key",
        "attestation",
        "trust",
        "authority",
        "verifier",
        "verdict",
        "decision",
        "package_valid",
        "score",
    ):
        assert forbidden not in data


def test_builder_has_no_sign_verify_or_resolve_surface() -> None:
    builder = ConstitutionPackageManifestBuilder()
    for forbidden in (
        "sign",
        "attest",
        "verify",
        "resolve",
        "validate",
        "evaluate",
        "canonicalize",
        "digest",
        "persist",
        "save",
        "decide",
        "authorize",
    ):
        assert not hasattr(builder, forbidden)


def test_manifest_module_imports_no_clock_registry_resolver_or_io() -> None:
    import intentics.runtime._internal.constitution_package_manifest as module

    for forbidden in (
        "datetime",
        "timezone",
        "socket",
        "urllib",
        "requests",
        "ConstitutionPackageRegistry",
        "DirectConstitutionPackageValidator",
    ):
        assert forbidden not in vars(module)


def test_only_intended_sprint58_symbols_exposed() -> None:
    import intentics.runtime as runtime

    # Exclude the Sprint 59 manifest *canonicalizer*, the Sprint 60/61 manifest
    # *signature* / *signer* symbols, and the Sprint 62 *verification* symbols, which
    # also contain "ConstitutionPackageManifest".
    symbols = {
        name
        for name in runtime.__all__
        if "ConstitutionPackageManifest" in name
        and "Canonicaliz" not in name
        and "Sign" not in name
        and "Verif" not in name
    }
    assert symbols == {
        "ConstitutionPackageManifest",
        "ConstitutionPackageManifestBuilder",
        "ConstitutionPackageManifestError",
    }


def test_no_package_signing_exists_yet() -> None:
    import intentics.runtime as runtime

    for forbidden in (
        "ConstitutionPackageSigner",
        "ConstitutionPackageSignatureVerifier",
    ):
        assert forbidden not in runtime.__all__
        assert not hasattr(runtime, forbidden)
