"""Tests for the trust policy registry (Sprint 42).

These tests pin the *infrastructural storage* behavior: a ``TrustPolicyRegistry``
adds, deduplicates, retrieves, lists, and existence-checks ``TrustPolicy`` objects
by ``(policy_id, policy_version)`` identity, in insertion order - and **evaluates
nothing**. Storing a policy is not evaluating it: no trusted/not_trusted/
indeterminate is computed, no precedence is applied, and no anchor/grant/reference is
resolved.

Consumers reach the registry only through the public Runtime API; these tests import
it exactly as an application would.
"""

from __future__ import annotations

import pytest

from intentics.runtime import (
    DuplicateTrustPolicyError,
    TrustAnchorReference,
    TrustPolicy,
    TrustPolicyNotFoundError,
    TrustPolicyRegistry,
    TrustPolicyRegistryError,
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
# Adding, retrieving, listing, existence
# ---------------------------------------------------------------------------


def test_add_and_get_single_policy() -> None:
    registry = TrustPolicyRegistry()
    policy = _policy()
    registry.add(policy)
    assert registry.get("trust:0001", "1") is policy
    assert len(registry) == 1


def test_add_multiple_policies() -> None:
    registry = TrustPolicyRegistry()
    a, b = _policy(policy_id="trust:a"), _policy(policy_id="trust:b")
    registry.add_all([a, b])
    assert registry.get("trust:a", "1") is a
    assert registry.get("trust:b", "1") is b


def test_constructor_seeds_policies() -> None:
    a, b = _policy(policy_id="trust:a"), _policy(policy_id="trust:b")
    registry = TrustPolicyRegistry([a, b])
    assert registry.policies() == (a, b)


def test_list_all_policies_in_insertion_order() -> None:
    registry = TrustPolicyRegistry()
    a = _policy(policy_id="trust:a")
    b = _policy(policy_id="trust:b")
    c = _policy(policy_id="trust:a", policy_version="2")
    registry.add_all([a, b, c])
    assert registry.policies() == (a, b, c)
    assert registry.identities() == (
        ("trust:a", "1"),
        ("trust:b", "1"),
        ("trust:a", "2"),
    )


def test_existence_checks() -> None:
    registry = TrustPolicyRegistry([_policy()])
    assert registry.contains("trust:0001", "1") is True
    assert registry.contains("trust:0001", "2") is False
    assert ("trust:0001", "1") in registry
    assert ("trust:0001", "2") not in registry
    assert "trust:0001" not in registry  # non-tuple key is simply absent


def test_iteration_and_len() -> None:
    a, b = _policy(policy_id="trust:a"), _policy(policy_id="trust:b")
    registry = TrustPolicyRegistry([a, b])
    assert list(registry) == [a, b]
    assert len(registry) == 2


# ---------------------------------------------------------------------------
# Identity, duplicates, missing, invalid input
# ---------------------------------------------------------------------------


def test_identity_is_policy_id_and_version() -> None:
    registry = TrustPolicyRegistry()
    v1 = _policy(policy_version="1")
    v2 = _policy(policy_version="2")
    # Same policy_id, different policy_version: distinct identities coexist.
    registry.add_all([v1, v2])
    assert registry.get("trust:0001", "1") is v1
    assert registry.get("trust:0001", "2") is v2
    assert len(registry) == 2


def test_duplicate_identity_fails_clearly() -> None:
    registry = TrustPolicyRegistry([_policy()])
    with pytest.raises(DuplicateTrustPolicyError) as excinfo:
        registry.add(_policy())
    assert excinfo.value.policy_id == "trust:0001"
    assert excinfo.value.policy_version == "1"
    assert isinstance(excinfo.value, TrustPolicyRegistryError)


def test_missing_lookup_fails_clearly() -> None:
    registry = TrustPolicyRegistry([_policy()])
    with pytest.raises(TrustPolicyNotFoundError) as excinfo:
        registry.get("trust:absent", "1")
    assert excinfo.value.policy_id == "trust:absent"
    assert isinstance(excinfo.value, TrustPolicyRegistryError)


def test_invalid_policy_object_fails_clearly() -> None:
    registry = TrustPolicyRegistry()
    with pytest.raises(TypeError):
        registry.add("trust:0001")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        registry.add(("trust:0001", "1"))  # type: ignore[arg-type]


@pytest.mark.parametrize("bad", [123, None, ("trust:0001",)])
def test_invalid_policy_id_lookup_fails_clearly(bad: object) -> None:
    registry = TrustPolicyRegistry([_policy()])
    with pytest.raises(TypeError):
        registry.get(bad, "1")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        registry.contains(bad, "1")  # type: ignore[arg-type]


@pytest.mark.parametrize("bad", [123, None])
def test_invalid_policy_version_lookup_fails_clearly(bad: object) -> None:
    registry = TrustPolicyRegistry([_policy()])
    with pytest.raises(TypeError):
        registry.get("trust:0001", bad)  # type: ignore[arg-type]


def test_add_all_is_sequential_not_transactional() -> None:
    registry = TrustPolicyRegistry([_policy(policy_id="trust:a")])
    with pytest.raises(DuplicateTrustPolicyError):
        registry.add_all([_policy(policy_id="trust:b"), _policy(policy_id="trust:a")])
    # The valid item preceding the duplicate was added.
    assert registry.contains("trust:b", "1")


# ---------------------------------------------------------------------------
# Descriptive only: no evaluation, no resolution, no trust
# ---------------------------------------------------------------------------


def test_registry_stores_descriptively_only() -> None:
    registry = TrustPolicyRegistry([_policy()])
    for attribute in (
        "evaluate",
        "combine",
        "apply_precedence",
        "resolve",
        "resolve_anchor",
        "resolve_issuer",
        "trust_status",
        "is_trusted",
        "decide",
    ):
        assert not hasattr(registry, attribute)


def test_registry_returns_stored_object_unmodified() -> None:
    anchor = TrustAnchorReference(anchor_id="anchor:root")
    policy = _policy(
        trusted_issuers=["prn:issuer:root"],
        trusted_attestors=["prn:attestor:root"],
        trusted_authority_references=["auth:root:0001"],
        trust_anchors=[anchor],
    )
    registry = TrustPolicyRegistry([policy])
    stored = registry.get("trust:0001", "1")
    # The registry holds the exact object; grants/anchors are the same opaque data,
    # never resolved or turned into a trust result.
    assert stored is policy
    assert stored.trusted_issuers == ("prn:issuer:root",)
    assert stored.trust_anchors == (anchor,)


def test_policy_or_grant_presence_is_not_trust() -> None:
    policy = _policy(
        trusted_issuers=["prn:issuer:root"],
        trust_anchors=[TrustAnchorReference(anchor_id="anchor:root")],
    )
    registry = TrustPolicyRegistry([policy])
    # Existence / grant presence yields booleans and stored data, never a trust
    # verdict.
    assert registry.contains("trust:0001", "1") is True
    stored = registry.get("trust:0001", "1")
    assert not hasattr(stored, "trust_status")
    assert not hasattr(registry, "trust_status")


# ---------------------------------------------------------------------------
# Vocabulary stability and neighbouring-behavior invariance
# ---------------------------------------------------------------------------


def test_trust_result_status_remains_canonical_vocabulary() -> None:
    from intentics.runtime import TrustResultStatus

    assert {status.value for status in TrustResultStatus} == {
        "trusted",
        "not_trusted",
        "indeterminate",
    }


def test_attestation_trust_status_is_canonical_alias() -> None:
    # Sprint 48: the Sprint 39 placeholder name is now a compatibility alias to the
    # canonical trust vocabulary - the two names denote one enum.
    from intentics.runtime import AttestationTrustStatus, TrustResultStatus

    assert {status.value for status in AttestationTrustStatus} == {
        "trusted",
        "not_trusted",
        "indeterminate",
    }
    assert AttestationTrustStatus is TrustResultStatus


def test_validator_and_result_behavior_unchanged() -> None:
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
    # The registry does not touch the validator: trust axis is still indeterminate.
    assert result.trust_status is AttestationTrustStatus.INDETERMINATE


# ---------------------------------------------------------------------------
# Deferred concerns are not implemented
# ---------------------------------------------------------------------------


def test_deferred_features_are_not_implemented() -> None:
    registry = TrustPolicyRegistry()
    for attribute in (
        "negative_anchors",
        "deny_list",
        "denied_policies",
        "distrust_records",
        "compose",
        "combine_policies",
        "remove",
        "delete",
    ):
        assert not hasattr(registry, attribute)


def test_deferred_features_absent_from_public_api() -> None:
    import intentics.runtime as runtime

    for name in runtime.__all__:
        lowered = name.lower()
        assert "denylist" not in lowered
        assert "distrust" not in lowered
        # Multi-policy composition remains deferred. (Pure trust *status*
        # combination is a shipped feature as of Sprint 46 and is allowed.)
        assert not ("trust" in lowered and "compose" in lowered)
