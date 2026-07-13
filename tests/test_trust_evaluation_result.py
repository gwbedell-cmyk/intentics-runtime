"""Tests for the trust evaluation result (Sprint 45).

These tests pin the *output shape* a future trust evaluator returns: a
``TrustEvaluationResult`` carries one RFC-0010 ``TrustResultStatus`` for one policy
applied to one attestation judgment, plus the *considered* evidence and reasons kept
separate from errors - and **computes nothing**. Representing that an evaluator found
something trusted/not_trusted/indeterminate is not computing it; no precedence is
applied and no results are combined.

Consumers reach the result only through the public Runtime API; these tests import it
exactly as an application would.
"""

from __future__ import annotations

import pytest

from intentics.runtime import (
    RuntimeErrorDetail,
    TrustAnchorReference,
    TrustEvaluationReason,
    TrustEvaluationResult,
    TrustResultStatus,
)


def _result(**overrides: object) -> TrustEvaluationResult:
    fields: dict[str, object] = {
        "evaluation_id": "eval:0001",
        "trace_id": "trace:0001",
        "policy_id": "trust:0001",
        "policy_version": "1",
        "attestation_id": "att:0001",
        "attestation_version": "1",
        "trust_status": TrustResultStatus.INDETERMINATE,
    }
    fields.update(overrides)
    return TrustEvaluationResult(**fields)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Construction, required fields, round-trip
# ---------------------------------------------------------------------------


def test_valid_result_can_be_constructed() -> None:
    result = _result()
    assert result.trust_status is TrustResultStatus.INDETERMINATE
    assert result.matched_filters == ()
    assert result.matched_grants == ()
    assert result.satisfied_requirements == ()
    assert result.unsatisfied_requirements == ()
    assert result.unresolved_requirements == ()
    assert result.considered_trust_anchors == ()
    assert result.reasons == ()
    assert result.errors == ()
    assert dict(result.metadata) == {}


@pytest.mark.parametrize(
    "field",
    [
        "evaluation_id",
        "trace_id",
        "policy_id",
        "policy_version",
        "attestation_id",
        "attestation_version",
    ],
)
@pytest.mark.parametrize("bad", ["", 123, None])
def test_required_string_fields_are_required(field: str, bad: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _result(**{field: bad})


def test_full_result_round_trips_to_dict() -> None:
    anchor = TrustAnchorReference(anchor_id="anchor:root")
    reason = TrustEvaluationReason(code="grant_absent", message="no grant matched")
    error = RuntimeErrorDetail(code="malformed", message="bad attempt")
    result = _result(
        trust_status=TrustResultStatus.NOT_TRUSTED,
        matched_filters=["accepted_subject_type"],
        matched_grants=["trusted_issuer"],
        satisfied_requirements=["require_structural_validity"],
        unsatisfied_requirements=["require_active_lifecycle"],
        unresolved_requirements=["require_signature_verification"],
        considered_trust_anchors=[anchor],
        reasons=[reason],
        errors=[error],
        metadata={"note": "example"},
    )
    data = result.to_dict()
    assert data["trust_status"] == "not_trusted"
    assert data["matched_filters"] == ["accepted_subject_type"]
    assert data["matched_grants"] == ["trusted_issuer"]
    assert data["satisfied_requirements"] == ["require_structural_validity"]
    assert data["unsatisfied_requirements"] == ["require_active_lifecycle"]
    assert data["unresolved_requirements"] == ["require_signature_verification"]
    assert data["considered_trust_anchors"] == [
        {"anchor_id": "anchor:root", "anchor_type": None}
    ]
    assert data["reasons"] == [reason.to_dict()]
    assert data["errors"] == [error.to_dict()]
    assert data["metadata"] == {"note": "example"}


def test_result_is_immutable() -> None:
    result = _result()
    with pytest.raises((AttributeError, TypeError)):
        result.trust_status = TrustResultStatus.TRUSTED  # type: ignore[misc]


# ---------------------------------------------------------------------------
# trust_status vocabulary
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", list(TrustResultStatus))
def test_each_trust_status_accepted(status: TrustResultStatus) -> None:
    result = _result(trust_status=status)
    assert result.trust_status is status
    assert result.to_dict()["trust_status"] == status.value


def test_unsupported_trust_status_fails() -> None:
    with pytest.raises(TypeError):
        _result(trust_status="trusted")


def test_alias_trust_status_is_accepted() -> None:
    # Sprint 48: AttestationTrustStatus is a compatibility alias to the canonical
    # TrustResultStatus, so its members ARE accepted (they are the same members).
    from intentics.runtime import AttestationTrustStatus, TrustResultStatus

    result = _result(trust_status=AttestationTrustStatus.INDETERMINATE)
    assert result.trust_status is TrustResultStatus.INDETERMINATE


# ---------------------------------------------------------------------------
# Considered-evidence fields
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "field",
    [
        "matched_filters",
        "matched_grants",
        "satisfied_requirements",
        "unsatisfied_requirements",
        "unresolved_requirements",
    ],
)
def test_string_collection_validation(field: str) -> None:
    assert getattr(_result(**{field: ["a", "b"]}), field) == ("a", "b")
    with pytest.raises(TypeError):
        _result(**{field: "a"})  # a bare str is not a sequence-of-str
    with pytest.raises((TypeError, ValueError)):
        _result(**{field: [""]})
    with pytest.raises((TypeError, ValueError)):
        _result(**{field: [123]})


def test_considered_trust_anchors_validation() -> None:
    anchor = TrustAnchorReference(anchor_id="anchor:root")
    assert _result(considered_trust_anchors=[anchor]).considered_trust_anchors == (
        anchor,
    )
    with pytest.raises(TypeError):
        _result(considered_trust_anchors=["anchor:root"])


def test_reasons_validation() -> None:
    reason = TrustEvaluationReason(code="c", message="m")
    assert _result(reasons=[reason]).reasons == (reason,)
    with pytest.raises(TypeError):
        _result(reasons=[RuntimeErrorDetail(code="x", message="y")])
    with pytest.raises(TypeError):
        _result(reasons="reason")


def test_reason_code_and_message_required() -> None:
    with pytest.raises((TypeError, ValueError)):
        TrustEvaluationReason(code="", message="m")
    with pytest.raises((TypeError, ValueError)):
        TrustEvaluationReason(code="c", message="")


def test_errors_validation() -> None:
    error = RuntimeErrorDetail(code="x", message="y")
    assert _result(errors=[error]).errors == (error,)
    with pytest.raises(TypeError):
        _result(errors=[TrustEvaluationReason(code="c", message="m")])


def test_metadata_validation() -> None:
    assert _result(metadata={"k": "v"}).metadata["k"] == "v"
    with pytest.raises(TypeError):
        _result(metadata={"k": 1})


# ---------------------------------------------------------------------------
# Reasons vs errors separation
# ---------------------------------------------------------------------------


def test_reasons_and_errors_remain_separate() -> None:
    reason = TrustEvaluationReason(code="not_trusted_filter", message="out of filter")
    error = RuntimeErrorDetail(code="malformed", message="bad")
    result = _result(reasons=[reason], errors=[error])
    assert result.reasons == (reason,)
    assert result.errors == (error,)
    assert type(result.reasons[0]) is TrustEvaluationReason
    assert type(result.errors[0]) is RuntimeErrorDetail


# ---------------------------------------------------------------------------
# Representation only: preserves without computing / resolving
# ---------------------------------------------------------------------------


def test_result_preserves_status_without_computing() -> None:
    # The status is whatever was recorded; nothing derives it.
    result = _result(trust_status=TrustResultStatus.TRUSTED)
    assert result.trust_status is TrustResultStatus.TRUSTED
    for attribute in ("evaluate", "apply_precedence", "combine", "decide"):
        assert not hasattr(result, attribute)


def test_result_preserves_considered_evidence_without_computing() -> None:
    result = _result(
        matched_filters=["accepted_scope"],
        matched_grants=["trusted_attestor"],
        satisfied_requirements=["require_declared_purpose"],
    )
    # The recorded evidence is data, exactly as supplied.
    assert result.matched_filters == ("accepted_scope",)
    assert result.matched_grants == ("trusted_attestor",)
    assert result.satisfied_requirements == ("require_declared_purpose",)


def test_result_preserves_anchors_without_resolving() -> None:
    anchor = TrustAnchorReference(anchor_id="anchor:root", anchor_type="root")
    result = _result(considered_trust_anchors=[anchor])
    stored = result.considered_trust_anchors[0]
    assert stored is anchor
    assert stored.anchor_id == "anchor:root"


# ---------------------------------------------------------------------------
# No precedence, no combination, no composition
# ---------------------------------------------------------------------------


def test_no_precedence_or_combination_surface() -> None:
    result = _result()
    for attribute in (
        "apply_precedence",
        "dominant",
        "combine",
        "compose",
        "merge",
    ):
        assert not hasattr(result, attribute)


def test_result_does_not_combine_or_compose() -> None:
    # The result object itself combines and composes nothing (pure carrier). Pure
    # status-combination helpers exist separately as of Sprint 46, but multi-policy
    # composition remains deferred and absent from the public API.
    import intentics.runtime as runtime

    result = _result()
    for attribute in ("combine", "compose", "merge", "apply_precedence"):
        assert not hasattr(result, attribute)
    for name in runtime.__all__:
        assert not ("trust" in name.lower() and "compose" in name.lower())


# ---------------------------------------------------------------------------
# trusted / grant / anchor / structural validity are not authorization/trust
# ---------------------------------------------------------------------------


def test_trusted_is_not_authorization() -> None:
    result = _result(trust_status=TrustResultStatus.TRUSTED)
    data = result.to_dict()
    for forbidden in ("authorized", "allow", "deny", "decision", "grant"):
        assert forbidden not in data
    for attribute in ("authorize", "allow", "deny", "is_authorized"):
        assert not hasattr(result, attribute)


def test_grant_presence_is_not_authorization() -> None:
    result = _result(
        trust_status=TrustResultStatus.TRUSTED, matched_grants=["trusted_issuer"]
    )
    assert result.matched_grants == ("trusted_issuer",)
    assert not hasattr(result, "authorize")
    assert "authorized" not in result.to_dict()


def test_anchor_presence_is_not_trust_or_authorization() -> None:
    result = _result(
        trust_status=TrustResultStatus.INDETERMINATE,
        considered_trust_anchors=[TrustAnchorReference(anchor_id="anchor:root")],
    )
    # A considered anchor does not upgrade the status or authorize anything.
    assert result.trust_status is TrustResultStatus.INDETERMINATE
    assert "authorized" not in result.to_dict()


def test_structural_validity_is_not_trust() -> None:
    # A well-formed result with an indeterminate status is not thereby trusted.
    result = _result(trust_status=TrustResultStatus.INDETERMINATE)
    assert result.trust_status is TrustResultStatus.INDETERMINATE
    assert not hasattr(result, "is_trusted")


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
