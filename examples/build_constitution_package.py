"""Build a constitution package (RFC-0008 object model).

This example is a *consumer* of the Runtime: it constructs descriptive
``ConstitutionPackage`` objects through the public API and inspects them. It evaluates
nothing, resolves no reference, validates no authority, evaluates no CRL rules,
verifies no signature, and makes no decision - a package is a carrier of constitutional
material, and its existence is not validity, trust, authority, or authorization.
"""

from __future__ import annotations

from intentics.runtime import (
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionPackage,
    ConstitutionPackageAttestationReference,
    ConstitutionPackageAuthorityReference,
    ConstitutionPackageCanonicalizer,
    ConstitutionPackageIssuerReference,
    ConstitutionPackageQuery,
    ConstitutionPackageQueryEngine,
    ConstitutionPackageRegistry,
    ConstitutionPackageSignatureReference,
    ConstitutionPackageTrustPolicyReference,
    ConstitutionPackageValidationInput,
    CRLRuleSet,
    DirectConstitutionPackageValidator,
)


def main() -> None:
    # A self-contained, evaluation-capable package embeds its CRL rule set inline. An
    # empty embedded rule set is explicit "no rules" (never an omission). Building the
    # package evaluates nothing and runs no rule.
    package = ConstitutionPackage(
        package_id="cpkg:onboarding",
        package_version="1.0.0",
        declared_purpose="purpose:onboarding",
        declared_jurisdiction="jur:eu",
        # The issuer is referenced, never embedded: a claim, not proof. Nothing is
        # resolved, no signature is verified, and no authority status is computed.
        issuer_reference=ConstitutionPackageIssuerReference(
            principal_id="prn:issuer:root", key_reference="key:root:2026-01"
        ),
        # A canonicalization policy id is named descriptively - no canonical bytes are
        # produced and no digest/manifest/signature is created here.
        canonicalization="intentics-canonical-json/1",
        # Boundaries and constraints are carried explicitly (RFC-0003 object-model
        # types), but never enforced or evaluated by this model.
        boundaries=[ConstitutionalBoundary(identifier="bnd:eu")],
        constraints=[ConstitutionalConstraint(identifier="cst:region")],
        # Authority is referenced, never embedded: the full AuthorityRecord is not
        # carried, nothing is resolved, and no authority status is computed.
        authority_references=[
            ConstitutionPackageAuthorityReference(
                authority_id="auth:root:0001", authority_version="1"
            )
        ],
        # Attestation and trust-policy material are references only - not validated,
        # not evaluated.
        attestation_references=[
            ConstitutionPackageAttestationReference(attestation_id="att:0001")
        ],
        trust_policy_references=[
            ConstitutionPackageTrustPolicyReference(policy_id="trust:0001")
        ],
        # Signatures are detached: the package references them; it carries no payload
        # and verifies nothing. A referenced signature is not verification.
        signature_references=[
            ConstitutionPackageSignatureReference(
                signature_id="sig-pkg-0001", signature_type="signature"
            )
        ],
        crl_rule_set=CRLRuleSet(),
        metadata={"label": "Onboarding Constitution"},
    )
    print("package identity:", package.identity)
    print("declared purpose:", package.declared_purpose)
    print("authority references:", [r.to_dict() for r in package.authority_references])
    print("embedded rule set present:", package.crl_rule_set is not None)

    # A carrier-only package names its rules by opaque reference instead of embedding
    # them. It is structurally valid but the core resolves the reference by no means -
    # no network, filesystem, or registry lookup - so it is not evaluation-capable.
    carrier_only = ConstitutionPackage(
        package_id="cpkg:shared",
        package_version="2.0.0",
        declared_purpose="purpose:onboarding",
        issuer_reference=ConstitutionPackageIssuerReference("prn:issuer:root"),
        canonicalization="intentics-canonical-json/1",
        boundaries=(),
        constraints=(),
        crl_rule_set_reference="ruleset:shared:1",
    )
    print("carrier-only identity:", carrier_only.identity)
    print(
        "rule-set reference (opaque, unresolved):", carrier_only.crl_rule_set_reference
    )

    # Store packages in a registry - infrastructural storage only. The registry holds,
    # deduplicates, retrieves, and lists packages by (package_id, package_version);
    # it evaluates nothing, resolves no reference, and verifies no signature. Storing a
    # package is not evaluating it, and package existence is not package validity.
    registry = ConstitutionPackageRegistry()
    registry.add(package)
    registry.add(carrier_only)
    print("registry identities:", registry.identities())
    print("contains onboarding package:", registry.contains("cpkg:onboarding", "1.0.0"))
    # Retrieving a package returns the exact stored object - storing it made nothing
    # valid, trusted, authoritative, or authorized.
    print("retrieved identity:", registry.get("cpkg:onboarding", "1.0.0").identity)

    # Query for candidate packages - deterministic candidate selection only. Filters
    # match explicit fields by literal equality / membership (references by their stable
    # identifier); combined filters use AND; results preserve source order. Querying
    # resolves no reference, loads/evaluates no CRL material, verifies no signature, and
    # infers no validity/trust/authority - every result is a candidate only.
    engine = ConstitutionPackageQueryEngine(registry)
    embedded = engine.run(ConstitutionPackageQuery(has_embedded_crl_rule_set=True))
    print("packages with an embedded CRL rule set:", [p.identity for p in embedded])
    by_authority = engine.run(
        ConstitutionPackageQuery(authority_reference="auth:root:0001")
    )
    print("packages referencing auth:root:0001:", [p.identity for p in by_authority])

    # Assemble a closed package-validation input for a *future* validator - the only
    # thing that validator is meant to read. Building it validates nothing: the package
    # and any admitted supporting material are carried verbatim, no expected-field
    # consistency is checked, no reference is resolved, and no clock is consulted.
    validation_input = ConstitutionPackageValidationInput(
        validation_id="cpkg-val:0001",
        trace_id="trace:onboarding:0001",
        constitution_package=package,
        declared_purpose="purpose:onboarding",
        expected_package_id="cpkg:onboarding",
        expected_package_version="1.0.0",
        expected_issuer_reference="prn:issuer:root",
    )
    print("validation input id:", validation_input.validation_id)
    print(
        "carries package (unvalidated):",
        validation_input.constitution_package.identity,
    )

    # Run the direct package validator over the closed input - it maps admitted material
    # into per-axis result outcomes. It reads no registry, resolves no reference,
    # evaluates no CRL rule, verifies no signature, and makes no decision; each axis
    # means only itself (structural valid is not trust/authority/authorization).
    validation_result = DirectConstitutionPackageValidator().validate(validation_input)
    print("structural status:", validation_result.structural_status.value)
    print("crl material status:", validation_result.crl_material_status)
    print(
        "issuer authority status (no result admitted -> indeterminate):",
        validation_result.issuer_authority_status,
    )
    print("satisfied requirements:", list(validation_result.satisfied_requirements))

    # Canonically serialize the package - the deterministic substrate a future digest /
    # manifest / signature module will consume. Same content -> same bytes; nothing is
    # digested, signed, verified, resolved, or evaluated here.
    canonicalizer = ConstitutionPackageCanonicalizer()
    canonical_bytes = canonicalizer.canonicalize(package)
    print("canonical byte length:", len(canonical_bytes))
    print(
        "canonical is deterministic:",
        canonical_bytes == canonicalizer.canonicalize(package),
    )


if __name__ == "__main__":
    main()
