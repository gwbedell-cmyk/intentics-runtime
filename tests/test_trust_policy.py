"""Tests for the RFC-0010 trust policy object model (Sprint 41).

These tests pin the *descriptive* trust-policy structures: that a valid
``TrustPolicy`` can be constructed and structurally validated, that its identity is
``(policy_id, policy_version)``, that the three constraint families (closed accepted
filters, positive trust grants, required material) are modeled, and - crucially -
that **nothing is evaluated**: no trusted/not_trusted/indeterminate is computed, no
precedence is applied, and policy existence is not trust.

Consumers reach these types only through the public Runtime API; these tests import
them exactly as an application would.
"""

from __future__ import annotations

import pytest

from intentics.runtime import (
    AttestationClaimType,
    AttestationLifecycleStatus,
    AttestationSubjectType,
    DirectAttestationValidator,
    TrustAnchorReference,
    TrustPolicy,
    TrustPolicyRequirementSet,
    TrustResultStatus,
)


def _policy(**overrides: object) -> TrustPolicy:
    fields: dict[str, object] = {
        "policy_id": "trust:0001",
        "policy_version": "1",
        "declared_purpose": "purpose:onboarding",
    }
    fields.update(overrides)
    return TrustPolicy(**fields)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Construction, identity, round-trip
# ---------------------------------------------------------------------------


def test_valid_policy_can_be_constructed() -> None:
    policy = _policy()
    assert policy.policy_id == "trust:0001"
    assert policy.policy_version == "1"
    assert policy.declared_purpose == "purpose:onboarding"
    assert policy.declared_jurisdiction is None


def test_policy_identity_is_id_and_version() -> None:
    policy = _policy(policy_id="trust:9", policy_version="3")
    assert policy.identity == ("trust:9", "3")


def test_full_policy_round_trips_to_dict() -> None:
    policy = _policy(
        declared_jurisdiction="jur:eu",
        accepted_purposes=["purpose:onboarding"],
        accepted_jurisdictions=["jur:eu"],
        accepted_subject_types=[AttestationSubjectType.AUTHORITY_RECORD],
        accepted_claim_types=[AttestationClaimType.ISSUED_BY],
        accepted_scopes=["scope:manifest"],
        trusted_issuers=["prn:issuer:root"],
        trusted_attestors=["prn:attestor:root"],
        trusted_authority_references=["auth:root:0001"],
        trust_anchors=[TrustAnchorReference(anchor_id="anchor:root")],
        requirements=TrustPolicyRequirementSet(require_structural_validity=True),
        metadata={"note": "example"},
    )
    data = policy.to_dict()
    assert data["policy_id"] == "trust:0001"
    assert data["declared_jurisdiction"] == "jur:eu"
    assert data["accepted_subject_types"] == ["authority_record"]
    assert data["accepted_claim_types"] == ["issued_by"]
    assert data["trusted_issuers"] == ["prn:issuer:root"]
    assert data["trust_anchors"] == [{"anchor_id": "anchor:root", "anchor_type": None}]
    assert data["requirements"]["require_structural_validity"] is True
    assert data["metadata"] == {"note": "example"}


def test_policy_is_immutable() -> None:
    policy = _policy()
    with pytest.raises((AttributeError, TypeError)):
        policy.policy_id = "other"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Required and optional scalar fields
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("field", ["policy_id", "policy_version", "declared_purpose"])
@pytest.mark.parametrize("bad", ["", 123, None])
def test_required_scalar_fields_are_required(field: str, bad: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _policy(**{field: bad})


def test_declared_jurisdiction_validated_when_present() -> None:
    assert _policy(declared_jurisdiction="jur:eu").declared_jurisdiction == "jur:eu"
    with pytest.raises((TypeError, ValueError)):
        _policy(declared_jurisdiction="")


# ---------------------------------------------------------------------------
# Closed accepted filters
# ---------------------------------------------------------------------------


def test_accepted_purposes_validation() -> None:
    assert _policy(accepted_purposes=["a", "b"]).accepted_purposes == ("a", "b")
    with pytest.raises(TypeError):
        _policy(accepted_purposes="a")  # a bare str is not a sequence-of-str
    with pytest.raises((TypeError, ValueError)):
        _policy(accepted_purposes=[""])


def test_accepted_jurisdictions_validation() -> None:
    assert _policy(accepted_jurisdictions=["jur:eu"]).accepted_jurisdictions == (
        "jur:eu",
    )
    with pytest.raises((TypeError, ValueError)):
        _policy(accepted_jurisdictions=[123])


def test_accepted_subject_types_accepts_rfc0009_values() -> None:
    policy = _policy(
        accepted_subject_types=[
            AttestationSubjectType.AUTHORITY_RECORD,
            AttestationSubjectType.CONSTITUTION_PACKAGE,
        ]
    )
    assert policy.accepted_subject_types == (
        AttestationSubjectType.AUTHORITY_RECORD,
        AttestationSubjectType.CONSTITUTION_PACKAGE,
    )


def test_unsupported_accepted_subject_type_fails() -> None:
    with pytest.raises(TypeError):
        _policy(accepted_subject_types=["authority_record"])
    with pytest.raises(TypeError):
        _policy(accepted_subject_types=[AttestationClaimType.ISSUED_BY])


def test_accepted_claim_types_accepts_rfc0009_values() -> None:
    policy = _policy(accepted_claim_types=[AttestationClaimType.ISSUED_BY])
    assert policy.accepted_claim_types == (AttestationClaimType.ISSUED_BY,)


def test_unsupported_accepted_claim_type_fails() -> None:
    with pytest.raises(TypeError):
        _policy(accepted_claim_types=["issued_by"])
    with pytest.raises(TypeError):
        _policy(accepted_claim_types=[AttestationSubjectType.AUTHORITY_RECORD])


def test_accepted_scopes_validation() -> None:
    assert _policy(accepted_scopes=["scope:x"]).accepted_scopes == ("scope:x",)
    with pytest.raises((TypeError, ValueError)):
        _policy(accepted_scopes=[""])


# ---------------------------------------------------------------------------
# Positive trust grants
# ---------------------------------------------------------------------------


def test_trusted_issuers_validation() -> None:
    assert _policy(trusted_issuers=["prn:i"]).trusted_issuers == ("prn:i",)
    with pytest.raises((TypeError, ValueError)):
        _policy(trusted_issuers=[""])


def test_trusted_attestors_validation() -> None:
    assert _policy(trusted_attestors=["prn:a"]).trusted_attestors == ("prn:a",)
    with pytest.raises((TypeError, ValueError)):
        _policy(trusted_attestors=[123])


def test_trusted_authority_references_validation() -> None:
    assert _policy(
        trusted_authority_references=["auth:root:0001"]
    ).trusted_authority_references == ("auth:root:0001",)
    with pytest.raises((TypeError, ValueError)):
        _policy(trusted_authority_references=[""])


def test_trust_anchors_validation() -> None:
    anchor = TrustAnchorReference(anchor_id="anchor:root", anchor_type="root")
    assert _policy(trust_anchors=[anchor]).trust_anchors == (anchor,)
    with pytest.raises(TypeError):
        _policy(trust_anchors=["anchor:root"])


def test_trust_anchor_reference_requires_id() -> None:
    with pytest.raises((TypeError, ValueError)):
        TrustAnchorReference(anchor_id="")
    assert TrustAnchorReference(anchor_id="anchor:root").anchor_type is None


# ---------------------------------------------------------------------------
# Required material (requirements)
# ---------------------------------------------------------------------------


def test_requirements_validation() -> None:
    requirements = TrustPolicyRequirementSet(
        require_signature_verification=True,
        require_attestor_authority=True,
        require_active_lifecycle=True,
        require_structural_validity=True,
        require_declared_purpose=True,
        require_declared_jurisdiction=True,
    )
    policy = _policy(requirements=requirements)
    assert policy.requirements is requirements
    with pytest.raises(TypeError):
        _policy(requirements="required")


def test_requirement_flags_default_false() -> None:
    requirements = TrustPolicyRequirementSet()
    assert requirements.to_dict() == {
        "require_signature_verification": False,
        "require_attestor_authority": False,
        "require_active_lifecycle": False,
        "require_structural_validity": False,
        "require_declared_purpose": False,
        "require_declared_jurisdiction": False,
    }


def test_requirement_flags_must_be_bool() -> None:
    with pytest.raises(TypeError):
        TrustPolicyRequirementSet(require_signature_verification="yes")  # type: ignore[arg-type]


def test_requirements_are_represented_not_evaluated() -> None:
    # The set carries the flags; it exposes no evaluation method and yields no
    # trust result.
    requirements = TrustPolicyRequirementSet(require_active_lifecycle=True)
    for attribute in ("evaluate", "check", "apply", "is_satisfied", "trust_status"):
        assert not hasattr(requirements, attribute)


def test_metadata_validation() -> None:
    assert dict(_policy().metadata) == {}
    assert _policy(metadata={"k": "v"}).metadata["k"] == "v"
    with pytest.raises(TypeError):
        _policy(metadata={"k": 1})


# ---------------------------------------------------------------------------
# Empty vs missing optional collection policy
# ---------------------------------------------------------------------------


def test_missing_accepted_filter_is_none() -> None:
    policy = _policy()
    assert policy.accepted_purposes is None
    assert policy.accepted_subject_types is None
    assert policy.to_dict()["accepted_purposes"] is None


def test_empty_accepted_filter_is_preserved_distinct_from_missing() -> None:
    policy = _policy(accepted_purposes=[], accepted_subject_types=[])
    assert policy.accepted_purposes == ()
    assert policy.accepted_subject_types == ()
    assert policy.to_dict()["accepted_purposes"] == []


def test_missing_positive_grant_is_none() -> None:
    policy = _policy()
    assert policy.trusted_issuers is None
    assert policy.trust_anchors is None
    assert policy.to_dict()["trust_anchors"] is None


def test_empty_positive_grant_is_preserved_distinct_from_missing() -> None:
    policy = _policy(trusted_issuers=[], trust_anchors=[])
    assert policy.trusted_issuers == ()
    assert policy.trust_anchors == ()
    assert policy.to_dict()["trusted_issuers"] == []


# ---------------------------------------------------------------------------
# Trust result vocabulary; precedence documented, never applied
# ---------------------------------------------------------------------------


def test_trust_result_status_vocabulary() -> None:
    assert {status.value for status in TrustResultStatus} == {
        "trusted",
        "not_trusted",
        "indeterminate",
    }


def test_no_trust_precedence_is_applied_by_the_policy_model() -> None:
    # The policy object model itself applies no precedence and exposes no
    # comparison/combination surface. (Pure status-combination helpers exist
    # separately as of Sprint 46; the policy object never invokes them.)
    policy = _policy()
    for attribute in ("compare", "combine", "apply_precedence", "dominant"):
        assert not hasattr(policy, attribute)


# ---------------------------------------------------------------------------
# Policy existence is not trust; nothing is evaluated
# ---------------------------------------------------------------------------


def test_policy_existence_is_not_trust() -> None:
    policy = _policy()
    data = policy.to_dict()
    for forbidden in ("trust_status", "trusted", "trust_result", "decision"):
        assert forbidden not in data
    for attribute in ("evaluate", "trust_status", "is_trusted", "decide"):
        assert not hasattr(policy, attribute)


def test_structurally_valid_policy_is_not_active_or_trusted() -> None:
    policy = _policy()
    # No lifecycle/active concept is modeled; a valid policy is just well-formed data.
    assert not hasattr(policy, "status")
    assert not hasattr(policy, "is_active")


def test_trusted_issuer_presence_is_not_computed_trust() -> None:
    policy = _policy(trusted_issuers=["prn:issuer:root"])
    assert policy.trusted_issuers == ("prn:issuer:root",)
    assert not hasattr(policy, "trust_status")


def test_trust_anchor_presence_is_not_computed_trust() -> None:
    policy = _policy(trust_anchors=[TrustAnchorReference(anchor_id="anchor:root")])
    assert policy.trust_anchors is not None
    assert not hasattr(policy, "trust_status")


# ---------------------------------------------------------------------------
# Deferred concerns are not implemented
# ---------------------------------------------------------------------------


def test_negative_and_composition_features_are_deferred() -> None:
    policy = _policy()
    for attribute in (
        "negative_trust_anchors",
        "distrusted_anchors",
        "deny_list",
        "denied_issuers",
        "distrust_records",
        "compose",
        "combine",
        "parent_policies",
    ):
        assert not hasattr(policy, attribute)


def test_deferred_features_absent_from_public_api() -> None:
    import intentics.runtime as runtime

    for name in runtime.__all__:
        lowered = name.lower()
        assert "denylist" not in lowered
        assert "distrust" not in lowered
        assert not ("trust" in lowered and "compose" in lowered)


# ---------------------------------------------------------------------------
# DirectAttestationValidator behavior is unchanged
# ---------------------------------------------------------------------------


def test_validator_behavior_unchanged() -> None:
    # The trust policy layer does not touch the validator; it still ignores trust
    # policy and reports trust indeterminacy on its own axis.
    from intentics.runtime import (
        Attestation,
        AttestationPrincipalReference,
        AttestationSubjectReference,
        AttestationTrustStatus,
        AttestationValidationInput,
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
    validation_input = AttestationValidationInput(
        validation_id="val:0001",
        trace_id="trace:0001",
        attestation=attestation,
        declared_purpose="purpose:onboarding",
    )
    result = DirectAttestationValidator().validate(validation_input)
    assert result.trust_status is AttestationTrustStatus.INDETERMINATE
