"""Tests for pure RFC-0010 trust result status combination (Sprint 46).

These tests pin the trust precedence ``not_trusted > indeterminate > trusted`` over
already-known ``TrustResultStatus`` values: comparing, pairwise dominance, and
folding a sequence into the dominant status. Combination is **not evaluation**: the
helpers derive no status from policies, filters, grants, requirements, anchors,
attestations, authority, or signatures, and return a status that is neither
authorization nor an enforcement decision.

Consumers reach the helpers only through the public Runtime API; these tests import
them exactly as an application would.
"""

from __future__ import annotations

import pytest

from intentics.runtime import (
    TrustResultStatus,
    combine_trust_result_statuses,
    compare_trust_result_statuses,
    dominant_trust_result_status,
)

_TRUSTED = TrustResultStatus.TRUSTED
_NOT_TRUSTED = TrustResultStatus.NOT_TRUSTED
_INDETERMINATE = TrustResultStatus.INDETERMINATE


# ---------------------------------------------------------------------------
# Precedence order matches RFC-0010 exactly
# ---------------------------------------------------------------------------


def test_precedence_order_matches_rfc0010() -> None:
    # not_trusted > indeterminate > trusted
    assert compare_trust_result_statuses(_NOT_TRUSTED, _INDETERMINATE) > 0
    assert compare_trust_result_statuses(_INDETERMINATE, _TRUSTED) > 0
    assert compare_trust_result_statuses(_NOT_TRUSTED, _TRUSTED) > 0
    assert compare_trust_result_statuses(_TRUSTED, _NOT_TRUSTED) < 0
    assert compare_trust_result_statuses(_TRUSTED, _INDETERMINATE) < 0
    assert compare_trust_result_statuses(_INDETERMINATE, _NOT_TRUSTED) < 0


@pytest.mark.parametrize("status", list(TrustResultStatus))
def test_compare_equal_statuses_is_zero(status: TrustResultStatus) -> None:
    assert compare_trust_result_statuses(status, status) == 0


# ---------------------------------------------------------------------------
# Pairwise dominance
# ---------------------------------------------------------------------------


def test_not_trusted_dominates_indeterminate() -> None:
    assert dominant_trust_result_status(_NOT_TRUSTED, _INDETERMINATE) is _NOT_TRUSTED
    assert dominant_trust_result_status(_INDETERMINATE, _NOT_TRUSTED) is _NOT_TRUSTED


def test_not_trusted_dominates_trusted() -> None:
    assert dominant_trust_result_status(_NOT_TRUSTED, _TRUSTED) is _NOT_TRUSTED
    assert dominant_trust_result_status(_TRUSTED, _NOT_TRUSTED) is _NOT_TRUSTED


def test_indeterminate_dominates_trusted() -> None:
    assert dominant_trust_result_status(_INDETERMINATE, _TRUSTED) is _INDETERMINATE
    assert dominant_trust_result_status(_TRUSTED, _INDETERMINATE) is _INDETERMINATE


@pytest.mark.parametrize("status", list(TrustResultStatus))
def test_dominant_of_same_status_is_that_status(status: TrustResultStatus) -> None:
    assert dominant_trust_result_status(status, status) is status


# ---------------------------------------------------------------------------
# Sequence combination
# ---------------------------------------------------------------------------


def test_trusted_with_trusted_returns_trusted() -> None:
    assert combine_trust_result_statuses([_TRUSTED, _TRUSTED]) is _TRUSTED


def test_not_trusted_with_not_trusted_returns_not_trusted() -> None:
    assert combine_trust_result_statuses([_NOT_TRUSTED, _NOT_TRUSTED]) is _NOT_TRUSTED


def test_indeterminate_with_indeterminate_returns_indeterminate() -> None:
    assert (
        combine_trust_result_statuses([_INDETERMINATE, _INDETERMINATE])
        is _INDETERMINATE
    )


def test_sequence_containing_not_trusted_returns_not_trusted() -> None:
    assert (
        combine_trust_result_statuses([_TRUSTED, _INDETERMINATE, _NOT_TRUSTED])
        is _NOT_TRUSTED
    )
    assert (
        combine_trust_result_statuses([_NOT_TRUSTED, _TRUSTED, _TRUSTED])
        is _NOT_TRUSTED
    )


def test_sequence_with_indeterminate_and_trusted_returns_indeterminate() -> None:
    assert (
        combine_trust_result_statuses([_TRUSTED, _INDETERMINATE, _TRUSTED])
        is _INDETERMINATE
    )


def test_sequence_with_only_trusted_returns_trusted() -> None:
    assert combine_trust_result_statuses([_TRUSTED, _TRUSTED, _TRUSTED]) is _TRUSTED


def test_single_element_sequence_returns_that_element() -> None:
    for status in TrustResultStatus:
        assert combine_trust_result_statuses([status]) is status


def test_combine_accepts_tuple() -> None:
    assert combine_trust_result_statuses((_INDETERMINATE, _TRUSTED)) is _INDETERMINATE


# ---------------------------------------------------------------------------
# Empty-sequence behavior (documented: -> indeterminate)
# ---------------------------------------------------------------------------


def test_empty_sequence_returns_indeterminate() -> None:
    assert combine_trust_result_statuses([]) is _INDETERMINATE
    assert combine_trust_result_statuses(()) is _INDETERMINATE


# ---------------------------------------------------------------------------
# Invalid input fails clearly
# ---------------------------------------------------------------------------


def test_invalid_status_fails_clearly() -> None:
    with pytest.raises(TypeError):
        compare_trust_result_statuses("trusted", _TRUSTED)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        dominant_trust_result_status(_TRUSTED, "trusted")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        combine_trust_result_statuses([_TRUSTED, "trusted"])  # type: ignore[list-item]


def test_alias_is_accepted_as_canonical_status() -> None:
    from intentics.runtime import AttestationTrustStatus

    # Sprint 48: AttestationTrustStatus is now a compatibility alias to the canonical
    # TrustResultStatus, so its members ARE accepted (they are the same members).
    assert AttestationTrustStatus is TrustResultStatus
    assert (
        dominant_trust_result_status(AttestationTrustStatus.TRUSTED, _TRUSTED)
        is TrustResultStatus.TRUSTED
    )
    assert (
        combine_trust_result_statuses([AttestationTrustStatus.INDETERMINATE])
        is TrustResultStatus.INDETERMINATE
    )


def test_non_sequence_fails_clearly() -> None:
    with pytest.raises(TypeError):
        combine_trust_result_statuses(_TRUSTED)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        combine_trust_result_statuses("trusted")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Purity: no mutation, no hidden surface
# ---------------------------------------------------------------------------


def test_combine_does_not_mutate_input_sequence() -> None:
    statuses = [_TRUSTED, _NOT_TRUSTED, _INDETERMINATE]
    snapshot = list(statuses)
    combine_trust_result_statuses(statuses)
    assert statuses == snapshot


def test_helper_module_imports_no_policy_registry_or_clock() -> None:
    globals_ = combine_trust_result_statuses.__globals__
    for forbidden in (
        "datetime",
        "TrustPolicy",
        "TrustPolicyRegistry",
        "TrustEvaluationInput",
        "TrustEvaluationResult",
        "AttestationRegistry",
        "AuthorityRecordRegistry",
    ):
        assert forbidden not in globals_


# ---------------------------------------------------------------------------
# Combination is not authorization
# ---------------------------------------------------------------------------


def test_combination_returns_status_never_authorization() -> None:
    # Every combination yields a TrustResultStatus - never a bool/allow/deny.
    result = combine_trust_result_statuses([_TRUSTED, _TRUSTED])
    assert isinstance(result, TrustResultStatus)
    assert result is _TRUSTED  # trusted is a status, not an authorization grant
    assert combine_trust_result_statuses([_NOT_TRUSTED]) is _NOT_TRUSTED


# ---------------------------------------------------------------------------
# Vocabulary stability and neighbouring-behavior invariance
# ---------------------------------------------------------------------------


def test_vocabulary_and_neighbours_unchanged() -> None:
    from intentics.runtime import (
        Attestation,
        AttestationClaimType,
        AttestationLifecycleStatus,
        AttestationPrincipalReference,
        AttestationSubjectReference,
        AttestationSubjectType,
        AttestationTrustStatus,
        AttestationValidationInput,
        DirectAttestationValidator,
    )

    assert {status.value for status in TrustResultStatus} == {
        "trusted",
        "not_trusted",
        "indeterminate",
    }
    assert {status.value for status in AttestationTrustStatus} == {
        "trusted",
        "not_trusted",
        "indeterminate",
    }
    # Sprint 48: the two names denote the one canonical trust vocabulary.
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
