"""Tests for the constitution-package digest (Sprint 57).

Everything here consumes the digestor through the **public** Runtime API
(``intentics.runtime``), exactly as an application would. The tests pin the
Sprint 57 doctrine: the digest is a deterministic SHA-256 fingerprint over the
Sprint 56 canonical bytes of a `ConstitutionPackage` — equivalent packages digest
identically, different packages differ, nothing is mutated, and the result is a
fingerprint only (no manifest / signature / attestation / trust / authority /
verifier / decision surface).
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionPackage,
    ConstitutionPackageAuthorityReference,
    ConstitutionPackageCanonicalizer,
    ConstitutionPackageDigest,
    ConstitutionPackageDigestError,
    ConstitutionPackageDigestor,
    ConstitutionPackageIssuerReference,
    CRLRuleSet,
)

_HEX64 = re.compile(r"\A[0-9a-f]{64}\Z")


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


def _digest(package: ConstitutionPackage) -> ConstitutionPackageDigest:
    return ConstitutionPackageDigestor().digest(package)


# ---------------------------------------------------------------------------
# Basic digesting
# ---------------------------------------------------------------------------


def test_digests_a_valid_package() -> None:
    digest = _digest(_pkg())
    assert isinstance(digest, ConstitutionPackageDigest)
    assert digest.package_id == "cpkg:onboarding"
    assert digest.package_version == "1.0.0"
    assert digest.algorithm == "sha-256"
    assert digest.canonicalization == "intentics-canonical-json/1"
    assert _HEX64.match(digest.value)


def test_digest_matches_sha256_of_canonical_bytes() -> None:
    package = _pkg()
    canonical = ConstitutionPackageCanonicalizer().canonicalize(package)
    expected = hashlib.sha256(canonical).hexdigest()
    assert _digest(package).value == expected


# ---------------------------------------------------------------------------
# Determinism
# ---------------------------------------------------------------------------


def test_deterministic_across_repeated_calls() -> None:
    package = _pkg()
    assert _digest(package).value == _digest(package).value


def test_equivalent_packages_produce_identical_digests() -> None:
    assert _digest(_pkg()).value == _digest(_pkg()).value


def test_metadata_ordering_does_not_change_digest() -> None:
    a = _pkg(metadata={"a": "1", "b": "2", "c": "3"})
    b = _pkg(metadata={"c": "3", "b": "2", "a": "1"})
    assert _digest(a).value == _digest(b).value


# ---------------------------------------------------------------------------
# Sensitivity: content changes change the digest
# ---------------------------------------------------------------------------


def test_different_package_id_produces_different_digest() -> None:
    assert (
        _digest(_pkg(package_id="cpkg:a")).value
        != _digest(_pkg(package_id="cpkg:b")).value
    )


def test_different_package_version_produces_different_digest() -> None:
    assert (
        _digest(_pkg(package_version="1.0.0")).value
        != _digest(_pkg(package_version="2.0.0")).value
    )


def test_different_declared_purpose_produces_different_digest() -> None:
    assert (
        _digest(_pkg(declared_purpose="purpose:a")).value
        != _digest(_pkg(declared_purpose="purpose:b")).value
    )


def test_different_boundaries_produce_different_digest() -> None:
    a = _pkg(boundaries=[ConstitutionalBoundary(identifier="bnd:a")])
    b = _pkg(boundaries=[ConstitutionalBoundary(identifier="bnd:b")])
    assert _digest(a).value != _digest(b).value


def test_different_constraints_produce_different_digest() -> None:
    a = _pkg(constraints=[ConstitutionalConstraint(identifier="cst:a")])
    b = _pkg(constraints=[ConstitutionalConstraint(identifier="cst:b")])
    assert _digest(a).value != _digest(b).value


def test_different_crl_material_produces_different_digest() -> None:
    a = _pkg(crl_rule_set=None, crl_rule_set_reference="ruleset:1")
    b = _pkg(crl_rule_set=None, crl_rule_set_reference="ruleset:2")
    assert _digest(a).value != _digest(b).value


def test_different_authority_references_produce_different_digest() -> None:
    a = _pkg(authority_references=[ConstitutionPackageAuthorityReference("auth:a")])
    b = _pkg(authority_references=[ConstitutionPackageAuthorityReference("auth:b")])
    assert _digest(a).value != _digest(b).value


# ---------------------------------------------------------------------------
# Value format & serialization
# ---------------------------------------------------------------------------


def test_value_is_lowercase_hex_of_length_64() -> None:
    value = _digest(_pkg()).value
    assert len(value) == 64
    assert value == value.lower()
    assert _HEX64.match(value)


def test_digest_to_dict_serializes_all_fields() -> None:
    data = _digest(_pkg()).to_dict()
    assert set(data) == {
        "package_id",
        "package_version",
        "algorithm",
        "value",
        "canonicalization",
    }
    assert data["algorithm"] == "sha-256"
    assert data["package_id"] == "cpkg:onboarding"
    assert data["package_version"] == "1.0.0"


# ---------------------------------------------------------------------------
# Result construction validation
# ---------------------------------------------------------------------------


def test_digest_rejects_non_hex_value() -> None:
    with pytest.raises(ValueError):
        ConstitutionPackageDigest(
            package_id="cpkg:x",
            package_version="1.0.0",
            algorithm="sha-256",
            value="NOTHEX",
            canonicalization="intentics-canonical-json/1",
        )


def test_digest_rejects_empty_identity() -> None:
    with pytest.raises((TypeError, ValueError)):
        ConstitutionPackageDigest(
            package_id="",
            package_version="1.0.0",
            algorithm="sha-256",
            value="ab" * 32,
            canonicalization="intentics-canonical-json/1",
        )


# ---------------------------------------------------------------------------
# Structured errors
# ---------------------------------------------------------------------------


def test_invalid_package_input_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageDigestError) as exc:
        ConstitutionPackageDigestor().digest({"not": "a package"})  # type: ignore[arg-type]
    assert exc.value.code == "invalid_package"


def test_none_input_fails_clearly() -> None:
    with pytest.raises(ConstitutionPackageDigestError) as exc:
        ConstitutionPackageDigestor().digest(None)  # type: ignore[arg-type]
    assert exc.value.code == "invalid_package"


def test_canonicalization_failure_fails_clearly() -> None:
    package = _pkg()
    # Force non-serializable content past the package's own structural validation.
    object.__setattr__(package, "metadata", {"bad": object()})
    with pytest.raises(ConstitutionPackageDigestError) as exc:
        ConstitutionPackageDigestor().digest(package)
    assert exc.value.code == "canonicalization_failed"
    assert exc.value.detail.details.get("cause") == "unserializable_package"


def test_error_carries_structured_detail() -> None:
    try:
        ConstitutionPackageDigestor().digest(42)  # type: ignore[arg-type]
    except ConstitutionPackageDigestError as exc:
        assert exc.detail.code == "invalid_package"
        assert exc.detail.message
    else:  # pragma: no cover
        pytest.fail("expected ConstitutionPackageDigestError")


# ---------------------------------------------------------------------------
# Purity — no mutation
# ---------------------------------------------------------------------------


def test_does_not_mutate_the_package() -> None:
    package = _pkg(
        boundaries=[ConstitutionalBoundary(identifier="bnd:eu")],
        metadata={"label": "onboarding"},
    )
    before = package.to_dict()
    _digest(package)
    assert package.to_dict() == before


# ---------------------------------------------------------------------------
# Boundaries — fingerprint only, no manifest/signature/verifier/decision surface
# ---------------------------------------------------------------------------


def test_digest_has_no_signature_manifest_or_authority_fields() -> None:
    digest = _digest(_pkg())
    for forbidden in (
        "signature",
        "signer",
        "public_key",
        "publickey",
        "manifest",
        "attestation",
        "trust",
        "authority",
        "verifier",
        "verification",
    ):
        assert not hasattr(digest, forbidden)


def test_digest_has_no_decision_or_aggregate_surface() -> None:
    digest = _digest(_pkg())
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
        assert not hasattr(digest, forbidden)


def test_digest_to_dict_adds_no_signature_or_decision_fields() -> None:
    data = _digest(_pkg()).to_dict()
    for forbidden in (
        "signature",
        "signer",
        "public_key",
        "manifest",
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


def test_digestor_has_no_sign_verify_or_resolve_surface() -> None:
    digestor = ConstitutionPackageDigestor()
    for forbidden in (
        "sign",
        "attest",
        "verify",
        "manifest",
        "resolve",
        "validate",
        "evaluate",
        "persist",
        "save",
        "decide",
        "authorize",
    ):
        assert not hasattr(digestor, forbidden)


def test_digest_module_imports_no_registry_resolver_or_io() -> None:
    import intentics.runtime._internal.constitution_package_digest as module

    for forbidden in (
        "ConstitutionPackageRegistry",
        "ConstitutionPackageQuery",
        "DirectConstitutionPackageValidator",
        "AuthorityRecordRegistry",
        "DirectAttestationValidator",
        "DirectTrustPolicyEvaluator",
        "datetime",
        "socket",
        "urllib",
        "requests",
    ):
        assert forbidden not in vars(module)


def test_only_intended_sprint57_symbols_exposed() -> None:
    import intentics.runtime as runtime

    symbols = {name for name in runtime.__all__ if "ConstitutionPackageDigest" in name}
    assert symbols == {
        "ConstitutionPackageDigest",
        "ConstitutionPackageDigestor",
        "ConstitutionPackageDigestError",
    }


def test_no_package_signing_exists_yet() -> None:
    # The package manifest arrives in Sprint 58; the signer/verifier remain future work.
    import intentics.runtime as runtime

    for forbidden in (
        "ConstitutionPackageSigner",
        "ConstitutionPackageSignatureVerifier",
    ):
        assert forbidden not in runtime.__all__
        assert not hasattr(runtime, forbidden)


# ---------------------------------------------------------------------------
# Chain consistency: the package digest mirrors the record digest shape
# ---------------------------------------------------------------------------


def test_digest_reuses_the_canonicalizer_policy_id() -> None:
    # The digest records exactly the canonicalization policy its bytes came from,
    # so a future manifest/signature is never ambiguous about the canonical form.
    package = _pkg()
    canonical = ConstitutionPackageCanonicalizer().canonicalize(package)
    digest = _digest(package)
    assert digest.value == hashlib.sha256(canonical).hexdigest()
    assert digest.canonicalization == "intentics-canonical-json/1"


def test_neighbouring_behavior_unchanged() -> None:
    from intentics.runtime import (
        ConstitutionPackageQuery,
        ConstitutionPackageQueryEngine,
        ConstitutionPackageRegistry,
    )

    package: Any = _pkg()
    registry = ConstitutionPackageRegistry([package])
    engine = ConstitutionPackageQueryEngine(registry)
    assert len(engine.run(ConstitutionPackageQuery())) == 1
