"""Tests for the constitution package query mechanism (Sprint 52).

These tests pin the *deterministic candidate selection* contract: a
`ConstitutionPackageQuery` filters `ConstitutionPackage` objects by explicit fields
(scalar equality, issuer identity, collection membership on a stable identity sub-field,
and CRL-material presence), combined with AND, preserving source order - and
**evaluates, resolves, and verifies nothing**. A returned package is a candidate only;
querying is not package validation.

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
    ConstitutionPackageQuery,
    ConstitutionPackageQueryEngine,
    ConstitutionPackageRegistry,
    ConstitutionPackageSignatureReference,
    ConstitutionPackageTrustPolicyReference,
    CRLRuleSet,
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


def _run(
    packages: list[ConstitutionPackage], **query_fields: object
) -> tuple[ConstitutionPackage, ...]:
    engine = ConstitutionPackageQueryEngine(packages)
    return engine.run(ConstitutionPackageQuery(**query_fields))  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Scalar filters
# ---------------------------------------------------------------------------


def test_query_by_package_id() -> None:
    a = _pkg(package_id="cpkg:a")
    b = _pkg(package_id="cpkg:b")
    assert _run([a, b], package_id="cpkg:a") == (a,)


def test_query_by_package_version() -> None:
    a = _pkg(package_version="1.0.0")
    b = _pkg(package_version="2.0.0")
    assert _run([a, b], package_version="2.0.0") == (b,)


def test_query_by_package_id_and_version_uses_and() -> None:
    a = _pkg(package_id="cpkg:a", package_version="1.0.0")
    b = _pkg(package_id="cpkg:a", package_version="2.0.0")
    assert _run([a, b], package_id="cpkg:a", package_version="2.0.0") == (b,)


def test_query_by_declared_purpose() -> None:
    a = _pkg(package_id="cpkg:a", declared_purpose="purpose:onboarding")
    b = _pkg(package_id="cpkg:b", declared_purpose="purpose:review")
    assert _run([a, b], declared_purpose="purpose:review") == (b,)


def test_query_by_declared_jurisdiction_when_present() -> None:
    a = _pkg(package_id="cpkg:a", declared_jurisdiction="jur:eu")
    b = _pkg(package_id="cpkg:b")  # no jurisdiction
    assert _run([a, b], declared_jurisdiction="jur:eu") == (a,)
    # A package without a jurisdiction never matches a present jurisdiction filter.
    assert _run([b], declared_jurisdiction="jur:eu") == ()


def test_query_by_canonicalization() -> None:
    a = _pkg(package_id="cpkg:a", canonicalization="intentics-canonical-json/1")
    b = _pkg(package_id="cpkg:b", canonicalization="other/1")
    assert _run([a, b], canonicalization="other/1") == (b,)


# ---------------------------------------------------------------------------
# Issuer identity filter
# ---------------------------------------------------------------------------


def test_query_by_issuer_reference_matches_principal_id() -> None:
    a = _pkg(
        package_id="cpkg:a",
        issuer_reference=ConstitutionPackageIssuerReference(
            "prn:issuer:root", key_reference="key:2026"
        ),
    )
    b = _pkg(
        package_id="cpkg:b",
        issuer_reference=ConstitutionPackageIssuerReference("prn:issuer:other"),
    )
    # Matches by stable principal_id, ignoring key_reference (not whole-object data).
    assert _run([a, b], issuer_reference="prn:issuer:root") == (a,)
    assert _run([a, b], issuer_reference="key:2026") == ()


# ---------------------------------------------------------------------------
# Collection membership filters (literal, by identity sub-field)
# ---------------------------------------------------------------------------


def test_query_by_authority_reference_membership() -> None:
    a = _pkg(
        package_id="cpkg:a",
        authority_references=[
            ConstitutionPackageAuthorityReference("auth:0001", "1"),
            ConstitutionPackageAuthorityReference("auth:0002"),
        ],
    )
    b = _pkg(package_id="cpkg:b")  # empty authority_references
    assert _run([a, b], authority_reference="auth:0002") == (a,)
    assert _run([a, b], authority_reference="auth:9999") == ()
    assert _run([b], authority_reference="auth:0001") == ()


def test_query_by_attestation_reference_membership() -> None:
    a = _pkg(
        package_id="cpkg:a",
        attestation_references=[ConstitutionPackageAttestationReference("att:0001")],
    )
    assert _run([a], attestation_reference="att:0001") == (a,)
    assert _run([a], attestation_reference="att:9999") == ()


def test_query_by_trust_policy_reference_membership() -> None:
    a = _pkg(
        package_id="cpkg:a",
        trust_policy_references=[ConstitutionPackageTrustPolicyReference("trust:0001")],
    )
    assert _run([a], trust_policy_reference="trust:0001") == (a,)
    assert _run([a], trust_policy_reference="trust:9999") == ()


def test_query_by_signature_reference_membership() -> None:
    a = _pkg(
        package_id="cpkg:a",
        signature_references=[
            ConstitutionPackageSignatureReference("sig-0001", "signature")
        ],
    )
    # Matches by signature_id, not by type.
    assert _run([a], signature_reference="sig-0001") == (a,)
    assert _run([a], signature_reference="signature") == ()


def test_query_by_boundary_and_constraint_membership() -> None:
    a = _pkg(
        package_id="cpkg:a",
        boundaries=[ConstitutionalBoundary(identifier="bnd:eu")],
        constraints=[ConstitutionalConstraint(identifier="cst:region")],
    )
    assert _run([a], boundary="bnd:eu") == (a,)
    assert _run([a], boundary="bnd:us") == ()
    assert _run([a], constraint="cst:region") == (a,)
    assert _run([a], constraint="cst:none") == ()


# ---------------------------------------------------------------------------
# CRL material filters
# ---------------------------------------------------------------------------


def test_crl_material_presence_filters() -> None:
    embedded_only = _pkg(package_id="cpkg:e", crl_rule_set=CRLRuleSet())
    reference_only = _pkg(
        package_id="cpkg:r", crl_rule_set=None, crl_rule_set_reference="ruleset:1"
    )
    both = _pkg(
        package_id="cpkg:b",
        crl_rule_set=CRLRuleSet(),
        crl_rule_set_reference="ruleset:2",
    )
    packages = [embedded_only, reference_only, both]

    assert _run(packages, has_embedded_crl_rule_set=True) == (embedded_only, both)
    assert _run(packages, has_embedded_crl_rule_set=False) == (reference_only,)
    assert _run(packages, has_crl_rule_set_reference=True) == (reference_only, both)
    assert _run(packages, has_crl_rule_set_reference=False) == (embedded_only,)


def test_query_by_crl_rule_set_reference_literal() -> None:
    reference_only = _pkg(
        package_id="cpkg:r", crl_rule_set=None, crl_rule_set_reference="ruleset:1"
    )
    both = _pkg(
        package_id="cpkg:b",
        crl_rule_set=CRLRuleSet(),
        crl_rule_set_reference="ruleset:2",
    )
    embedded_only = _pkg(package_id="cpkg:e")
    packages = [reference_only, both, embedded_only]
    assert _run(packages, crl_rule_set_reference="ruleset:2") == (both,)
    # embedded-only package has no reference, so never matches a reference filter.
    assert _run(packages, crl_rule_set_reference="ruleset:none") == ()


def test_query_supports_all_valid_crl_material_combinations() -> None:
    embedded_only = _pkg(package_id="cpkg:e", crl_rule_set=CRLRuleSet())
    reference_only = _pkg(
        package_id="cpkg:r", crl_rule_set=None, crl_rule_set_reference="ruleset:1"
    )
    both = _pkg(
        package_id="cpkg:b",
        crl_rule_set=CRLRuleSet(),
        crl_rule_set_reference="ruleset:2",
    )
    # All three are queryable candidates (returned verbatim, in source order).
    assert _run([embedded_only, reference_only, both]) == (
        embedded_only,
        reference_only,
        both,
    )


# ---------------------------------------------------------------------------
# AND semantics, empty query, no-match, ordering
# ---------------------------------------------------------------------------


def test_combined_filters_use_and() -> None:
    a = _pkg(
        package_id="cpkg:a",
        declared_purpose="purpose:onboarding",
        authority_references=[ConstitutionPackageAuthorityReference("auth:0001")],
    )
    b = _pkg(
        package_id="cpkg:b",
        declared_purpose="purpose:onboarding",
        authority_references=[ConstitutionPackageAuthorityReference("auth:0002")],
    )
    # Both filters must hold.
    assert _run(
        [a, b], declared_purpose="purpose:onboarding", authority_reference="auth:0002"
    ) == (b,)
    assert (
        _run(
            [a, b],
            declared_purpose="purpose:onboarding",
            authority_reference="auth:9999",
        )
        == ()
    )


def test_empty_query_returns_all() -> None:
    a = _pkg(package_id="cpkg:a")
    b = _pkg(package_id="cpkg:b")
    query = ConstitutionPackageQuery()
    assert query.is_empty() is True
    assert ConstitutionPackageQueryEngine([a, b]).run(query) == (a, b)


def test_no_match_returns_empty_tuple_not_error() -> None:
    a = _pkg(package_id="cpkg:a")
    assert _run([a], package_id="cpkg:absent") == ()


def test_query_preserves_source_order() -> None:
    b = _pkg(package_id="cpkg:b")
    a = _pkg(package_id="cpkg:a")
    c = _pkg(package_id="cpkg:c")
    # Deliberately unsorted; results preserve insertion order.
    assert _run([b, a, c]) == (b, a, c)


def test_query_runs_over_a_registry_in_insertion_order() -> None:
    b = _pkg(package_id="cpkg:b")
    a = _pkg(package_id="cpkg:a")
    registry = ConstitutionPackageRegistry([b, a])
    engine = ConstitutionPackageQueryEngine(registry)
    assert engine.run(ConstitutionPackageQuery()) == (b, a)
    assert len(engine) == 2


# ---------------------------------------------------------------------------
# Invalid query / malformed values
# ---------------------------------------------------------------------------


def test_unsupported_query_field_fails_clearly() -> None:
    with pytest.raises(TypeError):
        ConstitutionPackageQuery(not_a_field="x")  # type: ignore[call-arg]


@pytest.mark.parametrize(
    "field",
    [
        "package_id",
        "declared_purpose",
        "issuer_reference",
        "authority_reference",
        "crl_rule_set_reference",
        "boundary",
        "canonicalization",
    ],
)
def test_malformed_string_query_value_fails_clearly(field: str) -> None:
    with pytest.raises((TypeError, ValueError)):
        ConstitutionPackageQuery(**{field: ""})  # type: ignore[arg-type]
    with pytest.raises((TypeError, ValueError)):
        ConstitutionPackageQuery(**{field: 123})  # type: ignore[arg-type]


def test_malformed_presence_flag_fails_clearly() -> None:
    with pytest.raises(TypeError):
        ConstitutionPackageQuery(has_embedded_crl_rule_set="yes")  # type: ignore[arg-type]


def test_run_rejects_non_query() -> None:
    with pytest.raises(TypeError):
        ConstitutionPackageQueryEngine([]).run("cpkg:a")  # type: ignore[arg-type]


def test_engine_rejects_non_package_source() -> None:
    with pytest.raises(TypeError):
        ConstitutionPackageQueryEngine(["not-a-package"])  # type: ignore[list-item]
    with pytest.raises(TypeError):
        ConstitutionPackageQueryEngine("cpkg:a")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Candidate-only: resolves / evaluates / verifies / infers nothing
# ---------------------------------------------------------------------------


def test_query_returns_candidate_packages_verbatim() -> None:
    a = _pkg(package_id="cpkg:a")
    (result,) = _run([a], package_id="cpkg:a")
    assert result is a  # exact stored object, unmodified


def test_query_has_no_resolution_evaluation_or_verification_surface() -> None:
    engine = ConstitutionPackageQueryEngine([_pkg()])
    query = ConstitutionPackageQuery()
    for attribute in (
        "evaluate",
        "validate",
        "resolve",
        "resolve_reference",
        "load",
        "load_rule_set",
        "verify",
        "canonicalize",
        "digest",
        "manifest",
        "sign",
        "authorize",
        "allow",
        "deny",
        "trust_status",
        "authority_status",
    ):
        assert not hasattr(engine, attribute)
        assert not hasattr(query, attribute)


def test_query_module_accesses_no_network_filesystem_clock_or_evaluators() -> None:
    import intentics.runtime._internal.constitution_package_query as module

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
    ):
        assert forbidden not in vars(module)


def test_query_does_not_infer_validity_trust_authority_or_authorization() -> None:
    # A matched package is a candidate; the result is a plain tuple of packages with no
    # validity/trust/authority/authorization signal attached.
    a = _pkg(
        package_id="cpkg:a",
        authority_references=[ConstitutionPackageAuthorityReference("auth:0001")],
        signature_references=[ConstitutionPackageSignatureReference("sig-0001")],
    )
    result = _run([a], authority_reference="auth:0001", signature_reference="sig-0001")
    assert result == (a,)
    assert isinstance(result, tuple)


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

    # Registry behavior unchanged: still holds/retrieves by identity.
    registry = ConstitutionPackageRegistry([_pkg()])
    assert registry.get("cpkg:onboarding", "1.0.0").identity == (
        "cpkg:onboarding",
        "1.0.0",
    )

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
