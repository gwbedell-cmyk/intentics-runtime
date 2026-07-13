"""Tests for the RFC-0008 constitution package object model (Sprint 49).

These tests pin the *descriptive carrier* contract: a `ConstitutionPackage` bundles a
stable identity, a declared purpose/jurisdiction, opaque references to
authority/attestation/trust-policy material, at least one CRL material source (an
embedded rule set and/or an opaque reference), detached signature references, and
metadata - and **evaluates, resolves, and verifies nothing**. Package existence is not
package validity, trust, authority, or authorization.

Everything is imported through the public Runtime API, exactly as an application would.
"""

from __future__ import annotations

import pytest

from intentics.runtime import (
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionPackage,
    ConstitutionPackageAttestationReference,
    ConstitutionPackageAuthorityReference,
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


# ---------------------------------------------------------------------------
# Construction: the two valid CRL material forms
# ---------------------------------------------------------------------------


def test_valid_package_with_embedded_crl_rule_set() -> None:
    package = _pkg(crl_rule_set=CRLRuleSet())
    assert isinstance(package, ConstitutionPackage)
    assert isinstance(package.crl_rule_set, CRLRuleSet)
    assert package.crl_rule_set_reference is None


def test_valid_package_with_crl_rule_set_reference() -> None:
    package = _pkg(crl_rule_set=None, crl_rule_set_reference="ruleset:shared:1")
    assert package.crl_rule_set is None
    assert package.crl_rule_set_reference == "ruleset:shared:1"


def test_full_package_constructs_and_serializes() -> None:
    package = _pkg(
        declared_jurisdiction="jur:eu",
        authority_references=[
            ConstitutionPackageAuthorityReference("auth:root:0001", "1")
        ],
        attestation_references=[
            ConstitutionPackageAttestationReference("att:0001", "1")
        ],
        trust_policy_references=[
            ConstitutionPackageTrustPolicyReference("trust:0001", "1")
        ],
        signature_references=[
            ConstitutionPackageSignatureReference("sig-pkg-0001", "signature")
        ],
        metadata={"label": "onboarding"},
    )
    data = package.to_dict()
    assert data["package_id"] == "cpkg:onboarding"
    assert data["declared_jurisdiction"] == "jur:eu"
    assert data["authority_references"] == [
        {"authority_id": "auth:root:0001", "authority_version": "1"}
    ]
    assert data["crl_rule_set"] == {"rules": []}
    assert data["signature_references"] == [
        {"signature_id": "sig-pkg-0001", "signature_type": "signature"}
    ]
    assert data["metadata"] == {"label": "onboarding"}


# ---------------------------------------------------------------------------
# Required scalar fields
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("field", ["package_id", "package_version", "declared_purpose"])
def test_required_scalar_missing_fails(field: str) -> None:
    with pytest.raises((TypeError, ValueError)):
        _pkg(**{field: ""})
    with pytest.raises((TypeError, ValueError)):
        _pkg(**{field: None})


def test_declared_jurisdiction_valid_if_present() -> None:
    assert _pkg(declared_jurisdiction="jur:eu").declared_jurisdiction == "jur:eu"
    assert _pkg(declared_jurisdiction=None).declared_jurisdiction is None
    with pytest.raises((TypeError, ValueError)):
        _pkg(declared_jurisdiction="")


# ---------------------------------------------------------------------------
# RFC-0008 §8 required fields (Sprint 51 alignment)
# ---------------------------------------------------------------------------


def test_issuer_reference_required_and_structurally_validated() -> None:
    package = _pkg(
        issuer_reference=ConstitutionPackageIssuerReference(
            "prn:issuer:root", key_reference="key:root:2026-01"
        )
    )
    assert package.issuer_reference.principal_id == "prn:issuer:root"
    assert package.issuer_reference.key_reference == "key:root:2026-01"
    assert package.to_dict()["issuer_reference"] == {
        "principal_id": "prn:issuer:root",
        "key_reference": "key:root:2026-01",
    }
    # Required: a wrong-typed / missing issuer_reference fails clearly.
    with pytest.raises(TypeError):
        _pkg(issuer_reference="prn:issuer:root")
    with pytest.raises((TypeError, ValueError)):
        ConstitutionPackageIssuerReference("")


def test_issuer_reference_is_reference_only_and_unresolved() -> None:
    reference = ConstitutionPackageIssuerReference("prn:issuer:root")
    # A claim, not proof: no embedding, resolution, verification, or authority status.
    for attribute in (
        "resolve",
        "verify",
        "authority_record",
        "authority_status",
        "is_authoritative",
        "key",
    ):
        assert not hasattr(reference, attribute)


def test_canonicalization_required_and_descriptive_only() -> None:
    package = _pkg(canonicalization="intentics-canonical-json/1")
    assert package.canonicalization == "intentics-canonical-json/1"
    assert package.to_dict()["canonicalization"] == "intentics-canonical-json/1"
    with pytest.raises((TypeError, ValueError)):
        _pkg(canonicalization="")
    with pytest.raises((TypeError, ValueError)):
        _pkg(canonicalization=None)
    # Naming a policy is not performing it: no canonical bytes / digest / manifest.
    for attribute in ("canonicalize", "canonical_bytes", "digest", "manifest", "sign"):
        assert not hasattr(package, attribute)


def test_boundaries_required_and_descriptive_only() -> None:
    boundary = ConstitutionalBoundary(identifier="bnd:eu")
    package = _pkg(boundaries=[boundary])
    assert package.boundaries == (boundary,)
    assert package.to_dict()["boundaries"] == [boundary.to_dict()]
    # Required but MAY be empty (must still be supplied explicitly).
    assert _pkg(boundaries=()).boundaries == ()
    with pytest.raises(TypeError):
        _pkg(boundaries=["bnd:eu"])  # not ConstitutionalBoundary objects
    # Descriptive only: carried, not enforced.
    for attribute in ("enforce", "enforce_boundaries", "evaluate", "check"):
        assert not hasattr(package, attribute)


def test_constraints_required_and_descriptive_only() -> None:
    constraint = ConstitutionalConstraint(identifier="cst:region")
    package = _pkg(constraints=[constraint])
    assert package.constraints == (constraint,)
    assert package.to_dict()["constraints"] == [constraint.to_dict()]
    assert _pkg(constraints=()).constraints == ()
    with pytest.raises(TypeError):
        _pkg(constraints=["cst:region"])  # not ConstitutionalConstraint objects
    # Descriptive only: carried, not evaluated; no CRL evaluation is invoked.
    for attribute in ("evaluate", "evaluate_constraints", "run", "check"):
        assert not hasattr(package, attribute)


def test_new_required_fields_must_be_supplied() -> None:
    # Each of the four RFC-0008 §8 required fields is mandatory (no implicit default).
    base: dict[str, object] = {
        "package_id": "cpkg:x",
        "package_version": "1.0.0",
        "declared_purpose": "purpose:onboarding",
        "issuer_reference": ConstitutionPackageIssuerReference("prn:i"),
        "canonicalization": "intentics-canonical-json/1",
        "boundaries": (),
        "constraints": (),
        "crl_rule_set": CRLRuleSet(),
    }
    for missing in (
        "issuer_reference",
        "canonicalization",
        "boundaries",
        "constraints",
    ):
        fields = {k: v for k, v in base.items() if k != missing}
        with pytest.raises(TypeError):
            ConstitutionPackage(**fields)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Reference collections: validated if present
# ---------------------------------------------------------------------------


def test_authority_references_validated() -> None:
    package = _pkg(
        authority_references=[ConstitutionPackageAuthorityReference("auth:0001")]
    )
    assert package.authority_references[0].authority_id == "auth:0001"
    assert package.authority_references[0].authority_version is None
    with pytest.raises(TypeError):
        _pkg(authority_references=["auth:0001"])


def test_attestation_references_validated() -> None:
    package = _pkg(
        attestation_references=[ConstitutionPackageAttestationReference("att:0001")]
    )
    assert package.attestation_references[0].attestation_id == "att:0001"
    with pytest.raises(TypeError):
        _pkg(attestation_references=["att:0001"])


def test_trust_policy_references_validated() -> None:
    package = _pkg(
        trust_policy_references=[ConstitutionPackageTrustPolicyReference("trust:0001")]
    )
    assert package.trust_policy_references[0].policy_id == "trust:0001"
    with pytest.raises(TypeError):
        _pkg(trust_policy_references=["trust:0001"])


def test_signature_references_validated() -> None:
    package = _pkg(
        signature_references=[ConstitutionPackageSignatureReference("sig-0001")]
    )
    assert package.signature_references[0].signature_id == "sig-0001"
    with pytest.raises(TypeError):
        _pkg(signature_references=["sig-0001"])


def test_reference_collections_default_to_empty() -> None:
    package = _pkg()
    assert package.authority_references == ()
    assert package.attestation_references == ()
    assert package.trust_policy_references == ()
    assert package.signature_references == ()


def test_metadata_validated() -> None:
    assert _pkg(metadata={"k": "v"}).metadata == {"k": "v"}
    with pytest.raises((TypeError, ValueError)):
        _pkg(metadata={"k": 1})


def test_malformed_reference_fails_clearly() -> None:
    with pytest.raises((TypeError, ValueError)):
        ConstitutionPackageAuthorityReference("")
    with pytest.raises((TypeError, ValueError)):
        ConstitutionPackageSignatureReference("sig", "")  # empty type


# ---------------------------------------------------------------------------
# Identity
# ---------------------------------------------------------------------------


def test_identity_is_package_id_and_version() -> None:
    assert _pkg().identity == ("cpkg:onboarding", "1.0.0")


# ---------------------------------------------------------------------------
# CRL material rule: at least one source (RFC-0008 §13/PV-3)
# ---------------------------------------------------------------------------


def test_embedded_only_crl_source_ok() -> None:
    assert _pkg(crl_rule_set=CRLRuleSet(), crl_rule_set_reference=None) is not None


def test_both_crl_sources_present_is_valid() -> None:
    # RFC-0008 §13: both may coexist - the embedded set is authoritative for
    # evaluation and the reference is metadata/provenance only.
    embedded = CRLRuleSet()
    package = _pkg(crl_rule_set=embedded, crl_rule_set_reference="ruleset:1")
    # Both preserved verbatim.
    assert package.crl_rule_set is embedded
    assert package.crl_rule_set_reference == "ruleset:1"
    # The reference is an opaque string - not resolved; the embedded set is data - not
    # evaluated. The package exposes no resolution/evaluation surface for either.
    assert isinstance(package.crl_rule_set_reference, str)
    for attribute in ("resolve", "evaluate", "load", "load_rule_set"):
        assert not hasattr(package, attribute)


def test_neither_crl_source_present_fails() -> None:
    with pytest.raises(ValueError):
        _pkg(crl_rule_set=None, crl_rule_set_reference=None)


def test_crl_rule_set_reference_must_be_non_empty() -> None:
    with pytest.raises((TypeError, ValueError)):
        _pkg(crl_rule_set=None, crl_rule_set_reference="")


def test_crl_rule_set_must_be_a_rule_set() -> None:
    with pytest.raises(TypeError):
        _pkg(crl_rule_set="rules")


# ---------------------------------------------------------------------------
# References are opaque and resolve nothing
# ---------------------------------------------------------------------------


def test_references_are_opaque_and_unresolved() -> None:
    package = _pkg(
        crl_rule_set=None,
        crl_rule_set_reference="ruleset:shared:1",
        authority_references=[ConstitutionPackageAuthorityReference("auth:0001")],
        attestation_references=[ConstitutionPackageAttestationReference("att:0001")],
        trust_policy_references=[ConstitutionPackageTrustPolicyReference("trust:0001")],
        signature_references=[ConstitutionPackageSignatureReference("sig-0001")],
    )
    # crl_rule_set_reference is just an opaque string - nothing is dereferenced.
    assert isinstance(package.crl_rule_set_reference, str)
    # No reference object or the package resolves/dereferences/fetches anything.
    for obj in (
        package,
        package.authority_references[0],
        package.attestation_references[0],
        package.trust_policy_references[0],
        package.signature_references[0],
    ):
        for method in ("resolve", "dereference", "fetch", "load", "lookup"):
            assert not hasattr(obj, method)


def test_signature_reference_is_detached_and_not_verification() -> None:
    reference = ConstitutionPackageSignatureReference("sig-pkg-0001", "signature")
    # Detached: an opaque locator, carrying no cryptographic payload.
    assert reference.to_dict() == {
        "signature_id": "sig-pkg-0001",
        "signature_type": "signature",
    }
    for attribute in ("verify", "verified", "signature_bytes", "payload", "key"):
        assert not hasattr(reference, attribute)


# ---------------------------------------------------------------------------
# Existence is not validity / trust / authority / authorization
# ---------------------------------------------------------------------------


def test_package_existence_is_not_validity_trust_authority_or_authorization() -> None:
    package = _pkg(
        authority_references=[ConstitutionPackageAuthorityReference("auth:0001")],
        signature_references=[ConstitutionPackageSignatureReference("sig-0001")],
    )
    data = package.to_dict()
    for forbidden in (
        "valid",
        "validity",
        "trusted",
        "trust_status",
        "authoritative",
        "authority_status",
        "authorized",
        "authorization",
        "allow",
        "deny",
        "decision",
        "verified",
        "evaluated",
    ):
        assert forbidden not in data
    for attribute in (
        "validate",
        "evaluate",
        "resolve",
        "verify",
        "authorize",
        "allow",
        "deny",
        "enforce",
        "escalate",
        "canonicalize",
        "digest",
        "manifest",
        "sign",
    ):
        assert not hasattr(package, attribute)


def test_package_does_not_access_registry_network_filesystem_or_clock() -> None:
    import intentics.runtime._internal.constitution_package as module

    for forbidden in (
        "datetime",
        "socket",
        "urllib",
        "requests",
        "Path",
        "os",
        "AuthorityRecordRegistry",
        "AttestationRegistry",
        "TrustPolicyRegistry",
        "CRLRuleSetEvaluator",
    ):
        assert forbidden not in vars(module)


# ---------------------------------------------------------------------------
# No package evaluator / registry / query / canonicalizer / manifest / verifier
# ---------------------------------------------------------------------------


def test_no_package_machinery_exists_in_public_api() -> None:
    import intentics.runtime as runtime

    # Note: the constitution package *registry* arrives in Sprint 50, the *query* in
    # Sprint 52, the *canonicalizer* in Sprint 56, the *digest* in Sprint 57, and the
    # *manifest* in Sprint 58; the object model still exposes no
    # evaluator/signature-verifier machinery.
    for forbidden in (
        "ConstitutionPackageEvaluator",
        "DirectConstitutionPackageEvaluator",
        "ConstitutionPackageSignatureVerifier",
    ):
        assert forbidden not in runtime.__all__
        assert not hasattr(runtime, forbidden)


def test_public_api_exposes_only_intended_package_symbols() -> None:
    import intentics.runtime as runtime

    # The object-model surface, excluding the Sprint 50 registry, Sprint 52 query,
    # Sprint 56 canonicalizer, Sprint 57 digest, and Sprint 58 manifest symbols.
    package_symbols = {
        name
        for name in runtime.__all__
        if "ConstitutionPackage" in name
        and "Registry" not in name
        and "Query" not in name
        and "Validation" not in name
        and "Canonicaliz" not in name
        and "Digest" not in name
        and "Manifest" not in name
        and "Integrity" not in name
        and "NotFound" not in name
        and not name.startswith("Duplicate")
        and not name.startswith("Direct")
    }
    assert package_symbols == {
        "ConstitutionPackage",
        "ConstitutionPackageIssuerReference",
        "ConstitutionPackageAuthorityReference",
        "ConstitutionPackageAttestationReference",
        "ConstitutionPackageTrustPolicyReference",
        "ConstitutionPackageSignatureReference",
    }


# ---------------------------------------------------------------------------
# Neighbouring behavior invariance
# ---------------------------------------------------------------------------


def test_neighbouring_behavior_unchanged() -> None:
    from datetime import datetime, timezone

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

    # TrustResultStatus unification remains intact.
    assert AttestationTrustStatus is TrustResultStatus

    # DirectAttestationValidator behavior unchanged: trust axis indeterminate.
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

    # DirectTrustPolicyEvaluator behavior unchanged: matched grant -> trusted.
    _ = datetime(2026, 7, 8, tzinfo=timezone.utc)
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
