"""Tests for the constitution package registry (Sprint 50).

These tests pin the *infrastructural storage* contract: a `ConstitutionPackageRegistry`
holds, deduplicates, retrieves, and lists `ConstitutionPackage` objects by
`(package_id, package_version)` identity - and **evaluates, resolves, and verifies
nothing**. Storing a package is not evaluating it; package existence is not package
validity, trust, authority, or authorization.

Everything is imported through the public Runtime API, exactly as an application would.
"""

from __future__ import annotations

import pytest

from intentics.runtime import (
    ConstitutionPackage,
    ConstitutionPackageAuthorityReference,
    ConstitutionPackageIssuerReference,
    ConstitutionPackageNotFoundError,
    ConstitutionPackageRegistry,
    ConstitutionPackageRegistryError,
    ConstitutionPackageSignatureReference,
    CRLRuleSet,
    DuplicateConstitutionPackageError,
)


def _pkg(
    package_id: str = "cpkg:onboarding",
    package_version: str = "1.0.0",
    **overrides: object,
) -> ConstitutionPackage:
    fields: dict[str, object] = {
        "package_id": package_id,
        "package_version": package_version,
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
# Add / retrieve / list / contains
# ---------------------------------------------------------------------------


def test_add_and_get_single_package() -> None:
    registry = ConstitutionPackageRegistry()
    package = _pkg()
    registry.add(package)
    assert registry.get("cpkg:onboarding", "1.0.0") is package


def test_add_multiple_via_constructor_and_add_all() -> None:
    packages = [_pkg(package_version="1.0.0"), _pkg(package_version="2.0.0")]
    registry = ConstitutionPackageRegistry(packages)
    assert len(registry) == 2
    registry.add_all([_pkg(package_id="cpkg:other")])
    assert len(registry) == 3


def test_packages_lists_all_in_insertion_order() -> None:
    a = _pkg(package_id="cpkg:a")
    b = _pkg(package_id="cpkg:b")
    c = _pkg(package_id="cpkg:c")
    registry = ConstitutionPackageRegistry([b, a, c])  # deliberately unsorted
    assert registry.packages() == (b, a, c)
    assert list(registry) == [b, a, c]


def test_identities_in_insertion_order() -> None:
    registry = ConstitutionPackageRegistry(
        [_pkg(package_version="2.0.0"), _pkg(package_version="1.0.0")]
    )
    assert registry.identities() == (
        ("cpkg:onboarding", "2.0.0"),
        ("cpkg:onboarding", "1.0.0"),
    )


def test_contains_and_dunder_contains() -> None:
    registry = ConstitutionPackageRegistry([_pkg()])
    assert registry.contains("cpkg:onboarding", "1.0.0") is True
    assert registry.contains("cpkg:onboarding", "9.9.9") is False
    assert ("cpkg:onboarding", "1.0.0") in registry
    assert ("cpkg:onboarding", "9.9.9") not in registry
    assert "not-a-tuple" not in registry


# ---------------------------------------------------------------------------
# Identity: package_id + package_version
# ---------------------------------------------------------------------------


def test_identity_is_package_id_and_version() -> None:
    registry = ConstitutionPackageRegistry(
        [_pkg(package_version="1.0.0"), _pkg(package_version="2.0.0")]
    )
    # Same package_id, different versions coexist and are distinguishable.
    assert len(registry) == 2
    assert registry.get("cpkg:onboarding", "1.0.0").package_version == "1.0.0"
    assert registry.get("cpkg:onboarding", "2.0.0").package_version == "2.0.0"


# ---------------------------------------------------------------------------
# Duplicate / missing / invalid errors
# ---------------------------------------------------------------------------


def test_duplicate_identity_fails_clearly() -> None:
    registry = ConstitutionPackageRegistry([_pkg()])
    with pytest.raises(DuplicateConstitutionPackageError) as excinfo:
        registry.add(_pkg())
    assert excinfo.value.package_id == "cpkg:onboarding"
    assert excinfo.value.package_version == "1.0.0"
    assert isinstance(excinfo.value, ConstitutionPackageRegistryError)


def test_missing_lookup_fails_clearly() -> None:
    registry = ConstitutionPackageRegistry()
    with pytest.raises(ConstitutionPackageNotFoundError) as excinfo:
        registry.get("cpkg:absent", "1.0.0")
    assert excinfo.value.package_id == "cpkg:absent"
    assert isinstance(excinfo.value, ConstitutionPackageRegistryError)


def test_adding_invalid_package_fails_clearly() -> None:
    registry = ConstitutionPackageRegistry()
    with pytest.raises(TypeError):
        registry.add("not-a-package")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        ConstitutionPackageRegistry(["not-a-package"])  # type: ignore[list-item]


@pytest.mark.parametrize(
    ("package_id", "package_version"),
    [(123, "1.0.0"), ("cpkg:x", 1), (None, "1.0.0"), ("cpkg:x", None)],
)
def test_invalid_lookup_identity_fails_clearly(
    package_id: object, package_version: object
) -> None:
    registry = ConstitutionPackageRegistry([_pkg()])
    with pytest.raises(TypeError):
        registry.get(package_id, package_version)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        registry.contains(package_id, package_version)  # type: ignore[arg-type]


def test_partial_add_all_is_not_transactional() -> None:
    registry = ConstitutionPackageRegistry()
    with pytest.raises(DuplicateConstitutionPackageError):
        registry.add_all([_pkg(package_id="cpkg:a"), _pkg(package_id="cpkg:a")])
    # The first package was already added before the duplicate raised.
    assert registry.contains("cpkg:a", "1.0.0")
    assert len(registry) == 1


# ---------------------------------------------------------------------------
# Descriptive only: stores verbatim, resolves/evaluates/verifies nothing
# ---------------------------------------------------------------------------


def test_registry_stores_package_verbatim() -> None:
    package = _pkg(
        authority_references=[ConstitutionPackageAuthorityReference("auth:0001")],
        signature_references=[ConstitutionPackageSignatureReference("sig-0001")],
        crl_rule_set=None,
        crl_rule_set_reference="ruleset:shared:1",
    )
    registry = ConstitutionPackageRegistry([package])
    stored = registry.get("cpkg:onboarding", "1.0.0")
    # Same object, unmodified - nothing was resolved, evaluated, or verified.
    assert stored is package
    assert stored.crl_rule_set_reference == "ruleset:shared:1"
    assert stored.authority_references[0].authority_id == "auth:0001"


def test_registry_has_no_evaluation_resolution_or_verification_surface() -> None:
    registry = ConstitutionPackageRegistry([_pkg()])
    for attribute in (
        "evaluate",
        "validate",
        "resolve",
        "resolve_reference",
        "load",
        "load_rule_set",
        "verify",
        "verify_signature",
        "canonicalize",
        "digest",
        "manifest",
        "sign",
        "authorize",
        "allow",
        "deny",
        "enforce",
        "escalate",
        "decide",
    ):
        assert not hasattr(registry, attribute)


def test_registry_module_accesses_no_network_filesystem_clock_or_evaluators() -> None:
    import intentics.runtime._internal.constitution_package_registry as module

    for forbidden in (
        "datetime",
        "socket",
        "urllib",
        "requests",
        "Path",
        "os",
        "CRLRuleSetEvaluator",
        "DirectAttestationValidator",
        "DirectTrustPolicyEvaluator",
        "AuthorityRecordRegistry",
    ):
        assert forbidden not in vars(module)


def test_registry_does_not_evaluate_or_resolve_stored_material() -> None:
    # A stored package with an opaque rule-set reference and references is untouched:
    # the reference is not loaded/resolved and the embedded set is never run.
    embedded = _pkg(package_id="cpkg:embedded")
    referenced = _pkg(
        package_id="cpkg:referenced",
        crl_rule_set=None,
        crl_rule_set_reference="ruleset:shared:1",
    )
    registry = ConstitutionPackageRegistry([embedded, referenced])
    assert registry.get("cpkg:embedded", "1.0.0").crl_rule_set is embedded.crl_rule_set
    assert (
        registry.get("cpkg:referenced", "1.0.0").crl_rule_set_reference
        == "ruleset:shared:1"
    )


# ---------------------------------------------------------------------------
# Existence is not validity / trust / authority / authorization
# ---------------------------------------------------------------------------


def test_package_existence_is_not_validity_trust_authority_authorization() -> None:
    registry = ConstitutionPackageRegistry([_pkg()])
    assert registry.contains("cpkg:onboarding", "1.0.0") is True
    # The registry exposes no validity/trust/authority/authorization surface.
    for attribute in (
        "is_valid",
        "is_trusted",
        "is_authoritative",
        "is_authorized",
        "trust_status",
        "authority_status",
    ):
        assert not hasattr(registry, attribute)


# ---------------------------------------------------------------------------
# No package machinery; public API surface
# ---------------------------------------------------------------------------


def test_no_package_machinery_beyond_registry_exists() -> None:
    import intentics.runtime as runtime

    # (The constitution package *query* arrives in Sprint 52, the *canonicalizer* in
    # Sprint 56, the *digest* in Sprint 57, and the *manifest* in Sprint 58; no
    # evaluator/signature-verifier machinery exists yet.)
    for forbidden in (
        "ConstitutionPackageEvaluator",
        "DirectConstitutionPackageEvaluator",
        "ConstitutionPackageSignatureVerifier",
    ):
        assert forbidden not in runtime.__all__
        assert not hasattr(runtime, forbidden)


def test_public_api_exposes_only_intended_registry_symbols() -> None:
    import intentics.runtime as runtime

    registry_symbols = {
        name
        for name in runtime.__all__
        if "ConstitutionPackage" in name and ("Registry" in name or "NotFound" in name)
    } | {
        name for name in runtime.__all__ if name == "DuplicateConstitutionPackageError"
    }
    assert registry_symbols == {
        "ConstitutionPackageRegistry",
        "ConstitutionPackageRegistryError",
        "ConstitutionPackageNotFoundError",
        "DuplicateConstitutionPackageError",
    }


# ---------------------------------------------------------------------------
# Neighbouring behavior invariance
# ---------------------------------------------------------------------------


def test_neighbouring_behavior_unchanged() -> None:
    from intentics.runtime import (
        Attestation,
        AttestationClaimType,
        AttestationLifecycleStatus,
        AttestationPrincipalReference,
        AttestationStructuralStatus,
        AttestationSubjectReference,
        AttestationSubjectType,
        AttestationTrustStatus,
        AttestationValidationInput,
        AttestationValidationResult,
        AuthorityStatus,
        DirectAttestationValidator,
        DirectTrustPolicyEvaluator,
        TrustEvaluationInput,
        TrustPolicy,
        TrustResultStatus,
    )

    assert AttestationTrustStatus is TrustResultStatus

    attestation = Attestation(
        attestation_id="att:0001",
        attestation_version="1",
        attestor_reference=AttestationPrincipalReference(principal_id="prn:a"),
        subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        subject_reference=AttestationSubjectReference(reference_id="auth:root:0001"),
        claim_type=AttestationClaimType.ISSUED_BY,
        claim_value="prn:issuer:root",
        claim_scope="scope:manifest",
        declared_purpose="purpose:onboarding",
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
    )
    validation = DirectAttestationValidator().validate(
        AttestationValidationInput(
            validation_id="val:0001",
            trace_id="trace:0001",
            attestation=attestation,
            declared_purpose="purpose:onboarding",
        )
    )
    assert validation.trust_status is TrustResultStatus.INDETERMINATE

    policy = TrustPolicy(
        policy_id="trust:0001",
        policy_version="1",
        declared_purpose="purpose:onboarding",
        trusted_issuers=["prn:i"],
    )
    result = DirectTrustPolicyEvaluator().evaluate(
        TrustEvaluationInput(
            evaluation_id="eval:0001",
            trace_id="trace:0001",
            trust_policy=policy,
            attestation_validation_result=AttestationValidationResult(
                validation_id="val:0001",
                trace_id="trace:0001",
                attestation_id="att:0001",
                attestation_version="1",
                structural_status=AttestationStructuralStatus.VALID,
                lifecycle_status=AttestationLifecycleStatus.ACTIVE,
                attestor_authority_status=AuthorityStatus.ACTIVE,
                trust_status=TrustResultStatus.INDETERMINATE,
            ),
            declared_purpose="purpose:onboarding",
            issuer_reference="prn:i",
        )
    )
    assert result.trust_status is TrustResultStatus.TRUSTED
