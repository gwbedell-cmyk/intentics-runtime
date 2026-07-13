"""Tests for the constitution package validation result (Sprint 54).

These tests pin the *typed output shape* contract: a
`ConstitutionPackageValidationResult` records a package-validation outcome across
separate axes (structural, issuer-authority, authority, attestation, trust, signature,
canonicalization, CRL-material, boundary, constraint), plus matched supporting material,
requirement tokens, and separated reasons/errors - and **computes, resolves, evaluates,
and decides nothing**. Each axis means only itself; representation is never computation.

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
    ConstitutionPackageValidationReason,
    ConstitutionPackageValidationResult,
    ConstitutionPackageValidationStatus,
    ResultStatus,
    RuntimeErrorDetail,
    RuntimeResult,
    TrustEvaluationResult,
    TrustResultStatus,
)

_NOW = datetime(2026, 7, 8, 12, 0, 0, tzinfo=timezone.utc)
_VALID = ConstitutionPackageValidationStatus.VALID


def _authority_result() -> AuthorityResolutionResult:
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


def _runtime_result() -> RuntimeResult:
    return RuntimeResult(
        status=ResultStatus.SUCCESS, trace_id="trace:0001", created_at=_NOW
    )


def _result(**overrides: object) -> ConstitutionPackageValidationResult:
    fields: dict[str, object] = {
        "validation_id": "val:0001",
        "trace_id": "trace:0001",
        "package_id": "cpkg:onboarding",
        "package_version": "1.0.0",
        "structural_status": _VALID,
    }
    fields.update(overrides)
    return ConstitutionPackageValidationResult(**fields)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Construction & required fields
# ---------------------------------------------------------------------------


def test_valid_result_constructs_and_serializes() -> None:
    value = _result(
        issuer_authority_status=AuthorityStatus.ACTIVE,
        authority_statuses=[AuthorityStatus.ACTIVE, AuthorityStatus.INDETERMINATE],
        attestation_status=ConstitutionPackageValidationStatus.INDETERMINATE,
        trust_status=TrustResultStatus.TRUSTED,
        signature_status=_VALID,
        canonicalization_status=_VALID,
        crl_material_status=_VALID,
        boundary_status=_VALID,
        constraint_status=_VALID,
        matched_authority_results=[_authority_result()],
        matched_attestation_results=[_attestation_result()],
        matched_trust_results=[_trust_result()],
        signature_verification_results=[_runtime_result()],
        canonicalization_result=_runtime_result(),
        crl_rule_set_validation_result=_runtime_result(),
        satisfied_requirements=["req:structural"],
        unsatisfied_requirements=["req:signature"],
        unresolved_requirements=["req:trust"],
        reasons=[ConstitutionPackageValidationReason("code:x", "message")],
        errors=[RuntimeErrorDetail(code="err:x", message="boom")],
        metadata={"label": "onboarding"},
    )
    data = value.to_dict()
    assert data["structural_status"] == "valid"
    assert data["issuer_authority_status"] == "active"
    assert data["authority_statuses"] == ["active", "indeterminate"]
    assert data["trust_status"] == "trusted"
    assert data["satisfied_requirements"] == ["req:structural"]
    assert data["reasons"][0]["code"] == "code:x"
    assert data["errors"][0]["code"] == "err:x"
    assert data["metadata"] == {"label": "onboarding"}


@pytest.mark.parametrize(
    "field", ["validation_id", "trace_id", "package_id", "package_version"]
)
def test_required_scalar_missing_fails(field: str) -> None:
    with pytest.raises((TypeError, ValueError)):
        _result(**{field: ""})
    with pytest.raises((TypeError, ValueError)):
        _result(**{field: None})


# ---------------------------------------------------------------------------
# structural_status vocabulary
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", list(ConstitutionPackageValidationStatus))
def test_each_structural_status_value_accepted(
    status: ConstitutionPackageValidationStatus,
) -> None:
    assert _result(structural_status=status).structural_status is status


def test_structural_status_required_and_typed() -> None:
    with pytest.raises(TypeError):
        _result(structural_status="valid")
    with pytest.raises(TypeError):
        _result(structural_status=None)
    with pytest.raises(TypeError):
        _result(structural_status=TrustResultStatus.TRUSTED)  # wrong enum


def test_structural_status_vocabulary_is_minimal() -> None:
    assert {s.value for s in ConstitutionPackageValidationStatus} == {
        "valid",
        "invalid",
        "indeterminate",
    }


# ---------------------------------------------------------------------------
# Optional status axes
# ---------------------------------------------------------------------------


def test_issuer_authority_status_uses_authority_status() -> None:
    assert (
        _result(issuer_authority_status=AuthorityStatus.ACTIVE).issuer_authority_status
        is AuthorityStatus.ACTIVE
    )
    with pytest.raises(TypeError):
        _result(issuer_authority_status=_VALID)  # wrong enum family


def test_authority_statuses_validate_when_present() -> None:
    value = _result(authority_statuses=[AuthorityStatus.ACTIVE])
    assert value.authority_statuses == (AuthorityStatus.ACTIVE,)
    with pytest.raises(TypeError):
        _result(authority_statuses=["active"])


@pytest.mark.parametrize(
    "field",
    [
        "attestation_status",
        "signature_status",
        "canonicalization_status",
        "crl_material_status",
        "boundary_status",
        "constraint_status",
    ],
)
def test_package_status_axes_validate_when_present(field: str) -> None:
    assert getattr(_result(**{field: _VALID}), field) is _VALID
    assert getattr(_result(), field) is None
    with pytest.raises(TypeError):
        _result(**{field: "valid"})
    with pytest.raises(TypeError):
        _result(**{field: AuthorityStatus.ACTIVE})  # wrong enum family


def test_trust_status_uses_trust_result_status() -> None:
    assert _result(trust_status=TrustResultStatus.TRUSTED).trust_status is (
        TrustResultStatus.TRUSTED
    )
    assert _result().trust_status is None
    with pytest.raises(TypeError):
        _result(trust_status="trusted")
    with pytest.raises(TypeError):
        _result(trust_status=_VALID)  # wrong enum family


# ---------------------------------------------------------------------------
# Matched result material & requirement tokens
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "field,good",
    [
        ("matched_authority_results", _authority_result),
        ("matched_attestation_results", _attestation_result),
        ("matched_trust_results", _trust_result),
        ("signature_verification_results", _runtime_result),
    ],
)
def test_matched_result_sequences_validate_when_present(field: str, good) -> None:  # type: ignore[no-untyped-def]
    value = _result(**{field: [good()]})
    assert len(getattr(value, field)) == 1
    assert getattr(_result(), field) == ()
    with pytest.raises(TypeError):
        _result(**{field: ["not-a-result"]})


@pytest.mark.parametrize(
    "field", ["canonicalization_result", "crl_rule_set_validation_result"]
)
def test_singular_runtime_results_validate_when_present(field: str) -> None:
    result = _runtime_result()
    assert getattr(_result(**{field: result}), field) is result
    assert getattr(_result(), field) is None
    with pytest.raises(TypeError):
        _result(**{field: "already-done"})


@pytest.mark.parametrize(
    "field",
    ["satisfied_requirements", "unsatisfied_requirements", "unresolved_requirements"],
)
def test_requirement_tokens_are_opaque_strings(field: str) -> None:
    value = _result(**{field: ["req:a", "req:b"]})
    assert getattr(value, field) == ("req:a", "req:b")
    with pytest.raises((TypeError, ValueError)):
        _result(**{field: [123]})


# ---------------------------------------------------------------------------
# reasons / errors
# ---------------------------------------------------------------------------


def test_reasons_and_errors_are_separate_and_typed() -> None:
    reason = ConstitutionPackageValidationReason("code:invalid", "structurally invalid")
    error = RuntimeErrorDetail(code="err:malformed", message="bad construction")
    value = _result(reasons=[reason], errors=[error])
    assert value.reasons == (reason,)
    assert value.errors == (error,)
    # A reason is not an error and vice versa: cross-assignment fails.
    with pytest.raises(TypeError):
        _result(reasons=[error])
    with pytest.raises(TypeError):
        _result(errors=[reason])


def test_reason_requires_code_and_message() -> None:
    with pytest.raises((TypeError, ValueError)):
        ConstitutionPackageValidationReason("", "message")
    with pytest.raises((TypeError, ValueError)):
        ConstitutionPackageValidationReason("code", "")


def test_metadata_validates() -> None:
    assert _result(metadata={"k": "v"}).metadata == {"k": "v"}
    assert dict(_result().metadata) == {}
    with pytest.raises((TypeError, ValueError)):
        _result(metadata={"k": 1})


# ---------------------------------------------------------------------------
# Axis separation: no axis implies another
# ---------------------------------------------------------------------------


def test_axes_are_preserved_separately() -> None:
    value = _result(
        structural_status=_VALID,
        issuer_authority_status=AuthorityStatus.ACTIVE,
        trust_status=TrustResultStatus.TRUSTED,
        signature_status=_VALID,
    )
    # Distinct fields, distinct values - nothing collapsed into an aggregate verdict.
    assert value.structural_status is _VALID
    assert value.issuer_authority_status is AuthorityStatus.ACTIVE
    assert value.trust_status is TrustResultStatus.TRUSTED
    assert value.signature_status is _VALID


def test_no_aggregate_package_valid_boolean_or_decision_surface() -> None:
    value = _result(structural_status=_VALID, trust_status=TrustResultStatus.TRUSTED)
    for attribute in (
        "package_valid",
        "is_valid",
        "valid",
        "authorized",
        "allow",
        "deny",
        "authorize",
        "enforce",
        "escalate",
        "decide",
    ):
        assert not hasattr(value, attribute)


def test_result_has_no_validation_resolution_or_evaluation_surface() -> None:
    value = _result()
    for attribute in (
        "validate",
        "evaluate",
        "resolve",
        "canonicalize",
        "verify",
        "digest",
        "manifest",
        "sign",
        "compute",
        "load_rule_set",
    ):
        assert not hasattr(value, attribute)


def test_matched_material_is_preserved_verbatim_without_interpretation() -> None:
    authority = _authority_result()
    attestation = _attestation_result()
    trust = _trust_result()
    signature = _runtime_result()
    value = _result(
        matched_authority_results=[authority],
        matched_attestation_results=[attestation],
        matched_trust_results=[trust],
        signature_verification_results=[signature],
        canonicalization_result=signature,
        crl_rule_set_validation_result=signature,
    )
    # Exact objects carried through - resolving/validating/verifying nothing.
    assert value.matched_authority_results == (authority,)
    assert value.matched_attestation_results == (attestation,)
    assert value.matched_trust_results == (trust,)
    assert value.signature_verification_results == (signature,)
    assert value.canonicalization_result is signature
    assert value.crl_rule_set_validation_result is signature


def test_result_module_imports_no_validator_evaluator_or_io() -> None:
    import intentics.runtime._internal.constitution_package_validation_result as module

    for forbidden in (
        "DirectAttestationValidator",
        "DirectTrustPolicyEvaluator",
        "ConstitutionPackageRegistry",
        "ConstitutionPackageQuery",
        "socket",
        "urllib",
        "requests",
    ):
        assert forbidden not in vars(module)


# ---------------------------------------------------------------------------
# Neighbouring behavior invariance / no validator exists
# ---------------------------------------------------------------------------


def test_no_package_evaluator_exists() -> None:
    import intentics.runtime as runtime

    # (The direct package *validator* arrives in Sprint 55, the *canonicalizer* in
    # Sprint 56, the *digest* in Sprint 57, and the *manifest* in Sprint 58; no package
    # evaluator / signature-verifier exists yet.)
    for forbidden in (
        "ConstitutionPackageEvaluator",
        "ConstitutionPackageSignatureVerifier",
    ):
        assert forbidden not in runtime.__all__
        assert not hasattr(runtime, forbidden)


def test_only_intended_sprint54_symbols_exposed() -> None:
    import intentics.runtime as runtime

    result_symbols = {
        name
        for name in runtime.__all__
        if "ConstitutionPackageValidation" in name and "Input" not in name
    }
    assert result_symbols == {
        "ConstitutionPackageValidationResult",
        "ConstitutionPackageValidationReason",
        "ConstitutionPackageValidationStatus",
    }


def test_neighbouring_behavior_unchanged() -> None:
    from intentics.runtime import Attestation as _Attestation
    from intentics.runtime import (
        AttestationClaimType,
        AttestationPrincipalReference,
        AttestationSubjectReference,
        AttestationSubjectType,
        AttestationTrustStatus,
        AttestationValidationInput,
        ConstitutionPackage,
        ConstitutionPackageIssuerReference,
        ConstitutionPackageValidationInput,
        CRLRuleSet,
        DirectAttestationValidator,
    )

    assert AttestationTrustStatus is TrustResultStatus

    package = ConstitutionPackage(
        package_id="cpkg:onboarding",
        package_version="1.0.0",
        declared_purpose="purpose:onboarding",
        issuer_reference=ConstitutionPackageIssuerReference("prn:issuer:root"),
        canonicalization="intentics-canonical-json/1",
        boundaries=(),
        constraints=(),
        crl_rule_set=CRLRuleSet(),
    )
    # Sprint 53 input still constructs unchanged.
    input_value = ConstitutionPackageValidationInput(
        validation_id="val:0001",
        trace_id="trace:0001",
        constitution_package=package,
        declared_purpose="purpose:onboarding",
    )
    assert input_value.constitution_package is package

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
