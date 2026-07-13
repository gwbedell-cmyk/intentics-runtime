"""Tests for the trust policy query mechanism (Sprint 43).

These tests pin *deterministic candidate selection* over ``TrustPolicy`` objects:
filtering by explicit fields (scalar equality, collection literal membership,
requirement-flag equality) with AND semantics, in source order - and **evaluating
nothing**. Querying candidates is not evaluating trust: no trusted/not_trusted/
indeterminate is computed, no precedence is applied, no anchor/grant is resolved, and
no accepted filter is applied as a trust gate.

Consumers reach the query only through the public Runtime API; these tests import it
exactly as an application would.
"""

from __future__ import annotations

import pytest

from intentics.runtime import (
    AttestationClaimType,
    AttestationSubjectType,
    TrustAnchorReference,
    TrustPolicy,
    TrustPolicyQuery,
    TrustPolicyQueryEngine,
    TrustPolicyRegistry,
    TrustPolicyRequirementSet,
)


def _policy(
    policy_id: str = "trust:0001",
    policy_version: str = "1",
    **overrides: object,
) -> TrustPolicy:
    fields: dict[str, object] = {
        "policy_id": policy_id,
        "policy_version": policy_version,
        "declared_purpose": "purpose:onboarding",
    }
    fields.update(overrides)
    return TrustPolicy(**fields)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Scalar-field filters
# ---------------------------------------------------------------------------


def test_query_by_policy_id() -> None:
    a, b = _policy(policy_id="trust:a"), _policy(policy_id="trust:b")
    engine = TrustPolicyQueryEngine([a, b])
    assert engine.run(TrustPolicyQuery(policy_id="trust:a")) == (a,)


def test_query_by_policy_version() -> None:
    a = _policy(policy_version="1")
    b = _policy(policy_id="trust:b", policy_version="2")
    engine = TrustPolicyQueryEngine([a, b])
    assert engine.run(TrustPolicyQuery(policy_version="2")) == (b,)


def test_query_by_policy_id_and_version() -> None:
    a = _policy(policy_version="1")
    b = _policy(policy_version="2")
    engine = TrustPolicyQueryEngine([a, b])
    result = engine.run(TrustPolicyQuery(policy_id="trust:0001", policy_version="2"))
    assert result == (b,)


def test_query_by_declared_purpose() -> None:
    a = _policy(declared_purpose="purpose:onboarding")
    b = _policy(policy_id="trust:b", declared_purpose="purpose:reporting")
    engine = TrustPolicyQueryEngine([a, b])
    assert engine.run(TrustPolicyQuery(declared_purpose="purpose:reporting")) == (b,)


def test_query_by_declared_jurisdiction_when_present() -> None:
    a = _policy(declared_jurisdiction="jur:eu")
    b = _policy(policy_id="trust:b")  # no declared_jurisdiction
    engine = TrustPolicyQueryEngine([a, b])
    assert engine.run(TrustPolicyQuery(declared_jurisdiction="jur:eu")) == (a,)
    # A policy with no declared_jurisdiction never matches a present filter.
    assert engine.run(TrustPolicyQuery(declared_jurisdiction="jur:us")) == ()


# ---------------------------------------------------------------------------
# Collection membership filters
# ---------------------------------------------------------------------------


def test_query_by_accepted_purpose_membership() -> None:
    a = _policy(accepted_purposes=["purpose:onboarding", "purpose:reporting"])
    b = _policy(policy_id="trust:b", accepted_purposes=["purpose:reporting"])
    c = _policy(policy_id="trust:c")  # accepted_purposes is None
    engine = TrustPolicyQueryEngine([a, b, c])
    assert engine.run(TrustPolicyQuery(accepted_purpose="purpose:onboarding")) == (a,)
    # Missing (None) collection never matches.
    assert c not in engine.run(TrustPolicyQuery(accepted_purpose="purpose:onboarding"))


def test_query_by_accepted_jurisdiction_membership() -> None:
    a = _policy(accepted_jurisdictions=["jur:eu"])
    engine = TrustPolicyQueryEngine([a])
    assert engine.run(TrustPolicyQuery(accepted_jurisdiction="jur:eu")) == (a,)
    assert engine.run(TrustPolicyQuery(accepted_jurisdiction="jur:us")) == ()


def test_query_by_accepted_subject_type_membership() -> None:
    a = _policy(accepted_subject_types=[AttestationSubjectType.AUTHORITY_RECORD])
    engine = TrustPolicyQueryEngine([a])
    assert engine.run(
        TrustPolicyQuery(accepted_subject_type=AttestationSubjectType.AUTHORITY_RECORD)
    ) == (a,)
    assert (
        engine.run(
            TrustPolicyQuery(
                accepted_subject_type=AttestationSubjectType.EVALUATION_RECORD
            )
        )
        == ()
    )


def test_query_by_accepted_claim_type_membership() -> None:
    a = _policy(accepted_claim_types=[AttestationClaimType.ISSUED_BY])
    engine = TrustPolicyQueryEngine([a])
    assert engine.run(
        TrustPolicyQuery(accepted_claim_type=AttestationClaimType.ISSUED_BY)
    ) == (a,)


def test_query_by_accepted_scope_membership() -> None:
    a = _policy(accepted_scopes=["scope:manifest"])
    engine = TrustPolicyQueryEngine([a])
    assert engine.run(TrustPolicyQuery(accepted_scope="scope:manifest")) == (a,)
    assert engine.run(TrustPolicyQuery(accepted_scope="scope:other")) == ()


def test_query_by_trusted_issuer_membership() -> None:
    a = _policy(trusted_issuers=["prn:issuer:root"])
    engine = TrustPolicyQueryEngine([a])
    assert engine.run(TrustPolicyQuery(trusted_issuer="prn:issuer:root")) == (a,)


def test_query_by_trusted_attestor_membership() -> None:
    a = _policy(trusted_attestors=["prn:attestor:root"])
    engine = TrustPolicyQueryEngine([a])
    assert engine.run(TrustPolicyQuery(trusted_attestor="prn:attestor:root")) == (a,)


def test_query_by_trusted_authority_reference_membership() -> None:
    a = _policy(trusted_authority_references=["auth:root:0001"])
    engine = TrustPolicyQueryEngine([a])
    assert engine.run(
        TrustPolicyQuery(trusted_authority_reference="auth:root:0001")
    ) == (a,)


def test_query_by_trust_anchor_opaque_reference_matching() -> None:
    anchor = TrustAnchorReference(anchor_id="anchor:root", anchor_type="root")
    other = TrustAnchorReference(anchor_id="anchor:other")
    a = _policy(trust_anchors=[anchor])
    engine = TrustPolicyQueryEngine([a])
    # Structural equality on the opaque locator (same id + type) matches.
    assert engine.run(
        TrustPolicyQuery(
            trust_anchor=TrustAnchorReference(
                anchor_id="anchor:root", anchor_type="root"
            )
        )
    ) == (a,)
    # A different anchor (or a differing opaque field) does not match.
    assert engine.run(TrustPolicyQuery(trust_anchor=other)) == ()
    assert (
        engine.run(
            TrustPolicyQuery(trust_anchor=TrustAnchorReference(anchor_id="anchor:root"))
        )
        == ()
    )


def test_empty_collection_does_not_match_membership() -> None:
    a = _policy(accepted_purposes=[])  # supplied but empty
    engine = TrustPolicyQueryEngine([a])
    assert engine.run(TrustPolicyQuery(accepted_purpose="purpose:onboarding")) == ()


# ---------------------------------------------------------------------------
# Requirement-flag filters
# ---------------------------------------------------------------------------


def test_query_by_requirement_flag() -> None:
    a = _policy(
        requirements=TrustPolicyRequirementSet(require_structural_validity=True)
    )
    b = _policy(
        policy_id="trust:b",
        requirements=TrustPolicyRequirementSet(require_structural_validity=False),
    )
    c = _policy(policy_id="trust:c")  # requirements is None
    engine = TrustPolicyQueryEngine([a, b, c])
    assert engine.run(TrustPolicyQuery(require_structural_validity=True)) == (a,)
    assert engine.run(TrustPolicyQuery(require_structural_validity=False)) == (b,)
    # A policy with no requirement set never matches a present requirement filter.
    result = engine.run(TrustPolicyQuery(require_structural_validity=True))
    assert c not in result


# ---------------------------------------------------------------------------
# AND semantics, ordering, empty query, no-match
# ---------------------------------------------------------------------------


def test_combined_filters_use_and_semantics() -> None:
    a = _policy(
        accepted_purposes=["purpose:onboarding"],
        trusted_issuers=["prn:issuer:root"],
    )
    b = _policy(
        policy_id="trust:b",
        accepted_purposes=["purpose:onboarding"],
        trusted_issuers=["prn:other"],
    )
    engine = TrustPolicyQueryEngine([a, b])
    result = engine.run(
        TrustPolicyQuery(
            accepted_purpose="purpose:onboarding",
            trusted_issuer="prn:issuer:root",
        )
    )
    assert result == (a,)


def test_empty_query_returns_all() -> None:
    a, b = _policy(policy_id="trust:a"), _policy(policy_id="trust:b")
    engine = TrustPolicyQueryEngine([a, b])
    query = TrustPolicyQuery()
    assert query.is_empty() is True
    assert engine.run(query) == (a, b)


def test_no_match_returns_empty_tuple() -> None:
    engine = TrustPolicyQueryEngine([_policy()])
    assert engine.run(TrustPolicyQuery(policy_id="trust:absent")) == ()


def test_query_preserves_source_order() -> None:
    a = _policy(policy_id="trust:a", declared_purpose="purpose:x")
    b = _policy(policy_id="trust:b", declared_purpose="purpose:x")
    c = _policy(policy_id="trust:c", declared_purpose="purpose:x")
    engine = TrustPolicyQueryEngine([a, b, c])
    assert engine.run(TrustPolicyQuery(declared_purpose="purpose:x")) == (a, b, c)


def test_engine_accepts_registry_source() -> None:
    a, b = _policy(policy_id="trust:a"), _policy(policy_id="trust:b")
    registry = TrustPolicyRegistry([a, b])
    engine = TrustPolicyQueryEngine(registry)
    assert engine.policies() == (a, b)
    assert engine.run(TrustPolicyQuery(policy_id="trust:b")) == (b,)


def test_engine_len_and_policies_snapshot() -> None:
    a = _policy()
    engine = TrustPolicyQueryEngine([a])
    assert len(engine) == 1
    assert engine.policies() == (a,)


# ---------------------------------------------------------------------------
# Invalid query / value / source
# ---------------------------------------------------------------------------


def test_unsupported_query_field_fails_clearly() -> None:
    with pytest.raises(TypeError):
        TrustPolicyQuery(unsupported_field="x")  # type: ignore[call-arg]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"policy_id": 123},
        {"policy_id": ""},
        {"accepted_purpose": ""},
        {"accepted_subject_type": "authority_record"},
        {"accepted_claim_type": AttestationSubjectType.AUTHORITY_RECORD},
        {"trust_anchor": "anchor:root"},
        {"require_structural_validity": "yes"},
    ],
)
def test_malformed_query_value_fails_clearly(kwargs: dict[str, object]) -> None:
    # Malformed values fail clearly: wrong type -> TypeError, empty string ->
    # ValueError.
    with pytest.raises((TypeError, ValueError)):
        TrustPolicyQuery(**kwargs)  # type: ignore[arg-type]


def test_empty_string_query_value_is_value_error() -> None:
    with pytest.raises(ValueError):
        TrustPolicyQuery(declared_purpose="")


def test_run_rejects_non_query() -> None:
    engine = TrustPolicyQueryEngine([_policy()])
    with pytest.raises(TypeError):
        engine.run("policy_id")  # type: ignore[arg-type]


def test_engine_rejects_non_policy_source() -> None:
    with pytest.raises(TypeError):
        TrustPolicyQueryEngine(["not-a-policy"])  # type: ignore[list-item]
    with pytest.raises(TypeError):
        TrustPolicyQueryEngine("trust:0001")  # type: ignore[arg-type]


def test_query_round_trips_to_dict() -> None:
    query = TrustPolicyQuery(
        policy_id="trust:0001",
        accepted_subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        accepted_claim_type=AttestationClaimType.ISSUED_BY,
        trust_anchor=TrustAnchorReference(anchor_id="anchor:root"),
        require_active_lifecycle=True,
    )
    data = query.to_dict()
    assert data["policy_id"] == "trust:0001"
    assert data["accepted_subject_type"] == "authority_record"
    assert data["accepted_claim_type"] == "issued_by"
    assert data["trust_anchor"] == {"anchor_id": "anchor:root", "anchor_type": None}
    assert data["require_active_lifecycle"] is True
    assert data["policy_version"] is None


# ---------------------------------------------------------------------------
# Candidate selection only: no evaluation, no trust, no inference
# ---------------------------------------------------------------------------


def test_query_returns_candidate_policies_only() -> None:
    a = _policy(trusted_issuers=["prn:issuer:root"])
    engine = TrustPolicyQueryEngine([a])
    result = engine.run(TrustPolicyQuery(trusted_issuer="prn:issuer:root"))
    # A match is the stored policy object, never a trust verdict.
    assert result == (a,)
    assert result[0] is a
    assert not hasattr(result[0], "trust_status")


def test_query_does_not_evaluate_or_infer_trust() -> None:
    engine = TrustPolicyQueryEngine([_policy()])
    for attribute in (
        "evaluate",
        "apply_precedence",
        "resolve",
        "resolve_anchor",
        "compose",
        "trust_status",
        "is_trusted",
        "decide",
    ):
        assert not hasattr(engine, attribute)


def test_grant_or_anchor_match_is_not_trust() -> None:
    anchor = TrustAnchorReference(anchor_id="anchor:root")
    a = _policy(trust_anchors=[anchor], trusted_issuers=["prn:issuer:root"])
    engine = TrustPolicyQueryEngine([a])
    # Matching on a grant/anchor selects a candidate; it produces no trust result.
    assert engine.run(TrustPolicyQuery(trust_anchor=anchor)) == (a,)
    assert engine.run(TrustPolicyQuery(trusted_issuer="prn:issuer:root")) == (a,)
    assert not hasattr(engine, "trust_status")


# ---------------------------------------------------------------------------
# Neighbouring behavior invariance
# ---------------------------------------------------------------------------


def test_vocabulary_and_validator_unchanged() -> None:
    from intentics.runtime import (
        Attestation,
        AttestationLifecycleStatus,
        AttestationPrincipalReference,
        AttestationSubjectReference,
        AttestationTrustStatus,
        AttestationValidationInput,
        DirectAttestationValidator,
        TrustResultStatus,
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
