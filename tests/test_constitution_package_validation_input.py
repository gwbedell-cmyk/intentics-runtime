"""Tests for the constitution package validation input (Sprint 53).

These tests pin the *closed, typed input* contract: a
`ConstitutionPackageValidationInput` binds a `ConstitutionPackage` under consideration
to a declared purpose, optional expected identity/issuer, and optional already-computed
supporting material - and **validates, checks, resolves, evaluates, and decides
nothing**. It preserves everything verbatim and in order; presence of supporting
material is not validation, trust, authority, verification, canonicalization, or
authorization.

Everything is imported through the public Runtime API, exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from intentics.runtime import (
    AttestationLifecycleStatus,
    AttestationStructuralStatus,
    AttestationValidationResult,
    AuthorityResolutionResult,
    AuthorityStatus,
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionPackage,
    ConstitutionPackageIssuerReference,
    ConstitutionPackageValidationInput,
    CRLRuleSet,
    ResultStatus,
    RuntimeResult,
    TrustEvaluationResult,
    TrustResultStatus,
)

_NOW = datetime(2026, 7, 8, 12, 0, 0, tzinfo=timezone.utc)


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


def _authority_result() -> AuthorityResolutionResult:
    # INDETERMINATE keeps the fixture minimal: a determinate status would require a
    # matched authority record (AuthorityResolutionResult's coherence invariant).
    return AuthorityResolutionResult(
        resolution_id="res:0001",
        trace_id="trace:0001",
        subject_principal_id="prn:issuer:root",
        required_purpose="purpose:onboarding",
        resolved_status=AuthorityStatus.INDETERMINATE,
    )


def _attestation_result() -> AttestationValidationResult:
    return AttestationValidationResult(
        validation_id="val:att:0001",
        trace_id="trace:0001",
        attestation_id="att:0001",
        attestation_version="1",
        structural_status=AttestationStructuralStatus.VALID,
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
        attestor_authority_status=AuthorityStatus.ACTIVE,
        trust_status=TrustResultStatus.INDETERMINATE,
    )


def _trust_result() -> TrustEvaluationResult:
    return TrustEvaluationResult(
        evaluation_id="eval:0001",
        trace_id="trace:0001",
        policy_id="trust:0001",
        policy_version="1",
        attestation_id="att:0001",
        attestation_version="1",
        trust_status=TrustResultStatus.INDETERMINATE,
    )


def _runtime_result(trace_id: str = "trace:0001") -> RuntimeResult:
    return RuntimeResult(
        status=ResultStatus.SUCCESS, trace_id=trace_id, created_at=_NOW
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


# ---------------------------------------------------------------------------
# Construction & required fields
# ---------------------------------------------------------------------------


def test_valid_input_constructs_and_serializes() -> None:
    value = _input(
        declared_jurisdiction="jur:eu",
        expected_package_id="cpkg:onboarding",
        expected_package_version="1.0.0",
        expected_issuer_reference="prn:issuer:root",
        issuer_authority_result=_authority_result(),
        authority_resolution_results=[_authority_result()],
        attestation_validation_results=[_attestation_result()],
        trust_evaluation_results=[_trust_result()],
        signature_verification_results=[_runtime_result()],
        canonicalization_result=_runtime_result(),
        crl_rule_set_validation_result=_runtime_result(),
        reference_time=_NOW,
        metadata={"label": "onboarding"},
    )
    data = value.to_dict()
    assert data["validation_id"] == "val:0001"
    assert data["constitution_package"]["package_id"] == "cpkg:onboarding"
    assert data["expected_package_id"] == "cpkg:onboarding"
    assert data["reference_time"] == _NOW.isoformat()
    assert data["metadata"] == {"label": "onboarding"}
    assert len(data["authority_resolution_results"]) == 1


@pytest.mark.parametrize("field", ["validation_id", "trace_id", "declared_purpose"])
def test_required_scalar_missing_fails(field: str) -> None:
    with pytest.raises((TypeError, ValueError)):
        _input(**{field: ""})
    with pytest.raises((TypeError, ValueError)):
        _input(**{field: None})


def test_constitution_package_required_and_typed() -> None:
    with pytest.raises(TypeError):
        _input(constitution_package="cpkg:onboarding")
    with pytest.raises(TypeError):
        _input(constitution_package=None)


def test_invalid_constitution_package_fails_clearly() -> None:
    # A structurally invalid package fails at package construction, before it can be
    # admitted (neither CRL source => structural error).
    with pytest.raises((TypeError, ValueError)):
        _pkg(crl_rule_set=None, crl_rule_set_reference=None)


# ---------------------------------------------------------------------------
# Optional field validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "field",
    [
        "declared_jurisdiction",
        "expected_package_id",
        "expected_package_version",
        "expected_issuer_reference",
    ],
)
def test_optional_str_fields_validate_when_present(field: str) -> None:
    assert getattr(_input(**{field: "value:1"}), field) == "value:1"
    assert getattr(_input(), field) is None
    with pytest.raises((TypeError, ValueError)):
        _input(**{field: ""})
    with pytest.raises((TypeError, ValueError)):
        _input(**{field: 123})


def test_issuer_authority_result_validates_when_present() -> None:
    result = _authority_result()
    assert _input(issuer_authority_result=result).issuer_authority_result is result
    with pytest.raises(TypeError):
        _input(issuer_authority_result="prn:issuer:root")


@pytest.mark.parametrize(
    "field,good",
    [
        ("authority_resolution_results", _authority_result),
        ("attestation_validation_results", _attestation_result),
        ("trust_evaluation_results", _trust_result),
        ("signature_verification_results", _runtime_result),
    ],
)
def test_result_sequences_validate_when_present(field: str, good) -> None:  # type: ignore[no-untyped-def]
    value = _input(**{field: [good()]})
    assert len(getattr(value, field)) == 1
    assert getattr(_input(), field) == ()
    with pytest.raises(TypeError):
        _input(**{field: ["not-a-result"]})


@pytest.mark.parametrize(
    "field", ["canonicalization_result", "crl_rule_set_validation_result"]
)
def test_singular_runtime_results_validate_when_present(field: str) -> None:
    result = _runtime_result()
    assert getattr(_input(**{field: result}), field) is result
    assert getattr(_input(), field) is None
    with pytest.raises(TypeError):
        _input(**{field: "already-verified"})


def test_reference_time_optional_and_must_be_aware() -> None:
    assert _input().reference_time is None
    assert _input(reference_time=_NOW).reference_time == _NOW
    with pytest.raises((TypeError, ValueError)):
        _input(reference_time=datetime(2026, 7, 8, 12, 0, 0))  # naive
    with pytest.raises((TypeError, ValueError)):
        _input(reference_time="2026-07-08")


def test_metadata_validates() -> None:
    assert _input(metadata={"k": "v"}).metadata == {"k": "v"}
    assert dict(_input().metadata) == {}
    with pytest.raises((TypeError, ValueError)):
        _input(metadata={"k": 1})


# ---------------------------------------------------------------------------
# Ordering & duplicate policy
# ---------------------------------------------------------------------------


def test_supporting_result_ordering_is_preserved() -> None:
    a = AuthorityResolutionResult(
        resolution_id="res:a",
        trace_id="trace:0001",
        subject_principal_id="prn:a",
        required_purpose="purpose:onboarding",
        resolved_status=AuthorityStatus.INDETERMINATE,
    )
    b = AuthorityResolutionResult(
        resolution_id="res:b",
        trace_id="trace:0001",
        subject_principal_id="prn:b",
        required_purpose="purpose:onboarding",
        resolved_status=AuthorityStatus.INDETERMINATE,
    )
    value = _input(authority_resolution_results=[b, a])
    assert value.authority_resolution_results == (b, a)


def test_duplicate_supporting_material_is_preserved() -> None:
    # Duplicate policy: duplicates are KEPT (never deduplicated); order preserved.
    result = _attestation_result()
    value = _input(attestation_validation_results=[result, result])
    assert value.attestation_validation_results == (result, result)
    assert len(value.attestation_validation_results) == 2


# ---------------------------------------------------------------------------
# Closed input: no mutation, no external access
# ---------------------------------------------------------------------------


def test_input_does_not_mutate_supporting_collections() -> None:
    source = [_attestation_result()]
    value = _input(attestation_validation_results=source)
    source.append(_attestation_result())  # mutate the caller's list afterward
    assert len(value.attestation_validation_results) == 1  # snapshot unaffected


def test_input_preserves_package_verbatim_and_unmutated() -> None:
    package = _pkg(
        boundaries=[ConstitutionalBoundary(identifier="bnd:eu")],
        constraints=[ConstitutionalConstraint(identifier="cst:region")],
    )
    value = _input(constitution_package=package)
    assert value.constitution_package is package
    # No boundary/constraint uniqueness enforced, none evaluated: carried verbatim.
    assert value.constitution_package.boundaries == package.boundaries
    assert value.constitution_package.constraints == package.constraints


def test_input_does_not_check_expected_fields_against_package() -> None:
    # Mismatched expected identity/issuer is accepted verbatim - no consistency check.
    value = _input(
        expected_package_id="cpkg:DIFFERENT",
        expected_package_version="9.9.9",
        expected_issuer_reference="prn:issuer:SOMEONE-ELSE",
    )
    assert value.expected_package_id == "cpkg:DIFFERENT"
    assert value.constitution_package.package_id == "cpkg:onboarding"
    assert value.expected_issuer_reference == "prn:issuer:SOMEONE-ELSE"
    assert value.constitution_package.issuer_reference.principal_id == "prn:issuer:root"


def test_input_accepts_duplicate_boundary_and_constraint_identifiers() -> None:
    # §32 duplicate-identifier enforcement is deferred: the input carries duplicates.
    package = _pkg(
        boundaries=[
            ConstitutionalBoundary(identifier="bnd:dup"),
            ConstitutionalBoundary(identifier="bnd:dup"),
        ],
        constraints=[
            ConstitutionalConstraint(identifier="cst:dup"),
            ConstitutionalConstraint(identifier="cst:dup"),
        ],
    )
    value = _input(constitution_package=package)
    assert len(value.constitution_package.boundaries) == 2
    assert len(value.constitution_package.constraints) == 2


def test_input_has_no_validation_resolution_or_evaluation_surface() -> None:
    value = _input()
    for attribute in (
        "validate",
        "evaluate",
        "resolve",
        "resolve_reference",
        "canonicalize",
        "verify",
        "digest",
        "manifest",
        "sign",
        "load_rule_set",
        "authorize",
        "is_valid",
        "trust_status",
    ):
        assert not hasattr(value, attribute)


def test_input_module_reads_no_registry_query_resolver_clock_or_evaluators() -> None:
    import intentics.runtime._internal.constitution_package_validation_input as module

    for forbidden in (
        "ConstitutionPackageRegistry",
        "ConstitutionPackageQuery",
        "ConstitutionPackageQueryEngine",
        "AuthorityRecordRegistry",
        "AttestationRegistry",
        "TrustPolicyRegistry",
        "DirectAttestationValidator",
        "DirectTrustPolicyEvaluator",
        "DirectAuthorityResolver",
        "datetime_now",
        "socket",
        "urllib",
        "requests",
    ):
        assert forbidden not in vars(module)


def test_reference_time_is_never_sourced_from_a_clock() -> None:
    # No clock call: an input built without reference_time leaves it None (not "now").
    assert _input().reference_time is None


# ---------------------------------------------------------------------------
# Neighbouring behavior invariance
# ---------------------------------------------------------------------------


def test_no_package_evaluator_exists() -> None:
    import intentics.runtime as runtime

    # (The validation *result* arrives in Sprint 54, the direct *validator* in
    # Sprint 55, the *canonicalizer* in Sprint 56, the *digest* in Sprint 57, and the
    # *manifest* in Sprint 58; no package evaluator / signature-verifier exists yet.)
    for forbidden in (
        "ConstitutionPackageEvaluator",
        "ConstitutionPackageSignatureVerifier",
    ):
        assert forbidden not in runtime.__all__
        assert not hasattr(runtime, forbidden)


def test_only_intended_sprint53_symbol_is_exposed() -> None:
    import intentics.runtime as runtime

    input_symbols = {
        name for name in runtime.__all__ if "ConstitutionPackageValidationInput" in name
    }
    assert input_symbols == {"ConstitutionPackageValidationInput"}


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

    # Registry + query behavior unchanged.
    registry = ConstitutionPackageRegistry([_pkg()])
    assert registry.get("cpkg:onboarding", "1.0.0").identity == (
        "cpkg:onboarding",
        "1.0.0",
    )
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
            validation_id="val:0001",
            trace_id="trace:0001",
            attestation=attestation,
            declared_purpose="purpose:onboarding",
        )
    )
    assert validation.trust_status is TrustResultStatus.INDETERMINATE
