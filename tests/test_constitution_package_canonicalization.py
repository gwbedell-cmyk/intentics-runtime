"""Tests for canonical constitution-package serialization (Sprint 56).

These tests pin the *deterministic canonical substrate* contract: a
`ConstitutionPackageCanonicalizer` re-encodes a `ConstitutionPackage` into stable UTF-8
canonical-JSON bytes (Phase 1 `intentics-canonical-json/1` policy) - **and computes,
resolves, evaluates, verifies, and decides nothing**. Same content -> same bytes; the
package is never mutated.

Everything is imported through the public Runtime API, exactly as an application would.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionPackage,
    ConstitutionPackageAttestationReference,
    ConstitutionPackageAuthorityReference,
    ConstitutionPackageCanonicalizationError,
    ConstitutionPackageCanonicalizer,
    ConstitutionPackageIssuerReference,
    ConstitutionPackageSignatureReference,
    ConstitutionPackageTrustPolicyReference,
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


def _canon(package: ConstitutionPackage) -> bytes:
    return ConstitutionPackageCanonicalizer().canonicalize(package)


def _decode(package: ConstitutionPackage) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(_canon(package).decode("utf-8"))
    return data


# ---------------------------------------------------------------------------
# Basic contract / determinism
# ---------------------------------------------------------------------------


def test_valid_package_canonicalizes_to_bytes() -> None:
    output = _canon(_pkg())
    assert isinstance(output, bytes)
    # Valid UTF-8 JSON.
    assert json.loads(output.decode("utf-8"))["package_id"] == "cpkg:onboarding"


def test_repeated_calls_are_identical() -> None:
    package = _pkg()
    assert _canon(package) == _canon(package)


def test_equivalent_packages_serialize_identically() -> None:
    assert _canon(_pkg()) == _canon(_pkg())


def test_canonicalizer_rejects_non_package() -> None:
    with pytest.raises(ConstitutionPackageCanonicalizationError):
        ConstitutionPackageCanonicalizer().canonicalize("cpkg:onboarding")  # type: ignore[arg-type]


def test_error_carries_structured_detail() -> None:
    with pytest.raises(ConstitutionPackageCanonicalizationError) as excinfo:
        ConstitutionPackageCanonicalizer().canonicalize(42)  # type: ignore[arg-type]
    assert excinfo.value.code == "invalid_package"
    assert excinfo.value.detail.code == "invalid_package"


# ---------------------------------------------------------------------------
# Included fields
# ---------------------------------------------------------------------------


def test_output_includes_all_core_fields() -> None:
    data = _decode(
        _pkg(
            declared_jurisdiction="jur:eu",
            boundaries=[ConstitutionalBoundary(identifier="bnd:eu")],
            constraints=[ConstitutionalConstraint(identifier="cst:region")],
            authority_references=[
                ConstitutionPackageAuthorityReference("auth:0001", "1")
            ],
            attestation_references=[
                ConstitutionPackageAttestationReference("att:0001")
            ],
            trust_policy_references=[
                ConstitutionPackageTrustPolicyReference("trust:0001")
            ],
            signature_references=[
                ConstitutionPackageSignatureReference("sig-0001", "signature")
            ],
            metadata={"label": "onboarding"},
        )
    )
    assert data["package_id"] == "cpkg:onboarding"
    assert data["package_version"] == "1.0.0"
    assert data["declared_purpose"] == "purpose:onboarding"
    assert data["declared_jurisdiction"] == "jur:eu"
    assert data["issuer_reference"]["principal_id"] == "prn:issuer:root"
    assert data["canonicalization"] == "intentics-canonical-json/1"
    assert data["boundaries"][0]["identifier"] == "bnd:eu"
    assert data["constraints"][0]["identifier"] == "cst:region"
    assert data["authority_references"] == [
        {"authority_id": "auth:0001", "authority_version": "1"}
    ]
    assert data["crl_rule_set"] is not None
    assert data["attestation_references"][0]["attestation_id"] == "att:0001"
    assert data["trust_policy_references"][0]["policy_id"] == "trust:0001"
    assert data["signature_references"][0]["signature_id"] == "sig-0001"
    assert data["metadata"] == {"label": "onboarding"}


# ---------------------------------------------------------------------------
# CRL material policy
# ---------------------------------------------------------------------------


def test_embedded_crl_only_serialized_with_null_reference() -> None:
    data = _decode(_pkg(crl_rule_set=CRLRuleSet(), crl_rule_set_reference=None))
    assert data["crl_rule_set"] is not None
    assert data["crl_rule_set_reference"] is None


def test_reference_crl_only_serialized_with_null_embedded() -> None:
    data = _decode(_pkg(crl_rule_set=None, crl_rule_set_reference="ruleset:1"))
    assert data["crl_rule_set"] is None
    assert data["crl_rule_set_reference"] == "ruleset:1"


def test_both_crl_sources_serialized() -> None:
    data = _decode(_pkg(crl_rule_set=CRLRuleSet(), crl_rule_set_reference="ruleset:1"))
    assert data["crl_rule_set"] is not None
    assert data["crl_rule_set_reference"] == "ruleset:1"


def test_embedded_crl_rule_set_uses_package_to_dict_path() -> None:
    # The embedded rule set is serialized through the package's existing stable
    # object-to-dict path ({"rules": [...]}); no separate CRL canonical serializer
    # exists, and the rules are carried as data, never evaluated.
    data = _decode(_pkg(crl_rule_set=CRLRuleSet()))
    assert data["crl_rule_set"] == {"rules": []}


# ---------------------------------------------------------------------------
# Optional / missing field & empty collection policy
# ---------------------------------------------------------------------------


def test_absent_optionals_are_explicit_nulls() -> None:
    data = _decode(_pkg(declared_jurisdiction=None))
    assert "declared_jurisdiction" in data
    assert data["declared_jurisdiction"] is None


def test_empty_collections_serialize_as_empty_arrays_and_object() -> None:
    data = _decode(_pkg())
    assert data["boundaries"] == []
    assert data["constraints"] == []
    assert data["authority_references"] == []
    assert data["attestation_references"] == []
    assert data["trust_policy_references"] == []
    assert data["signature_references"] == []
    assert data["metadata"] == {}


# ---------------------------------------------------------------------------
# Determinism: key ordering, encoding, collection order
# ---------------------------------------------------------------------------


def test_object_keys_are_sorted() -> None:
    text = _canon(_pkg()).decode("utf-8")
    # Top-level keys appear in sorted order (canonical-JSON policy).
    top_keys = list(json.loads(text))
    assert top_keys == sorted(top_keys)
    # canonicalization sorts before package_id in the raw bytes.
    assert text.index('"canonicalization"') < text.index('"package_id"')


def test_metadata_key_ordering_is_deterministic() -> None:
    a = _pkg(metadata={"b": "2", "a": "1", "c": "3"})
    b = _pkg(metadata={"c": "3", "a": "1", "b": "2"})
    # Same metadata content in different insertion order -> identical bytes.
    assert _canon(a) == _canon(b)
    text = _canon(a).decode("utf-8")
    assert text.index('"a"') < text.index('"b"') < text.index('"c"')


def test_declared_collection_order_is_preserved() -> None:
    data = _decode(
        _pkg(
            authority_references=[
                ConstitutionPackageAuthorityReference("auth:b"),
                ConstitutionPackageAuthorityReference("auth:a"),
            ]
        )
    )
    # Declared order preserved (not sorted): b before a.
    assert [ref["authority_id"] for ref in data["authority_references"]] == [
        "auth:b",
        "auth:a",
    ]


def test_string_encoding_is_utf8_not_ascii_escaped() -> None:
    package = _pkg(metadata={"label": "constitución"})
    output = _canon(package)
    assert json.loads(output.decode("utf-8"))["metadata"]["label"] == "constitución"
    # ensure_ascii=False: the accented character is UTF-8 bytes, not \u-escaped.
    assert "constitución".encode() in output
    assert b"\\u" not in output


# ---------------------------------------------------------------------------
# Sensitivity: content changes change the bytes
# ---------------------------------------------------------------------------


def test_changing_package_id_changes_output() -> None:
    assert _canon(_pkg(package_id="cpkg:a")) != _canon(_pkg(package_id="cpkg:b"))


def test_changing_package_version_changes_output() -> None:
    assert _canon(_pkg(package_version="1.0.0")) != _canon(
        _pkg(package_version="2.0.0")
    )


def test_changing_declared_purpose_changes_output() -> None:
    assert _canon(_pkg(declared_purpose="purpose:a")) != _canon(
        _pkg(declared_purpose="purpose:b")
    )


def test_changing_issuer_reference_changes_output() -> None:
    a = _pkg(issuer_reference=ConstitutionPackageIssuerReference("prn:a"))
    b = _pkg(issuer_reference=ConstitutionPackageIssuerReference("prn:b"))
    assert _canon(a) != _canon(b)


def test_changing_boundaries_changes_output() -> None:
    a = _pkg(boundaries=[ConstitutionalBoundary(identifier="bnd:a")])
    b = _pkg(boundaries=[ConstitutionalBoundary(identifier="bnd:b")])
    assert _canon(a) != _canon(b)


def test_changing_constraints_changes_output() -> None:
    a = _pkg(constraints=[ConstitutionalConstraint(identifier="cst:a")])
    b = _pkg(constraints=[ConstitutionalConstraint(identifier="cst:b")])
    assert _canon(a) != _canon(b)


def test_changing_crl_material_changes_output() -> None:
    a = _pkg(crl_rule_set=None, crl_rule_set_reference="ruleset:1")
    b = _pkg(crl_rule_set=None, crl_rule_set_reference="ruleset:2")
    assert _canon(a) != _canon(b)


def test_changing_metadata_changes_output() -> None:
    assert _canon(_pkg(metadata={"k": "1"})) != _canon(_pkg(metadata={"k": "2"}))


# ---------------------------------------------------------------------------
# Purity: no mutation, no resolution/evaluation/verification surface
# ---------------------------------------------------------------------------


def test_canonicalize_does_not_mutate_package() -> None:
    package = _pkg(
        boundaries=[ConstitutionalBoundary(identifier="bnd:eu")],
        metadata={"label": "onboarding"},
    )
    before = package.to_dict()
    _canon(package)
    assert package.to_dict() == before


def test_canonicalizer_has_no_resolution_or_evaluation_surface() -> None:
    canonicalizer = ConstitutionPackageCanonicalizer()
    for attribute in (
        "resolve",
        "evaluate",
        "validate",
        "verify",
        "digest",
        "manifest",
        "sign",
        "load_rule_set",
        "authorize",
    ):
        assert not hasattr(canonicalizer, attribute)


def test_canonicalization_module_imports_no_registry_resolver_or_io() -> None:
    import intentics.runtime._internal.constitution_package_canonicalization as module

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


def test_reference_material_is_serialized_but_not_resolved() -> None:
    # An opaque, unresolvable reference is serialized verbatim as data - never fetched.
    data = _decode(
        _pkg(crl_rule_set=None, crl_rule_set_reference="ruleset:does-not-exist")
    )
    assert data["crl_rule_set_reference"] == "ruleset:does-not-exist"


# ---------------------------------------------------------------------------
# Neighbouring behavior invariance / no digest-manifest-signing exists
# ---------------------------------------------------------------------------


def test_no_package_signing_exists() -> None:
    # The package digest arrives in Sprint 57 and the manifest in Sprint 58; the
    # signer/verifier remain future work and must not have leaked in early.
    import intentics.runtime as runtime

    for forbidden in (
        "ConstitutionPackageSigner",
        "ConstitutionPackageSignatureVerifier",
    ):
        assert forbidden not in runtime.__all__
        assert not hasattr(runtime, forbidden)


def test_only_intended_sprint56_symbols_exposed() -> None:
    import intentics.runtime as runtime

    symbols = {
        name for name in runtime.__all__ if "ConstitutionPackageCanonicaliz" in name
    }
    assert symbols == {
        "ConstitutionPackageCanonicalizer",
        "ConstitutionPackageCanonicalizationError",
    }


def test_neighbouring_behavior_unchanged() -> None:
    from intentics.runtime import (
        AttestationTrustStatus,
        ConstitutionPackageQuery,
        ConstitutionPackageQueryEngine,
        ConstitutionPackageRegistry,
        ConstitutionPackageValidationInput,
        DirectConstitutionPackageValidator,
        TrustResultStatus,
    )

    assert AttestationTrustStatus is TrustResultStatus

    package = _pkg()
    registry = ConstitutionPackageRegistry([package])
    engine = ConstitutionPackageQueryEngine(registry)
    assert len(engine.run(ConstitutionPackageQuery())) == 1

    result = DirectConstitutionPackageValidator().validate(
        ConstitutionPackageValidationInput(
            validation_id="val:0001",
            trace_id="trace:0001",
            constitution_package=package,
            declared_purpose="purpose:onboarding",
        )
    )
    assert result.package_id == "cpkg:onboarding"
