"""Tests for the constitution-package-manifest signature object (Sprint 60).

Everything here consumes the signature object through the **public** Runtime API
(``intentics.runtime``), exactly as an application would. The tests pin the
Sprint 60 doctrine: the signature object is an immutable *container* for detached
signature material over a canonical ConstitutionPackageManifest — it names the
signed package revision, records an opaque algorithm and value plus optional
references, performs NO cryptography, holds NO key material, and a well-formed
object is not a claim that the signature is valid.

All signature values here are fixed, non-secret placeholders — no keys are
generated and no cryptography is performed.
"""

from __future__ import annotations

from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionPackage,
    ConstitutionPackageDigestor,
    ConstitutionPackageIssuerReference,
    ConstitutionPackageManifestBuilder,
    ConstitutionPackageManifestSignature,
    CRLRuleSet,
)

# A fixed, non-secret placeholder signature value (opaque; not a real signature).
_SIG = "c2lnbmF0dXJlLXZhbHVl"  # base64-looking, but treated as opaque here


def _sig(**overrides: Any) -> ConstitutionPackageManifestSignature:
    fields: dict[str, Any] = {
        "signature_id": "sig-1",
        "package_id": "cpkg:onboarding",
        "package_version": "1.0.0",
        "manifest_id": "man-1",
        "canonicalization": "intentics-canonical-json/1",
        "algorithm": "ed25519",
        "value": _SIG,
    }
    fields.update(overrides)
    return ConstitutionPackageManifestSignature(**fields)


# ---------------------------------------------------------------------------
# Construction and field preservation
# ---------------------------------------------------------------------------


def test_constructs_with_valid_metadata() -> None:
    sig = _sig()
    assert isinstance(sig, ConstitutionPackageManifestSignature)
    assert sig.signature_id == "sig-1"
    assert sig.package_id == "cpkg:onboarding"
    assert sig.package_version == "1.0.0"
    assert sig.manifest_id == "man-1"
    assert sig.canonicalization == "intentics-canonical-json/1"
    assert sig.algorithm == "ed25519"
    assert sig.value == _SIG


def test_preserves_package_identity() -> None:
    sig = _sig(package_id="cpkg:x", package_version="2.3.4")
    assert sig.package_id == "cpkg:x"
    assert sig.package_version == "2.3.4"


def test_preserves_algorithm_and_value_verbatim() -> None:
    sig = _sig(algorithm="rsa-pss-sha256", value="AAAA-opaque-BBBB")
    assert sig.algorithm == "rsa-pss-sha256"
    assert sig.value == "AAAA-opaque-BBBB"


def test_optional_references_default_to_none() -> None:
    sig = _sig()
    assert sig.signer is None
    assert sig.public_key_reference is None


def test_preserves_optional_signer_and_key_reference() -> None:
    sig = _sig(signer="prn:issuer:root", public_key_reference="key:root:2026-01")
    assert sig.signer == "prn:issuer:root"
    assert sig.public_key_reference == "key:root:2026-01"


# ---------------------------------------------------------------------------
# Opaque algorithm / value (RFC-0008 §22 deferral — no closed vocabulary)
# ---------------------------------------------------------------------------


def test_unknown_algorithm_is_accepted_opaquely() -> None:
    # RFC-0008 §22 defers signature algorithm semantics; an unknown label is NOT
    # rejected. Only a missing/empty label fails.
    sig = _sig(algorithm="some-future-alg-2099")
    assert sig.algorithm == "some-future-alg-2099"


def test_no_encoding_is_enforced_on_value() -> None:
    # The value is opaque; a non-base64/non-hex string is still a structurally valid
    # (present) signature value. Cryptographic correctness is not checked here.
    sig = _sig(value="not!base64!or!hex!")
    assert sig.value == "not!base64!or!hex!"


# ---------------------------------------------------------------------------
# Immutability and deterministic equality
# ---------------------------------------------------------------------------


def test_signature_is_frozen() -> None:
    sig = _sig()
    with pytest.raises((AttributeError, TypeError)):
        sig.value = "changed"  # type: ignore[misc]


def test_equivalent_signatures_are_equal() -> None:
    assert _sig() == _sig()


def test_signatures_differing_in_any_field_are_unequal() -> None:
    assert _sig() != _sig(signature_id="sig-2")
    assert _sig() != _sig(package_id="cpkg:other")
    assert _sig() != _sig(package_version="2.0.0")
    assert _sig() != _sig(manifest_id="man-2")
    assert _sig() != _sig(algorithm="rsa-pss-sha256")
    assert _sig() != _sig(value="different")
    assert _sig() != _sig(signer="prn:a")
    assert _sig() != _sig(public_key_reference="key:a")


def test_equality_is_deterministic_no_timestamp_or_identity_noise() -> None:
    # No created_at / object identity affects equality — two independently built
    # signatures with identical content compare equal.
    assert _sig(signer="s", public_key_reference="k") == _sig(
        signer="s", public_key_reference="k"
    )


# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------


def test_to_dict_serializes_all_fields() -> None:
    data = _sig(signer="prn:issuer:root", public_key_reference="key:1").to_dict()
    assert data == {
        "signature_id": "sig-1",
        "package_id": "cpkg:onboarding",
        "package_version": "1.0.0",
        "manifest_id": "man-1",
        "canonicalization": "intentics-canonical-json/1",
        "algorithm": "ed25519",
        "value": _SIG,
        "signer": "prn:issuer:root",
        "public_key_reference": "key:1",
    }


def test_to_dict_includes_absent_optionals_as_none() -> None:
    data = _sig().to_dict()
    assert data["signer"] is None
    assert data["public_key_reference"] is None


def test_to_dict_carries_no_timestamp_or_metadata() -> None:
    data = _sig().to_dict()
    assert "created_at" not in data
    assert "metadata" not in data


# ---------------------------------------------------------------------------
# Structural validation (plain TypeError/ValueError — value-object convention)
# ---------------------------------------------------------------------------


def test_invalid_package_id_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _sig(package_id="")


def test_invalid_package_version_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _sig(package_version="")


def test_missing_algorithm_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _sig(algorithm="")


def test_non_string_algorithm_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _sig(algorithm=123)


def test_empty_signature_value_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _sig(value="")


def test_missing_signature_id_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _sig(signature_id="")


def test_missing_manifest_id_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _sig(manifest_id="")


def test_missing_canonicalization_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _sig(canonicalization="")


def test_empty_signer_reference_rejected_when_present() -> None:
    with pytest.raises((TypeError, ValueError)):
        _sig(signer="")


def test_empty_key_reference_rejected_when_present() -> None:
    with pytest.raises((TypeError, ValueError)):
        _sig(public_key_reference="")


def test_unknown_constructor_field_rejected() -> None:
    # Frozen dataclass: an unknown field is a TypeError (closed schema).
    with pytest.raises(TypeError):
        ConstitutionPackageManifestSignature(  # type: ignore[call-arg]
            signature_id="sig-1",
            package_id="cpkg:onboarding",
            package_version="1.0.0",
            manifest_id="man-1",
            canonicalization="intentics-canonical-json/1",
            algorithm="ed25519",
            value=_SIG,
            unexpected="x",
        )


# ---------------------------------------------------------------------------
# No cryptography / no key material / no verification surface
# ---------------------------------------------------------------------------


def test_structural_construction_performs_no_verification() -> None:
    # A syntactically valid but cryptographically meaningless value constructs fine;
    # nothing verifies it, and no "verified"/"valid" flag appears.
    sig = _sig(value="00")
    assert sig.value == "00"
    for forbidden in ("verified", "is_valid", "valid", "verify", "verification"):
        assert not hasattr(sig, forbidden)


def test_holds_no_key_material() -> None:
    sig = _sig(public_key_reference="key:1")
    for forbidden in (
        "private_key",
        "privatekey",
        "public_key",
        "publickey",
        "secret",
        "key_bytes",
        "keymaterial",
    ):
        assert not hasattr(sig, forbidden)
    # public_key_reference is a reference string, not key bytes.
    assert sig.public_key_reference == "key:1"


def test_no_trust_authority_or_decision_surface() -> None:
    sig = _sig()
    for forbidden in (
        "trust",
        "trust_status",
        "authority",
        "authority_status",
        "certificate",
        "cert_chain",
        "chain",
        "decision",
        "allowed",
        "denied",
        "authorize",
        "legitimacy",
        "score",
    ):
        assert not hasattr(sig, forbidden)


def test_module_defines_no_signing_or_verification_service() -> None:
    import intentics.runtime._internal.constitution_package_manifest_signature as module

    for forbidden in (
        "sign",
        "verify",
        "ConstitutionPackageManifestSigner",
        "ConstitutionPackageManifestSignatureVerifier",
        "hashlib",
        "hmac",
        "datetime",
        "socket",
        "urllib",
    ):
        assert forbidden not in vars(module)


# ---------------------------------------------------------------------------
# Integration with the Sprint 58 manifest identity
# ---------------------------------------------------------------------------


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


def test_binds_to_a_real_manifest_identity() -> None:
    digest = ConstitutionPackageDigestor().digest(_pkg())
    manifest = ConstitutionPackageManifestBuilder().build(digest, manifest_id="man-1")
    sig = ConstitutionPackageManifestSignature(
        signature_id="sig-1",
        package_id=manifest.package_id,
        package_version=manifest.package_version,
        manifest_id=manifest.manifest_id,
        canonicalization=manifest.canonicalization,
        algorithm="ed25519",
        value=_SIG,
    )
    assert sig.package_id == manifest.package_id
    assert sig.package_version == manifest.package_version
    assert sig.manifest_id == manifest.manifest_id
    assert sig.canonicalization == manifest.canonicalization


# ---------------------------------------------------------------------------
# Public API surface
# ---------------------------------------------------------------------------


def test_only_intended_sprint60_symbol_exposed() -> None:
    import intentics.runtime as runtime

    # Exclude the Sprint 62 signature *verification* symbols, which also contain
    # "ConstitutionPackageManifest" and "Signature".
    signature_symbols = {
        name
        for name in runtime.__all__
        if "ConstitutionPackageManifest" in name
        and "Signature" in name
        and "Verif" not in name
    }
    assert signature_symbols == {"ConstitutionPackageManifestSignature"}
