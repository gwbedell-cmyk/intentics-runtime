"""Tests for the direct constitution package validator (Sprint 55).

These tests pin the *first package validator behavior*: a
`DirectConstitutionPackageValidator` consumes one closed
`ConstitutionPackageValidationInput` and returns one
`ConstitutionPackageValidationResult`, mapping admitted input material into the result
axes - **without** reading registries, running queries, resolving references, resolving
authority, validating attestations, evaluating trust, evaluating CRL rules,
canonicalizing packages, verifying signatures, reading the clock, or making a decision.

Everything is imported through the public Runtime API, exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from intentics.runtime import (
    AttestationLifecycleStatus,
    AttestationStructuralStatus,
    AttestationValidationResult,
    AuthorityPrincipalReference,
    AuthorityRecord,
    AuthorityResolutionResult,
    AuthorityScope,
    AuthorityStatus,
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionPackage,
    ConstitutionPackageAttestationReference,
    ConstitutionPackageIssuerReference,
    ConstitutionPackageSignatureReference,
    ConstitutionPackageTrustPolicyReference,
    ConstitutionPackageValidationInput,
    ConstitutionPackageValidationResult,
    ConstitutionPackageValidationStatus,
    CRLRuleSet,
    DirectConstitutionPackageValidator,
    ResultStatus,
    RuntimeErrorDetail,
    RuntimeResult,
    TrustEvaluationResult,
    TrustResultStatus,
)

_NOW = datetime(2026, 7, 8, 12, 0, 0, tzinfo=timezone.utc)
_VALID = ConstitutionPackageValidationStatus.VALID
_INVALID = ConstitutionPackageValidationStatus.INVALID
_INDETERMINATE = ConstitutionPackageValidationStatus.INDETERMINATE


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


def _authority_record() -> AuthorityRecord:
    return AuthorityRecord(
        authority_id="auth:root:0001",
        authority_version="1",
        issuer_reference=AuthorityPrincipalReference(
            principal_id="prn:issuer:root", principal_kind="issuer"
        ),
        subject_reference=AuthorityPrincipalReference(
            principal_id="prn:issuer:root", principal_kind="subject"
        ),
        status=AuthorityStatus.ACTIVE,
        scopes=(
            AuthorityScope(domain="manifest", operations=["sign"], resources=["*"]),
        ),
        purposes=("purpose:onboarding",),
    )


def _authority_result(
    status: AuthorityStatus = AuthorityStatus.INDETERMINATE,
) -> AuthorityResolutionResult:
    # A determinate status must cite a matched record (Sprint 30 coherence invariant).
    matched = () if status is AuthorityStatus.INDETERMINATE else (_authority_record(),)
    return AuthorityResolutionResult(
        resolution_id="res:0001",
        trace_id="trace:0001",
        subject_principal_id="prn:issuer:root",
        required_purpose="purpose:onboarding",
        resolved_status=status,
        matched_authority_records=matched,
    )


def _attestation_result(
    structural: AttestationStructuralStatus = AttestationStructuralStatus.VALID,
) -> AttestationValidationResult:
    return AttestationValidationResult(
        validation_id="val:att:0001",
        trace_id="trace:0001",
        attestation_id="att:0001",
        attestation_version="1",
        structural_status=structural,
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
        attestor_authority_status=AuthorityStatus.ACTIVE,
        trust_status=TrustResultStatus.INDETERMINATE,
    )


def _trust_result(
    status: TrustResultStatus = TrustResultStatus.TRUSTED,
) -> TrustEvaluationResult:
    return TrustEvaluationResult(
        evaluation_id="eval:0001",
        trace_id="trace:0001",
        policy_id="trust:0001",
        policy_version="1",
        attestation_id="att:0001",
        attestation_version="1",
        trust_status=status,
    )


def _runtime_result(status: ResultStatus = ResultStatus.SUCCESS) -> RuntimeResult:
    # A FAILURE result must carry an error detail (RuntimeResult coherence invariant).
    error = (
        None
        if status is ResultStatus.SUCCESS
        else RuntimeErrorDetail(code="err:failed", message="prior step failed")
    )
    return RuntimeResult(
        status=status, trace_id="trace:0001", created_at=_NOW, error=error
    )


def _input(**overrides: object) -> ConstitutionPackageValidationInput:
    fields: dict[str, object] = {
        "validation_id": "val:0001",
        "trace_id": "trace:0001",
        "constitution_package": _pkg(),
        "declared_purpose": "purpose:onboarding",
    }
    fields.update(overrides)
    return ConstitutionPackageValidationInput(**fields)  # type: ignore[arg-type]


def _validate(**overrides: object) -> ConstitutionPackageValidationResult:
    return DirectConstitutionPackageValidator().validate(_input(**overrides))


def _reason_codes(result: ConstitutionPackageValidationResult) -> set[str]:
    return {reason.code for reason in result.reasons}


# ---------------------------------------------------------------------------
# Basic contract
# ---------------------------------------------------------------------------


def test_validator_consumes_input_and_returns_result() -> None:
    result = _validate()
    assert isinstance(result, ConstitutionPackageValidationResult)
    assert result.validation_id == "val:0001"
    assert result.package_id == "cpkg:onboarding"
    assert result.package_version == "1.0.0"


def test_matching_input_is_structurally_valid() -> None:
    result = _validate()
    assert result.structural_status is _VALID
    assert result.crl_material_status is _VALID


def test_validate_rejects_non_input() -> None:
    with pytest.raises(TypeError):
        DirectConstitutionPackageValidator().validate("not-an-input")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Expected identity / issuer checks
# ---------------------------------------------------------------------------


def test_expected_package_id_match_passes() -> None:
    result = _validate(expected_package_id="cpkg:onboarding")
    assert result.structural_status is _VALID
    assert "expected_package_id" in result.satisfied_requirements


def test_expected_package_id_mismatch_is_invalid_with_reason() -> None:
    result = _validate(expected_package_id="cpkg:other")
    assert result.structural_status is _INVALID
    assert "expected_package_id_mismatch" in _reason_codes(result)
    assert "expected_package_id" in result.unsatisfied_requirements


def test_expected_package_version_match_passes() -> None:
    result = _validate(expected_package_version="1.0.0")
    assert result.structural_status is _VALID
    assert "expected_package_version" in result.satisfied_requirements


def test_expected_package_version_mismatch_is_invalid_with_reason() -> None:
    result = _validate(expected_package_version="2.0.0")
    assert result.structural_status is _INVALID
    assert "expected_package_version_mismatch" in _reason_codes(result)


def test_expected_issuer_reference_match_passes() -> None:
    result = _validate(expected_issuer_reference="prn:issuer:root")
    assert result.structural_status is _VALID
    assert "expected_issuer_reference" in result.satisfied_requirements


def test_expected_issuer_reference_mismatch_is_invalid_with_reason() -> None:
    result = _validate(expected_issuer_reference="prn:issuer:other")
    assert result.structural_status is _INVALID
    assert "expected_issuer_reference_mismatch" in _reason_codes(result)


def test_absent_expectations_do_not_infer_failure() -> None:
    result = _validate()
    assert result.structural_status is _VALID
    for token in (
        "expected_package_id",
        "expected_package_version",
        "expected_issuer_reference",
    ):
        assert token not in result.satisfied_requirements
        assert token not in result.unsatisfied_requirements


# ---------------------------------------------------------------------------
# CRL material rule
# ---------------------------------------------------------------------------


def test_embedded_crl_only_is_valid() -> None:
    result = _validate(constitution_package=_pkg(crl_rule_set=CRLRuleSet()))
    assert result.crl_material_status is _VALID
    assert result.structural_status is _VALID


def test_reference_crl_only_is_valid() -> None:
    package = _pkg(crl_rule_set=None, crl_rule_set_reference="ruleset:1")
    result = _validate(constitution_package=package)
    assert result.crl_material_status is _VALID


def test_both_crl_sources_valid_and_noted() -> None:
    package = _pkg(crl_rule_set=CRLRuleSet(), crl_rule_set_reference="ruleset:1")
    result = _validate(constitution_package=package)
    assert result.crl_material_status is _VALID
    assert "crl_material_both_present" in _reason_codes(result)
    # Both preserved on the package carried through the input, unevaluated/unresolved.
    assert result.crl_material_status is _VALID


def test_embedded_crl_rule_set_is_not_evaluated_and_reference_not_resolved() -> None:
    # An empty embedded rule set (no rules) is still valid material - nothing is run,
    # and a reference string is never dereferenced.
    package = _pkg(
        crl_rule_set=CRLRuleSet(), crl_rule_set_reference="ruleset:unresolved"
    )
    result = _validate(constitution_package=package)
    assert result.crl_material_status is _VALID
    validator = DirectConstitutionPackageValidator()
    assert not hasattr(validator, "load_rule_set")
    assert not hasattr(validator, "resolve")


# ---------------------------------------------------------------------------
# Required descriptive fields (always present via the object model)
# ---------------------------------------------------------------------------


def test_required_descriptive_fields_are_checked() -> None:
    result = _validate()
    for token in (
        "issuer_reference_present",
        "canonicalization_present",
        "boundaries_present",
        "constraints_present",
    ):
        assert token in result.satisfied_requirements


def test_descriptive_fields_are_not_acted_on() -> None:
    package = _pkg(
        boundaries=[ConstitutionalBoundary(identifier="bnd:eu")],
        constraints=[ConstitutionalConstraint(identifier="cst:region")],
    )
    result = _validate(constitution_package=package)
    # Boundaries/constraints carried, not enforced/evaluated; canonicalization not run.
    assert result.structural_status is _VALID
    assert "unique_boundary_identifiers" in result.satisfied_requirements
    assert "unique_constraint_identifiers" in result.satisfied_requirements


# ---------------------------------------------------------------------------
# Duplicate identifier detection (RFC-0008 §32)
# ---------------------------------------------------------------------------


def test_duplicate_boundary_identifiers_are_invalid() -> None:
    package = _pkg(
        boundaries=[
            ConstitutionalBoundary(identifier="bnd:dup"),
            ConstitutionalBoundary(identifier="bnd:dup"),
        ]
    )
    result = _validate(constitution_package=package)
    assert result.structural_status is _INVALID
    assert "duplicate_boundary_identifiers" in _reason_codes(result)
    assert "unique_boundary_identifiers" in result.unsatisfied_requirements


def test_duplicate_constraint_identifiers_are_invalid() -> None:
    package = _pkg(
        constraints=[
            ConstitutionalConstraint(identifier="cst:dup"),
            ConstitutionalConstraint(identifier="cst:dup"),
        ]
    )
    result = _validate(constitution_package=package)
    assert result.structural_status is _INVALID
    assert "duplicate_constraint_identifiers" in _reason_codes(result)
    assert "unique_constraint_identifiers" in result.unsatisfied_requirements


# ---------------------------------------------------------------------------
# Issuer authority axis
# ---------------------------------------------------------------------------


def test_issuer_authority_result_present_is_preserved() -> None:
    result = _validate(issuer_authority_result=_authority_result())
    assert result.issuer_authority_status is AuthorityStatus.INDETERMINATE
    assert "issuer_authority_result_present" in result.satisfied_requirements


def test_missing_issuer_authority_result_is_indeterminate_with_reason() -> None:
    result = _validate()
    assert result.issuer_authority_status is AuthorityStatus.INDETERMINATE
    assert "issuer_authority_not_admitted" in _reason_codes(result)
    assert "issuer_authority_result_present" in result.unresolved_requirements


def test_active_issuer_authority_is_not_trust_or_authorization() -> None:
    active = _authority_result(AuthorityStatus.ACTIVE)
    result = _validate(issuer_authority_result=active)
    assert result.issuer_authority_status is AuthorityStatus.ACTIVE
    # Active authority does not become trust or authorization.
    assert result.trust_status is None
    assert not hasattr(result, "authorized")


# ---------------------------------------------------------------------------
# Authority / attestation / trust / signature / canonicalization material
# ---------------------------------------------------------------------------


def test_authority_results_preserved_without_resolution() -> None:
    authority = _authority_result()
    result = _validate(authority_resolution_results=[authority])
    assert result.matched_authority_results == (authority,)
    assert result.authority_statuses == (AuthorityStatus.INDETERMINATE,)
    assert "authority_results_present" in result.satisfied_requirements


def test_attestation_results_preserved_and_summarised() -> None:
    ok = _attestation_result(AttestationStructuralStatus.VALID)
    result = _validate(attestation_validation_results=[ok])
    assert result.matched_attestation_results == (ok,)
    assert result.attestation_status is _VALID


def test_attestation_invalid_dominates() -> None:
    result = _validate(
        attestation_validation_results=[
            _attestation_result(AttestationStructuralStatus.VALID),
            _attestation_result(AttestationStructuralStatus.INVALID),
        ]
    )
    assert result.attestation_status is _INVALID


def test_attestation_indeterminate_when_referenced_but_not_admitted() -> None:
    package = _pkg(
        attestation_references=[ConstitutionPackageAttestationReference("att:0001")]
    )
    result = _validate(constitution_package=package)
    assert result.attestation_status is _INDETERMINATE
    assert "attestation_results_not_admitted" in _reason_codes(result)


def test_attestation_omitted_when_no_refs_and_no_results() -> None:
    result = _validate()
    assert result.attestation_status is None


def test_trust_results_preserved_and_combined() -> None:
    result = _validate(
        trust_evaluation_results=[
            _trust_result(TrustResultStatus.TRUSTED),
            _trust_result(TrustResultStatus.INDETERMINATE),
        ]
    )
    # RFC-0010 precedence: indeterminate dominates trusted.
    assert result.trust_status is TrustResultStatus.INDETERMINATE
    assert len(result.matched_trust_results) == 2


def test_trust_indeterminate_when_referenced_but_not_admitted() -> None:
    package = _pkg(
        trust_policy_references=[ConstitutionPackageTrustPolicyReference("trust:0001")]
    )
    result = _validate(constitution_package=package)
    assert result.trust_status is TrustResultStatus.INDETERMINATE
    assert "trust_results_not_admitted" in _reason_codes(result)


def test_trust_omitted_when_no_refs_and_no_results() -> None:
    assert _validate().trust_status is None


def test_trusted_is_not_authorization() -> None:
    result = _validate(
        trust_evaluation_results=[_trust_result(TrustResultStatus.TRUSTED)]
    )
    assert result.trust_status is TrustResultStatus.TRUSTED
    assert not hasattr(result, "authorized")
    assert not hasattr(result, "allow")


def test_signature_results_preserved_and_mapped() -> None:
    result = _validate(signature_verification_results=[_runtime_result()])
    assert result.signature_status is _VALID
    assert len(result.signature_verification_results) == 1


def test_signature_failure_maps_to_invalid() -> None:
    result = _validate(
        signature_verification_results=[_runtime_result(ResultStatus.FAILURE)]
    )
    assert result.signature_status is _INVALID


def test_signature_indeterminate_when_referenced_but_not_admitted() -> None:
    package = _pkg(
        signature_references=[ConstitutionPackageSignatureReference("sig-0001")]
    )
    result = _validate(constitution_package=package)
    assert result.signature_status is _INDETERMINATE
    assert "signature_results_not_admitted" in _reason_codes(result)


def test_signature_valid_is_not_trust() -> None:
    result = _validate(signature_verification_results=[_runtime_result()])
    assert result.signature_status is _VALID
    assert result.trust_status is None  # no trust material -> omitted, not derived


def test_canonicalization_result_preserved_and_mapped() -> None:
    result = _validate(canonicalization_result=_runtime_result())
    assert result.canonicalization_status is _VALID
    assert result.canonicalization_result is not None


def test_missing_canonicalization_result_is_indeterminate_with_reason() -> None:
    result = _validate()
    assert result.canonicalization_status is _INDETERMINATE
    assert "canonicalization_result_not_admitted" in _reason_codes(result)


def test_crl_validation_result_preserved() -> None:
    crl_result = _runtime_result()
    result = _validate(crl_rule_set_validation_result=crl_result)
    assert result.crl_rule_set_validation_result is crl_result
    assert "crl_rule_set_validation_result_present" in result.satisfied_requirements


# ---------------------------------------------------------------------------
# Requirement tokens / reasons / errors
# ---------------------------------------------------------------------------


def test_requirement_tokens_are_opaque_strings() -> None:
    result = _validate(expected_package_id="cpkg:onboarding")
    assert all(isinstance(token, str) for token in result.satisfied_requirements)
    assert all(isinstance(token, str) for token in result.unresolved_requirements)


def test_errors_stay_empty_for_a_valid_closed_input() -> None:
    result = _validate(expected_package_id="cpkg:other")
    # A mismatch is a reason, not an error.
    assert result.errors == ()
    assert len(result.reasons) >= 1


# ---------------------------------------------------------------------------
# Closed input: no mutation, no external access, no decisioning
# ---------------------------------------------------------------------------


def test_validator_does_not_mutate_input_or_collections() -> None:
    authority = _authority_result()
    source = [authority]
    value = _input(authority_resolution_results=source)
    package = value.constitution_package
    DirectConstitutionPackageValidator().validate(value)
    # Input, package, and admitted collection are unchanged.
    assert value.constitution_package is package
    assert value.authority_resolution_results == (authority,)
    assert source == [authority]


def test_validator_has_no_registry_resolver_or_decision_surface() -> None:
    validator = DirectConstitutionPackageValidator()
    for attribute in (
        "registry",
        "query",
        "resolve",
        "resolve_reference",
        "canonicalize",
        "verify",
        "authorize",
        "allow",
        "deny",
        "enforce",
        "escalate",
        "decide",
    ):
        assert not hasattr(validator, attribute)


def test_validator_module_imports_no_registry_query_resolver_or_evaluator() -> None:
    import intentics.runtime._internal.constitution_package_validator as module

    for forbidden in (
        "ConstitutionPackageRegistry",
        "ConstitutionPackageQuery",
        "ConstitutionPackageQueryEngine",
        "AuthorityRecordRegistry",
        "DirectAuthorityResolver",
        "AttestationRegistry",
        "DirectAttestationValidator",
        "TrustPolicyRegistry",
        "DirectTrustPolicyEvaluator",
        "datetime",
        "socket",
        "urllib",
    ):
        assert forbidden not in vars(module)


def test_no_aggregate_package_valid_boolean() -> None:
    result = _validate()
    for attribute in ("package_valid", "is_valid", "valid", "authorized"):
        assert not hasattr(result, attribute)


# ---------------------------------------------------------------------------
# Neighbouring behavior invariance
# ---------------------------------------------------------------------------


def test_neighbouring_behavior_unchanged() -> None:
    from intentics.runtime import Attestation as _Attestation
    from intentics.runtime import (
        AttestationClaimType,
        AttestationPrincipalReference,
        AttestationSubjectReference,
        AttestationSubjectType,
        AttestationTrustStatus,
        AttestationValidationInput,
        ConstitutionPackageQuery,
        ConstitutionPackageQueryEngine,
        ConstitutionPackageRegistry,
        DirectAttestationValidator,
    )

    assert AttestationTrustStatus is TrustResultStatus

    registry = ConstitutionPackageRegistry([_pkg()])
    engine = ConstitutionPackageQueryEngine(registry)
    assert len(engine.run(ConstitutionPackageQuery())) == 1

    attestation = _Attestation(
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
            validation_id="val:att",
            trace_id="trace:0001",
            attestation=attestation,
            declared_purpose="purpose:onboarding",
        )
    )
    assert validation.trust_status is TrustResultStatus.INDETERMINATE
