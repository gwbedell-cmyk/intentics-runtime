"""Tests for the direct trust policy evaluator (Sprint 47).

These tests pin the *first trust evaluator behavior*: mapping a closed
``TrustEvaluationInput`` into a ``TrustEvaluationResult`` under RFC-0010 - accepted
filters as closed gates, positive grants as required trust evidence, required material
against admitted material only - reconciled by ``combine_trust_result_statuses``. It
reads only the input: no registry/query/resolver/clock, no anchor/reference
resolution, no attestation validation, no signature verification, no authority
resolution, no composition, no authorization.

Consumers reach the evaluator only through the public Runtime API; these tests import
it exactly as an application would.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from intentics.runtime import (
    AttestationClaimType,
    AttestationLifecycleStatus,
    AttestationStructuralStatus,
    AttestationSubjectType,
    AttestationTrustStatus,
    AttestationValidationResult,
    AuthorityStatus,
    DirectTrustPolicyEvaluator,
    ResultStatus,
    RuntimeErrorDetail,
    RuntimeResult,
    TrustAnchorReference,
    TrustEvaluationInput,
    TrustEvaluationResult,
    TrustPolicy,
    TrustPolicyRequirementSet,
    TrustResultStatus,
)

_T = datetime(2026, 7, 8, tzinfo=timezone.utc)


def _validation_result(
    structural: AttestationStructuralStatus = AttestationStructuralStatus.VALID,
    lifecycle: AttestationLifecycleStatus = AttestationLifecycleStatus.ACTIVE,
    authority: AuthorityStatus = AuthorityStatus.INDETERMINATE,
) -> AttestationValidationResult:
    return AttestationValidationResult(
        validation_id="val:0001",
        trace_id="trace:0001",
        attestation_id="att:0001",
        attestation_version="1",
        structural_status=structural,
        lifecycle_status=lifecycle,
        attestor_authority_status=authority,
        trust_status=AttestationTrustStatus.INDETERMINATE,
    )


def _policy(**overrides: object) -> TrustPolicy:
    fields: dict[str, object] = {
        "policy_id": "trust:0001",
        "policy_version": "1",
        "declared_purpose": "purpose:onboarding",
    }
    fields.update(overrides)
    return TrustPolicy(**fields)  # type: ignore[arg-type]


def _input(policy: TrustPolicy, **overrides: object) -> TrustEvaluationInput:
    fields: dict[str, object] = {
        "evaluation_id": "eval:0001",
        "trace_id": "trace:0001",
        "trust_policy": policy,
        "attestation_validation_result": _validation_result(),
        "declared_purpose": "purpose:onboarding",
    }
    fields.update(overrides)
    return TrustEvaluationInput(**fields)  # type: ignore[arg-type]


def _evaluate(policy: TrustPolicy, **overrides: object) -> TrustEvaluationResult:
    return DirectTrustPolicyEvaluator().evaluate(_input(policy, **overrides))


def _codes(result: TrustEvaluationResult) -> set[str]:
    return {reason.code for reason in result.reasons}


# ---------------------------------------------------------------------------
# Result production
# ---------------------------------------------------------------------------


def test_valid_input_produces_result() -> None:
    result = _evaluate(_policy())
    assert isinstance(result, TrustEvaluationResult)
    assert result.evaluation_id == "eval:0001"
    assert result.policy_id == "trust:0001"
    assert result.attestation_id == "att:0001"


def test_evaluator_rejects_non_input() -> None:
    with pytest.raises(TypeError):
        DirectTrustPolicyEvaluator().evaluate("eval:0001")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Accepted filters
# ---------------------------------------------------------------------------


def test_accepted_purpose_match_records_matched_filter() -> None:
    result = _evaluate(
        _policy(accepted_purposes=["purpose:onboarding"], trusted_issuers=["prn:i"]),
        issuer_reference="prn:i",
    )
    assert "accepted_purpose" in result.matched_filters
    assert result.trust_status is TrustResultStatus.TRUSTED


def test_accepted_purpose_mismatch_is_not_trusted() -> None:
    result = _evaluate(_policy(accepted_purposes=["purpose:other"]))
    assert result.trust_status is TrustResultStatus.NOT_TRUSTED
    assert "accepted_purpose_mismatch" in _codes(result)


def test_accepted_jurisdiction_present_but_input_missing_is_indeterminate() -> None:
    result = _evaluate(_policy(accepted_jurisdictions=["jur:eu"]))  # input has none
    assert result.trust_status is TrustResultStatus.INDETERMINATE
    assert "accepted_jurisdiction_input_missing" in _codes(result)


def test_accepted_jurisdiction_match_records_matched_filter() -> None:
    result = _evaluate(
        _policy(accepted_jurisdictions=["jur:eu"], trusted_issuers=["prn:i"]),
        declared_jurisdiction="jur:eu",
        issuer_reference="prn:i",
    )
    assert "accepted_jurisdiction" in result.matched_filters
    assert result.trust_status is TrustResultStatus.TRUSTED


def test_accepted_jurisdiction_mismatch_is_not_trusted() -> None:
    result = _evaluate(
        _policy(accepted_jurisdictions=["jur:eu"]), declared_jurisdiction="jur:us"
    )
    assert result.trust_status is TrustResultStatus.NOT_TRUSTED
    assert "accepted_jurisdiction_mismatch" in _codes(result)


def test_accepted_subject_type_match_and_mismatch() -> None:
    match = _evaluate(
        _policy(
            accepted_subject_types=[AttestationSubjectType.AUTHORITY_RECORD],
            trusted_issuers=["prn:i"],
        ),
        subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        issuer_reference="prn:i",
    )
    assert "accepted_subject_type" in match.matched_filters
    assert match.trust_status is TrustResultStatus.TRUSTED

    mismatch = _evaluate(
        _policy(accepted_subject_types=[AttestationSubjectType.AUTHORITY_RECORD]),
        subject_type=AttestationSubjectType.EVALUATION_RECORD,
    )
    assert mismatch.trust_status is TrustResultStatus.NOT_TRUSTED
    assert "accepted_subject_type_mismatch" in _codes(mismatch)


def test_accepted_claim_type_match_and_mismatch() -> None:
    match = _evaluate(
        _policy(
            accepted_claim_types=[AttestationClaimType.ISSUED_BY],
            trusted_issuers=["prn:i"],
        ),
        claim_type=AttestationClaimType.ISSUED_BY,
        issuer_reference="prn:i",
    )
    assert "accepted_claim_type" in match.matched_filters
    mismatch = _evaluate(
        _policy(accepted_claim_types=[AttestationClaimType.ISSUED_BY]),
        claim_type=AttestationClaimType.REVOKES,
    )
    assert mismatch.trust_status is TrustResultStatus.NOT_TRUSTED
    assert "accepted_claim_type_mismatch" in _codes(mismatch)


def test_accepted_scope_match_and_mismatch() -> None:
    match = _evaluate(
        _policy(accepted_scopes=["scope:manifest"], trusted_issuers=["prn:i"]),
        claim_scope="scope:manifest",
        issuer_reference="prn:i",
    )
    assert "accepted_scope" in match.matched_filters
    mismatch = _evaluate(
        _policy(accepted_scopes=["scope:manifest"]), claim_scope="scope:other"
    )
    assert mismatch.trust_status is TrustResultStatus.NOT_TRUSTED
    assert "accepted_scope_mismatch" in _codes(mismatch)


def test_missing_accepted_collection_does_not_constrain() -> None:
    # No accepted_* on the policy; a matching grant reaches trusted.
    result = _evaluate(_policy(trusted_issuers=["prn:i"]), issuer_reference="prn:i")
    assert result.matched_filters == ()
    assert result.trust_status is TrustResultStatus.TRUSTED


def test_empty_accepted_collection_with_present_input_fails() -> None:
    # Present-but-empty accepts nothing: a present input value fails the gate.
    result = _evaluate(_policy(accepted_purposes=[]))
    assert result.trust_status is TrustResultStatus.NOT_TRUSTED
    assert "accepted_purpose_mismatch" in _codes(result)


def test_empty_accepted_collection_with_missing_input_is_indeterminate() -> None:
    result = _evaluate(_policy(accepted_jurisdictions=[]))  # input has no jurisdiction
    assert result.trust_status is TrustResultStatus.INDETERMINATE
    assert "accepted_jurisdiction_input_missing" in _codes(result)


# ---------------------------------------------------------------------------
# Positive trust grants
# ---------------------------------------------------------------------------


def test_trusted_issuer_match_records_matched_grant() -> None:
    result = _evaluate(_policy(trusted_issuers=["prn:i"]), issuer_reference="prn:i")
    assert "trusted_issuer" in result.matched_grants
    assert result.trust_status is TrustResultStatus.TRUSTED


def test_trusted_attestor_match_records_matched_grant() -> None:
    result = _evaluate(_policy(trusted_attestors=["prn:a"]), attestor_reference="prn:a")
    assert "trusted_attestor" in result.matched_grants


def test_trusted_authority_reference_match_records_matched_grant() -> None:
    result = _evaluate(
        _policy(trusted_authority_references=["auth:0001"]),
        attestor_authority_reference="auth:0001",
    )
    assert "trusted_authority_reference" in result.matched_grants


def test_trust_anchor_match_records_grant_and_considered_anchor() -> None:
    anchor = TrustAnchorReference(anchor_id="anchor:root", anchor_type="root")
    result = _evaluate(
        _policy(trust_anchors=[anchor]),
        trust_anchor_references=[anchor],
    )
    assert "trust_anchor" in result.matched_grants
    assert anchor in result.considered_trust_anchors
    assert result.trust_status is TrustResultStatus.TRUSTED


def test_trust_anchor_uses_full_structural_equality() -> None:
    policy_anchor = TrustAnchorReference(anchor_id="anchor:root", anchor_type="root")
    # A differing anchor_type is not the same anchor -> no match -> indeterminate.
    result = _evaluate(
        _policy(trust_anchors=[policy_anchor]),
        trust_anchor_references=[TrustAnchorReference(anchor_id="anchor:root")],
    )
    assert "trust_anchor" not in result.matched_grants
    assert result.trust_status is TrustResultStatus.INDETERMINATE
    # The admitted anchor was still *considered*.
    assert result.considered_trust_anchors == (
        TrustAnchorReference(anchor_id="anchor:root"),
    )


def test_grant_category_present_but_no_match_is_indeterminate() -> None:
    result = _evaluate(_policy(trusted_issuers=["prn:i"]), issuer_reference="prn:other")
    assert result.trust_status is TrustResultStatus.INDETERMINATE
    assert "no_positive_grant_matched" in _codes(result)


def test_no_positive_grant_category_is_indeterminate() -> None:
    result = _evaluate(_policy())  # nothing is trusted by default
    assert result.trust_status is TrustResultStatus.INDETERMINATE
    assert "no_positive_grant_category" in _codes(result)


def test_grant_presence_alone_is_not_trust_without_input_match() -> None:
    # Policy names a grant but no admitted input value is provided.
    result = _evaluate(_policy(trusted_issuers=["prn:i"]))
    assert result.matched_grants == ()
    assert result.trust_status is TrustResultStatus.INDETERMINATE


# ---------------------------------------------------------------------------
# Precedence between families
# ---------------------------------------------------------------------------


def test_filter_failure_dominates_grant_match() -> None:
    result = _evaluate(
        _policy(accepted_purposes=["purpose:other"], trusted_issuers=["prn:i"]),
        issuer_reference="prn:i",
    )
    assert result.trust_status is TrustResultStatus.NOT_TRUSTED
    assert "trusted_issuer" in result.matched_grants  # grant still recorded


def test_unsatisfied_requirement_dominates_grant_match() -> None:
    result = _evaluate(
        _policy(
            trusted_issuers=["prn:i"],
            requirements=TrustPolicyRequirementSet(require_structural_validity=True),
        ),
        issuer_reference="prn:i",
        attestation_validation_result=_validation_result(
            structural=AttestationStructuralStatus.INVALID
        ),
    )
    assert result.trust_status is TrustResultStatus.NOT_TRUSTED
    assert "require_structural_validity" in result.unsatisfied_requirements


def test_unresolved_requirement_is_indeterminate_without_not_trusted() -> None:
    result = _evaluate(
        _policy(
            trusted_issuers=["prn:i"],
            requirements=TrustPolicyRequirementSet(require_declared_jurisdiction=True),
        ),
        issuer_reference="prn:i",  # grant matches, but jurisdiction missing
    )
    assert result.trust_status is TrustResultStatus.INDETERMINATE
    assert "require_declared_jurisdiction" in result.unresolved_requirements


def test_all_pass_yields_trusted() -> None:
    result = _evaluate(
        _policy(
            accepted_purposes=["purpose:onboarding"],
            trusted_issuers=["prn:i"],
            requirements=TrustPolicyRequirementSet(
                require_structural_validity=True, require_declared_purpose=True
            ),
        ),
        issuer_reference="prn:i",
    )
    assert result.trust_status is TrustResultStatus.TRUSTED
    assert "accepted_purpose" in result.matched_filters
    assert "trusted_issuer" in result.matched_grants
    assert "require_structural_validity" in result.satisfied_requirements


# ---------------------------------------------------------------------------
# Required material: signature
# ---------------------------------------------------------------------------


def _require(**flags: bool) -> TrustPolicyRequirementSet:
    return TrustPolicyRequirementSet(**flags)


def test_require_signature_verification_satisfied() -> None:
    sig = RuntimeResult(
        status=ResultStatus.SUCCESS, trace_id="trace:0001", created_at=_T
    )
    result = _evaluate(
        _policy(
            trusted_issuers=["prn:i"],
            requirements=_require(require_signature_verification=True),
        ),
        issuer_reference="prn:i",
        signature_verification_result=sig,
    )
    assert "require_signature_verification" in result.satisfied_requirements
    assert result.trust_status is TrustResultStatus.TRUSTED


def test_require_signature_verification_unsatisfied_on_failure() -> None:
    sig = RuntimeResult(
        status=ResultStatus.FAILURE,
        trace_id="trace:0001",
        created_at=_T,
        error=RuntimeErrorDetail(code="bad", message="failed"),
    )
    result = _evaluate(
        _policy(requirements=_require(require_signature_verification=True)),
        signature_verification_result=sig,
    )
    assert "require_signature_verification" in result.unsatisfied_requirements
    assert result.trust_status is TrustResultStatus.NOT_TRUSTED


def test_require_signature_verification_unresolved_when_missing() -> None:
    result = _evaluate(
        _policy(requirements=_require(require_signature_verification=True))
    )
    assert "require_signature_verification" in result.unresolved_requirements
    assert result.trust_status is TrustResultStatus.INDETERMINATE


# ---------------------------------------------------------------------------
# Required material: attestor authority
# ---------------------------------------------------------------------------


def test_require_attestor_authority_satisfied_by_active() -> None:
    result = _evaluate(
        _policy(
            trusted_issuers=["prn:i"],
            requirements=_require(require_attestor_authority=True),
        ),
        issuer_reference="prn:i",
        attestation_validation_result=_validation_result(
            authority=AuthorityStatus.ACTIVE
        ),
    )
    assert "require_attestor_authority" in result.satisfied_requirements
    assert result.trust_status is TrustResultStatus.TRUSTED


@pytest.mark.parametrize(
    "status",
    [AuthorityStatus.REVOKED, AuthorityStatus.SUSPENDED, AuthorityStatus.EXPIRED],
)
def test_require_attestor_authority_unsatisfied(status: AuthorityStatus) -> None:
    result = _evaluate(
        _policy(requirements=_require(require_attestor_authority=True)),
        attestation_validation_result=_validation_result(authority=status),
    )
    assert "require_attestor_authority" in result.unsatisfied_requirements
    assert result.trust_status is TrustResultStatus.NOT_TRUSTED


def test_require_attestor_authority_unresolved_by_indeterminate() -> None:
    result = _evaluate(
        _policy(requirements=_require(require_attestor_authority=True)),
        attestation_validation_result=_validation_result(
            authority=AuthorityStatus.INDETERMINATE
        ),
    )
    assert "require_attestor_authority" in result.unresolved_requirements
    assert result.trust_status is TrustResultStatus.INDETERMINATE


# ---------------------------------------------------------------------------
# Required material: lifecycle
# ---------------------------------------------------------------------------


def test_require_active_lifecycle_satisfied_by_active() -> None:
    result = _evaluate(
        _policy(
            trusted_issuers=["prn:i"],
            requirements=_require(require_active_lifecycle=True),
        ),
        issuer_reference="prn:i",
        attestation_validation_result=_validation_result(
            lifecycle=AttestationLifecycleStatus.ACTIVE
        ),
    )
    assert "require_active_lifecycle" in result.satisfied_requirements


@pytest.mark.parametrize(
    "status",
    [
        AttestationLifecycleStatus.EXPIRED,
        AttestationLifecycleStatus.WITHDRAWN,
        AttestationLifecycleStatus.SUPERSEDED,
    ],
)
def test_require_active_lifecycle_unsatisfied(
    status: AttestationLifecycleStatus,
) -> None:
    result = _evaluate(
        _policy(requirements=_require(require_active_lifecycle=True)),
        attestation_validation_result=_validation_result(lifecycle=status),
    )
    assert "require_active_lifecycle" in result.unsatisfied_requirements
    assert result.trust_status is TrustResultStatus.NOT_TRUSTED


def test_require_active_lifecycle_unresolved_by_indeterminate() -> None:
    result = _evaluate(
        _policy(requirements=_require(require_active_lifecycle=True)),
        attestation_validation_result=_validation_result(
            lifecycle=AttestationLifecycleStatus.INDETERMINATE
        ),
    )
    assert "require_active_lifecycle" in result.unresolved_requirements


# ---------------------------------------------------------------------------
# Required material: structural validity, purpose, jurisdiction
# ---------------------------------------------------------------------------


def test_require_structural_validity_dispositions() -> None:
    valid = _evaluate(
        _policy(
            trusted_issuers=["prn:i"],
            requirements=_require(require_structural_validity=True),
        ),
        issuer_reference="prn:i",
    )
    assert "require_structural_validity" in valid.satisfied_requirements

    invalid = _evaluate(
        _policy(requirements=_require(require_structural_validity=True)),
        attestation_validation_result=_validation_result(
            structural=AttestationStructuralStatus.INVALID
        ),
    )
    assert "require_structural_validity" in invalid.unsatisfied_requirements

    indeterminate = _evaluate(
        _policy(requirements=_require(require_structural_validity=True)),
        attestation_validation_result=_validation_result(
            structural=AttestationStructuralStatus.INDETERMINATE
        ),
    )
    assert "require_structural_validity" in indeterminate.unresolved_requirements


def test_require_declared_purpose_satisfied() -> None:
    result = _evaluate(
        _policy(
            trusted_issuers=["prn:i"],
            requirements=_require(require_declared_purpose=True),
        ),
        issuer_reference="prn:i",
    )
    assert "require_declared_purpose" in result.satisfied_requirements


def test_require_declared_jurisdiction_satisfied_and_unresolved() -> None:
    satisfied = _evaluate(
        _policy(
            trusted_issuers=["prn:i"],
            requirements=_require(require_declared_jurisdiction=True),
        ),
        issuer_reference="prn:i",
        declared_jurisdiction="jur:eu",
    )
    assert "require_declared_jurisdiction" in satisfied.satisfied_requirements

    unresolved = _evaluate(
        _policy(requirements=_require(require_declared_jurisdiction=True))
    )
    assert "require_declared_jurisdiction" in unresolved.unresolved_requirements
    assert unresolved.trust_status is TrustResultStatus.INDETERMINATE


# ---------------------------------------------------------------------------
# Evidence tokens, reasons/errors, no authorization
# ---------------------------------------------------------------------------


def test_evidence_fields_use_string_tokens() -> None:
    result = _evaluate(
        _policy(
            accepted_purposes=["purpose:onboarding"],
            trusted_issuers=["prn:i"],
            requirements=_require(require_structural_validity=True),
        ),
        issuer_reference="prn:i",
    )
    for token in (
        *result.matched_filters,
        *result.matched_grants,
        *result.satisfied_requirements,
    ):
        assert isinstance(token, str)


def test_reasons_populated_and_errors_separate() -> None:
    result = _evaluate(_policy(accepted_purposes=["purpose:other"]))
    assert len(result.reasons) >= 1
    assert result.errors == ()


def test_trusted_is_not_authorization() -> None:
    result = _evaluate(_policy(trusted_issuers=["prn:i"]), issuer_reference="prn:i")
    assert result.trust_status is TrustResultStatus.TRUSTED
    data = result.to_dict()
    for forbidden in ("authorized", "allow", "deny", "decision"):
        assert forbidden not in data
    for attribute in ("authorize", "allow", "deny", "enforce", "escalate"):
        assert not hasattr(DirectTrustPolicyEvaluator(), attribute)


def test_not_trusted_is_not_enforcement_denial() -> None:
    result = _evaluate(_policy(accepted_purposes=["purpose:other"]))
    assert result.trust_status is TrustResultStatus.NOT_TRUSTED
    assert "deny" not in result.to_dict()


def test_policy_existence_alone_is_not_trust() -> None:
    # A bare policy with no grants is never trusted merely by existing.
    result = _evaluate(_policy())
    assert result.trust_status is not TrustResultStatus.TRUSTED


# ---------------------------------------------------------------------------
# Closed / pure: no resolution, no registry, no clock, no mutation
# ---------------------------------------------------------------------------


def test_evaluator_module_reads_no_registry_resolver_or_clock() -> None:
    globals_ = DirectTrustPolicyEvaluator.evaluate.__globals__
    for forbidden in (
        "datetime",
        "TrustPolicyRegistry",
        "TrustPolicyQueryEngine",
        "AttestationRegistry",
        "AttestationQueryEngine",
        "AuthorityRecordRegistry",
        "DirectAuthorityResolver",
        "CoverageAwareAuthorityResolver",
        "DirectAttestationValidator",
    ):
        assert forbidden not in globals_


def test_evaluator_does_not_mutate_inputs() -> None:
    anchor = TrustAnchorReference(anchor_id="anchor:root")
    policy = _policy(trust_anchors=[anchor], trusted_issuers=["prn:i"])
    validation_result = _validation_result()
    support = _validation_result()
    evaluation_input = _input(
        policy,
        attestation_validation_result=validation_result,
        trust_anchor_references=[anchor],
        supporting_attestation_validation_results=[support],
        issuer_reference="prn:i",
    )
    DirectTrustPolicyEvaluator().evaluate(evaluation_input)
    assert evaluation_input.trust_policy is policy
    assert policy.trust_anchors == (anchor,)
    assert policy.trusted_issuers == ("prn:i",)
    assert evaluation_input.attestation_validation_result is validation_result
    assert evaluation_input.supporting_attestation_validation_results == (support,)
    assert evaluation_input.trust_anchor_references == (anchor,)


# ---------------------------------------------------------------------------
# Neighbouring behavior invariance
# ---------------------------------------------------------------------------


def test_vocabulary_and_validator_unchanged() -> None:
    from intentics.runtime import (
        Attestation,
        AttestationPrincipalReference,
        AttestationSubjectReference,
        AttestationValidationInput,
        DirectAttestationValidator,
    )

    assert {status.value for status in TrustResultStatus} == {
        "trusted",
        "not_trusted",
        "indeterminate",
    }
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
    result = DirectAttestationValidator().validate(
        AttestationValidationInput(
            validation_id="val:0001",
            trace_id="trace:0001",
            attestation=attestation,
            declared_purpose="purpose:onboarding",
        )
    )
    assert result.trust_status is AttestationTrustStatus.INDETERMINATE
