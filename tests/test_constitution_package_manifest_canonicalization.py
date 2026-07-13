"""Tests for canonical constitution-package-manifest serialization (Sprint 59).

Everything here consumes the canonicalizer through the **public** Runtime API
(``intentics.runtime``), exactly as an application would. The tests pin the
Sprint 59 doctrine: the canonical manifest form is deterministic UTF-8 canonical
JSON (Phase 1 ``intentics-canonical-json/1`` policy — sorted object keys, compact
separators, no whitespace), equivalent manifests serialize to identical bytes,
semantically different manifests differ, the package digest is never recomputed,
nothing is mutated, and no signature/verification/decision surface is added.

Exact expected bytes are asserted against fixed fixtures — not by parsing the
output back into an object.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionPackage,
    ConstitutionPackageDigestor,
    ConstitutionPackageIssuerReference,
    ConstitutionPackageManifest,
    ConstitutionPackageManifestBuilder,
    ConstitutionPackageManifestCanonicalizationError,
    ConstitutionPackageManifestCanonicalizer,
    CRLRuleSet,
)

# A fixed 64-char lowercase-hex digest value, so exact-byte fixtures are stable and
# independent of any real SHA-256 computation.
_HEX = "ab" * 32


def _direct(**overrides: Any) -> ConstitutionPackageManifest:
    fields: dict[str, Any] = {
        "manifest_id": "man-1",
        "package_id": "cpkg:onboarding",
        "package_version": "1.0.0",
        "digest_algorithm": "sha-256",
        "digest_value": _HEX,
        "canonicalization": "intentics-canonical-json/1",
    }
    fields.update(overrides)
    return ConstitutionPackageManifest(**fields)


def _canon(manifest: ConstitutionPackageManifest) -> bytes:
    return ConstitutionPackageManifestCanonicalizer().canonicalize(manifest)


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


# ---------------------------------------------------------------------------
# Exact canonical byte output (fixed fixtures)
# ---------------------------------------------------------------------------


def test_exact_canonical_bytes() -> None:
    expected = (
        b'{"canonicalization":"intentics-canonical-json/1",'
        b'"digest_algorithm":"sha-256",'
        b'"digest_value":"' + _HEX.encode("ascii") + b'",'
        b'"manifest_id":"man-1",'
        b'"package_id":"cpkg:onboarding",'
        b'"package_version":"1.0.0"}'
    )
    assert _canon(_direct()) == expected


def test_canonical_field_ordering_is_sorted() -> None:
    text = _canon(_direct()).decode("utf-8")
    keys = [
        "canonicalization",
        "digest_algorithm",
        "digest_value",
        "manifest_id",
        "package_id",
        "package_version",
    ]
    positions = [text.index(f'"{k}"') for k in keys]
    assert positions == sorted(positions)
    # And exactly the sorted order of the manifest's own keys.
    assert keys == sorted(_direct().to_dict())


def test_output_is_bytes_and_valid_utf8_json() -> None:
    out = _canon(_direct())
    assert isinstance(out, bytes)
    assert json.loads(out.decode("utf-8"))["package_id"] == "cpkg:onboarding"


def test_no_insignificant_whitespace() -> None:
    text = _canon(_direct()).decode("utf-8")
    assert " " not in text
    assert ", " not in text
    assert '": ' not in text
    assert "\n" not in text


# ---------------------------------------------------------------------------
# Determinism
# ---------------------------------------------------------------------------


def test_deterministic_across_repeated_calls() -> None:
    manifest = _direct()
    assert _canon(manifest) == _canon(manifest)


def test_equivalent_manifests_produce_identical_bytes() -> None:
    assert _canon(_direct()) == _canon(_direct())


def test_semantically_different_manifests_produce_different_bytes() -> None:
    assert _canon(_direct(manifest_id="man-1")) != _canon(_direct(manifest_id="man-2"))
    assert _canon(_direct(package_id="cpkg:a")) != _canon(_direct(package_id="cpkg:b"))
    assert _canon(_direct(package_version="1.0.0")) != _canon(
        _direct(package_version="2.0.0")
    )
    assert _canon(_direct(digest_value="cd" * 32)) != _canon(
        _direct(digest_value="ef" * 32)
    )


def test_matches_reference_canonical_json_policy() -> None:
    # Parity with the established intentics-canonical-json/1 policy used elsewhere.
    manifest = _direct()
    reference = json.dumps(
        manifest.to_dict(),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    assert _canon(manifest) == reference


# ---------------------------------------------------------------------------
# Field preservation
# ---------------------------------------------------------------------------


def test_preserves_all_manifest_fields() -> None:
    data = json.loads(_canon(_direct()).decode("utf-8"))
    assert data == {
        "manifest_id": "man-1",
        "package_id": "cpkg:onboarding",
        "package_version": "1.0.0",
        "digest_algorithm": "sha-256",
        "digest_value": _HEX,
        "canonicalization": "intentics-canonical-json/1",
    }


def test_utf8_values_are_not_ascii_escaped() -> None:
    # A non-ASCII package id round-trips as UTF-8 bytes (ensure_ascii=False).
    out = _canon(_direct(package_id="cpkg:région"))
    assert "cpkg:région".encode() in out
    assert b"\\u" not in out


# ---------------------------------------------------------------------------
# Integration with the Sprint 58 builder + Sprint 57 digest
# ---------------------------------------------------------------------------


def test_integration_with_builder_and_digest() -> None:
    digest = ConstitutionPackageDigestor().digest(_pkg())
    manifest = ConstitutionPackageManifestBuilder().build(digest, manifest_id="man-1")
    data = json.loads(_canon(manifest).decode("utf-8"))
    assert data["digest_value"] == digest.value
    assert data["package_id"] == "cpkg:onboarding"
    assert data["package_version"] == "1.0.0"
    assert data["digest_algorithm"] == "sha-256"
    assert data["canonicalization"] == "intentics-canonical-json/1"


def test_canonicalizer_does_not_recompute_the_digest() -> None:
    # The canonical bytes echo the manifest's stored digest_value verbatim, even when
    # that value does not match any real digest of any package.
    fabricated = _direct(digest_value="00" * 32)
    data = json.loads(_canon(fabricated).decode("utf-8"))
    assert data["digest_value"] == "00" * 32


# ---------------------------------------------------------------------------
# Structured errors
# ---------------------------------------------------------------------------


def test_invalid_manifest_input_fails_clearly() -> None:
    canon = ConstitutionPackageManifestCanonicalizer()
    with pytest.raises(ConstitutionPackageManifestCanonicalizationError) as exc:
        canon.canonicalize({"not": "a manifest"})  # type: ignore[arg-type]
    assert exc.value.code == "invalid_manifest"
    assert exc.value.detail.code == "invalid_manifest"


def test_none_input_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageManifestCanonicalizationError) as exc:
        ConstitutionPackageManifestCanonicalizer().canonicalize(None)  # type: ignore[arg-type]
    assert exc.value.code == "invalid_manifest"


def test_unserializable_content_fails_clearly() -> None:
    # Force non-serializable content past the manifest's own structural validation.
    manifest = _direct()
    object.__setattr__(manifest, "digest_value", object())
    with pytest.raises(ConstitutionPackageManifestCanonicalizationError) as exc:
        ConstitutionPackageManifestCanonicalizer().canonicalize(manifest)
    assert exc.value.code == "unserializable_manifest"


def test_error_carries_structured_detail() -> None:
    try:
        ConstitutionPackageManifestCanonicalizer().canonicalize(42)  # type: ignore[arg-type]
    except ConstitutionPackageManifestCanonicalizationError as exc:
        assert exc.detail.code == "invalid_manifest"
        assert exc.detail.message
    else:  # pragma: no cover
        pytest.fail("expected ConstitutionPackageManifestCanonicalizationError")


def test_does_not_leak_raw_serializer_exception() -> None:
    manifest = _direct()
    object.__setattr__(manifest, "digest_value", object())
    # A raw TypeError from json must not escape; only the structured error does.
    with pytest.raises(ConstitutionPackageManifestCanonicalizationError):
        ConstitutionPackageManifestCanonicalizer().canonicalize(manifest)


# ---------------------------------------------------------------------------
# Purity — no mutation
# ---------------------------------------------------------------------------


def test_does_not_mutate_the_manifest() -> None:
    manifest = _direct()
    before = manifest.to_dict()
    _canon(manifest)
    assert manifest.to_dict() == before


# ---------------------------------------------------------------------------
# Boundaries — payload only, no signature/verification/decision surface
# ---------------------------------------------------------------------------


def test_canonical_output_adds_no_signature_or_decision_fields() -> None:
    text = _canon(_direct()).decode("utf-8")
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
        "allowed",
        "denied",
        "authorize",
        "legitimacy",
    ):
        assert forbidden not in text


def test_canonicalizer_has_no_sign_verify_or_digest_surface() -> None:
    canon = ConstitutionPackageManifestCanonicalizer()
    for forbidden in (
        "sign",
        "attest",
        "verify",
        "digest",
        "resolve",
        "validate",
        "evaluate",
        "persist",
        "save",
        "decide",
        "authorize",
    ):
        assert not hasattr(canon, forbidden)


def test_module_imports_no_clock_registry_resolver_or_io() -> None:
    import intentics.runtime._internal.constitution_package_manifest_canonicalization as module  # noqa: E501

    for forbidden in (
        "datetime",
        "timezone",
        "socket",
        "urllib",
        "requests",
        "ConstitutionPackageDigestor",
        "ConstitutionPackageRegistry",
        "DirectConstitutionPackageValidator",
    ):
        assert forbidden not in vars(module)


def test_only_intended_sprint59_symbols_exposed() -> None:
    import intentics.runtime as runtime

    symbols = {
        name
        for name in runtime.__all__
        if "ConstitutionPackageManifestCanonicaliz" in name
    }
    assert symbols == {
        "ConstitutionPackageManifestCanonicalizer",
        "ConstitutionPackageManifestCanonicalizationError",
    }


def test_no_package_signing_exists_yet() -> None:
    import intentics.runtime as runtime

    for forbidden in (
        "ConstitutionPackageSigner",
        "ConstitutionPackageSignatureVerifier",
    ):
        assert forbidden not in runtime.__all__
        assert not hasattr(runtime, forbidden)
