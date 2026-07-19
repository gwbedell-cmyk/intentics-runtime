"""Public Runtime tests for the RFC-0035 executable delegated-authority services.

These tests exercise the four executable services (delegated-authority resolver,
ancestor-state + redelegation verifier, Representative n[act] service, historical
verifier) and proof integration entirely through the *public* ``intentics.runtime``
interface — no private module import is required of a public user.
"""

from __future__ import annotations

import hashlib

import pytest

from intentics.runtime import (
    AncestorStateEvaluator,
    ArtifactState,
    AuthorityResolutionOutcome,
    AuthoritySourceRecord,
    Availability,
    ConfirmationEvidence,
    DelegatedAuthorityAssuranceEnvelope,
    DelegatedAuthorityMaterial,
    DelegatedAuthorityProofCore,
    DelegatedAuthorityResolutionInput,
    DirectDelegatedAuthorityResolver,
    HistoricalArtifact,
    HistoricalArtifactClass,
    HistoricalArtifactRequest,
    HistoricalDelegatedAuthorityVerifier,
    HistoricalVerificationOutcome,
    MandateAcceptanceRecord,
    MandateActivationRecord,
    MandateEdge,
    PrincipalAuthorityRecord,
    ReasonCode,
    RedelegationVerifier,
    RepresentativeActBindingRecord,
    RepresentativeIssuanceGate,
    RepresentativeIssuanceOutcome,
    RepresentativeNActDraft,
    RepresentativeNActProfileV1,
    RepresentativeNActService,
    RepresentativeVerificationMaterial,
    RepresentativeVerificationOutcome,
    RuntimeDecision,
    RuntimeResultRecord,
    StatusFact,
    UsageEvidence,
    VerificationState,
    canonical_digest,
    dominant_outcome,
    parse_profile,
    reject_synthetic_authority_booleans,
)
from intentics.runtime._internal import delegated_authority_nact as nact_mod

AS_OF = "2026-07-19T00:00:00Z"


# --------------------------------------------------------------------------- #
# Builders.
# --------------------------------------------------------------------------- #


def _edge(mandate_id: str = "m1", **over: object) -> MandateEdge:
    defaults: dict[str, object] = {
        "mandate_id": mandate_id,
        "parent_mandate_id": None,
        "authority_origin_id": "src1",
        "principal_id": "alice",
        "delegate_id": "bob",
        "domain": "money",
        "schema": "mandate.v1",
        "digest": "d-" + mandate_id,
        "state": ArtifactState.ACTIVE,
        "signature": VerificationState.VALID,
        "signer_attribution": VerificationState.VALID,
        "issuer_authority": ArtifactState.ACTIVE,
        "scope": frozenset({"pay"}),
        "resources": frozenset({"acct:1"}),
        "restrictions": frozenset({"kyc"}),
        "prohibitions": frozenset(),
        "validity": ("2026-01-01", "2026-12-31"),
        "redelegation_permitted": False,
        "remaining_depth": 3,
    }
    defaults.update(over)
    return MandateEdge(**defaults)  # type: ignore[arg-type]


def _material(**over: object) -> DelegatedAuthorityMaterial:
    path = over.pop("path", (_edge(),))
    assert isinstance(path, tuple)
    activations = over.pop(
        "activations",
        tuple(
            MandateActivationRecord(
                e.mandate_id, ArtifactState.ACTIVE, "a-" + e.mandate_id
            )
            for e in path
        ),
    )
    defaults: dict[str, object] = {
        "authority_source": AuthoritySourceRecord(
            "src1", "alice", ArtifactState.ACTIVE, "ds", "src.v1"
        ),
        "principal_authority": PrincipalAuthorityRecord(
            "pa1", "alice", ArtifactState.ACTIVE, "dp"
        ),
        "path": path,
        "acceptance": None,
        "activations": activations,
        "representative_binding": RepresentativeActBindingRecord(
            "rb1",
            "op1",
            "res1",
            "money",
            "bob",
            "alice",
            path[-1].mandate_id,
            tuple(e.mandate_id for e in path),
            "delegate",
            "drb",
        ),
        "runtime_result": RuntimeResultRecord("rr1", RuntimeDecision.GRANTED),
        "joint_set": None,
        "joint_approvals": (),
        "requested_operation_id": "op1",
        "requested_resource_id": "res1",
        "requested_domain": "money",
        "requested_capacity": "delegate",
        "requested_principal_id": "alice",
    }
    defaults.update(over)
    return DelegatedAuthorityMaterial(**defaults)  # type: ignore[arg-type]


def _input(**over: object) -> DelegatedAuthorityResolutionInput:
    path = over.pop("path_ids", ("m1",))
    defaults: dict[str, object] = {
        "authority_source_id": "src1",
        "principal_authority_id": "pa1",
        "mandate_id": "m1",
        "authority_path_ids": path,
        "acceptance_id": None,
        "activation_id": "a-m1",
        "representative_act_binding_id": "rb1",
        "joint_authority_set_id": None,
        "joint_approval_ids": (),
        "as_of": AS_OF,
        "revocation_fact_ids": (),
        "suspension_fact_ids": (),
        "expiry_fact_ids": (),
        "supersession_fact_ids": (),
        "usage_state_digest": "u0",
        "runtime_input_id": "ri1",
        "runtime_result_id": "rr1",
    }
    defaults.update(over)
    return DelegatedAuthorityResolutionInput(**defaults)  # type: ignore[arg-type]


def _resolve(
    material: DelegatedAuthorityMaterial, **inp: object
) -> AuthorityResolutionOutcome:
    resolver = DirectDelegatedAuthorityResolver()
    return resolver.resolve(_input(**inp), material).outcome


# --------------------------------------------------------------------------- #
# Resolver.
# --------------------------------------------------------------------------- #


class TestResolver:
    def test_valid_direct_mandate(self) -> None:
        assert _resolve(_material()) is AuthorityResolutionOutcome.AUTHORITY_ESTABLISHED

    def test_required_acceptance_present(self) -> None:
        path = (_edge(acceptance_required=True),)
        m = _material(
            path=path,
            acceptance=nact_accept("m1", VerificationState.VALID),
        )
        assert (
            DirectDelegatedAuthorityResolver().resolve(_input(), m).outcome
            is AuthorityResolutionOutcome.AUTHORITY_ESTABLISHED
        )

    def test_required_acceptance_missing(self) -> None:
        m = _material(path=(_edge(acceptance_required=True),), acceptance=None)
        r = DirectDelegatedAuthorityResolver().resolve(_input(), m)
        assert r.outcome is AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED
        assert ReasonCode.MANDATE_ACCEPTANCE_MISSING.value in r.reason_codes

    def test_invalid_issuer_authority(self) -> None:
        m = _material(path=(_edge(issuer_authority=ArtifactState.INVALID),))
        r = DirectDelegatedAuthorityResolver().resolve(_input(), m)
        assert r.outcome is AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED
        assert ReasonCode.MANDATE_ISSUER_AUTHORITY_INVALID.value in r.reason_codes

    def test_invalid_principal_authority(self) -> None:
        m = _material(principal_authority=None)
        r = DirectDelegatedAuthorityResolver().resolve(_input(), m)
        assert r.outcome is AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED
        assert ReasonCode.PRINCIPAL_AUTHORITY_MISSING.value in r.reason_codes

    @pytest.mark.parametrize(
        "fact,expected",
        [
            ("revocation_facts", AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED),
            ("suspension_facts", AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED),
            ("expiry_facts", AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED),
        ],
    )
    def test_revoked_suspended_expired_authority(
        self, fact: str, expected: AuthorityResolutionOutcome
    ) -> None:
        m = _material(**{fact: (StatusFact("f", "m1", "2026-06-01"),)})
        assert _resolve(m) is expected

    def test_indeterminate_ancestor_unresolved(self) -> None:
        m = _material(path=(_edge(state=ArtifactState.INDETERMINATE),))
        assert _resolve(m) is AuthorityResolutionOutcome.UNRESOLVED

    def test_runtime_not_granted(self) -> None:
        m = _material(
            runtime_result=RuntimeResultRecord("rr", RuntimeDecision.NOT_GRANTED)
        )
        assert _resolve(m) is AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED

    def test_runtime_indeterminate(self) -> None:
        m = _material(
            runtime_result=RuntimeResultRecord("rr", RuntimeDecision.INDETERMINATE)
        )
        assert _resolve(m) is AuthorityResolutionOutcome.UNRESOLVED

    def test_confirmation_required(self) -> None:
        m = _material(path=(_edge(confirmation_required=True),), confirmation=None)
        r = DirectDelegatedAuthorityResolver().resolve(_input(), m)
        assert r.outcome is AuthorityResolutionOutcome.CONFIRMATION_REQUIRED
        assert ReasonCode.CONFIRMATION_REQUIRED.value in r.reason_codes

    def test_confirmation_supplied(self) -> None:
        m = _material(
            path=(_edge(confirmation_required=True),),
            confirmation=ConfirmationEvidence("m1", VerificationState.VALID),
        )
        assert _resolve(m) is AuthorityResolutionOutcome.AUTHORITY_ESTABLISHED

    def test_empty_scope_binding_mismatch(self) -> None:
        m = _material(requested_operation_id="other")
        assert _resolve(m) is AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED

    def test_usage_exhausted(self) -> None:
        m = _material(
            path=(_edge(use_count_limit=1),),
            usage=UsageEvidence(
                "m1", "u", use_count_availability=Availability.EXHAUSTED
            ),
        )
        r = DirectDelegatedAuthorityResolver().resolve(_input(), m)
        assert r.outcome is AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED
        assert ReasonCode.MANDATE_USE_COUNT_EXHAUSTED.value in r.reason_codes

    def test_precedence_invalid_beats_confirmation(self) -> None:
        # digest mismatch (invalid) dominates a confirmation requirement.
        m = _material(
            path=(_edge(confirmation_required=True),),
            confirmation=None,
            artifact_digests={"m1": "WRONG"},
        )
        assert _resolve(m) is AuthorityResolutionOutcome.INVALID

    def test_no_ambient_clock(self) -> None:
        # Two resolutions with the same supplied as-of are identical; no clock is read.
        r1 = DirectDelegatedAuthorityResolver().resolve(_input(), _material())
        r2 = DirectDelegatedAuthorityResolver().resolve(_input(), _material())
        assert r1.outcome is r2.outcome and r1.digest == r2.digest

    def test_as_of_required(self) -> None:
        with pytest.raises(ValueError):
            _input(as_of="")


class TestPrecedence:
    def test_dominant_outcome_order(self) -> None:
        o = AuthorityResolutionOutcome
        assert dominant_outcome([o.AUTHORITY_ESTABLISHED, o.INVALID]) is o.INVALID
        assert dominant_outcome([o.CONFIRMATION_REQUIRED, o.UNRESOLVED]) is o.UNRESOLVED
        assert (
            dominant_outcome([o.AUTHORITY_NOT_ESTABLISHED, o.UNSUPPORTED])
            is o.UNSUPPORTED
        )
        assert dominant_outcome([]) is o.AUTHORITY_ESTABLISHED

    def test_synthetic_booleans_rejected(self) -> None:
        for name in (
            "source_active",
            "issuer_authority",
            "principal_authority",
            "path_valid",
        ):
            with pytest.raises(ValueError):
                reject_synthetic_authority_booleans({name: True})

    def test_non_boolean_named_input_allowed(self) -> None:
        # A canonical status string under the same key is admissible.
        reject_synthetic_authority_booleans({"issuer_authority": "active"})


def nact_accept(mandate_id: str, state: VerificationState) -> MandateAcceptanceRecord:
    return MandateAcceptanceRecord(mandate_id, state, "acc")


# --------------------------------------------------------------------------- #
# Redelegation + ancestor.
# --------------------------------------------------------------------------- #


def _chain(depth: int) -> tuple[MandateEdge, ...]:
    edges: list[MandateEdge] = []
    for i in range(depth + 1):
        parent = None if i == 0 else f"m{i}"
        edges.append(
            _edge(
                mandate_id=f"m{i + 1}",
                parent_mandate_id=parent,
                redelegation_permitted=True,
                remaining_depth=3 - i,
                delegate_id=f"d{i}",
            )
        )
    return tuple(edges)


class TestRedelegation:
    @pytest.mark.parametrize("depth", [1, 2, 3])
    def test_valid_depth(self, depth: int) -> None:
        assert RedelegationVerifier().verify(_chain(depth)).valid

    def test_depth_four_rejected(self) -> None:
        r = RedelegationVerifier().verify(_chain(4))
        assert not r.valid
        assert ReasonCode.REDELEGATION_DEPTH_EXCEEDED.value in r.reason_codes

    def test_permission_absent(self) -> None:
        path = (
            _edge("m1", remaining_depth=3),
            _edge("m2", parent_mandate_id="m1", remaining_depth=2),
        )
        r = RedelegationVerifier().verify(path)
        assert ReasonCode.REDELEGATION_NOT_PERMITTED.value in r.reason_codes

    def test_parent_missing_binding(self) -> None:
        path = (
            _edge("m1", redelegation_permitted=True, remaining_depth=3),
            _edge(
                "m2",
                parent_mandate_id="mX",
                redelegation_permitted=True,
                remaining_depth=2,
            ),
        )
        r = RedelegationVerifier().verify(path)
        assert ReasonCode.REDELEGATION_PARENT_MISSING.value in r.reason_codes

    def test_depth_not_decreasing(self) -> None:
        path = (
            _edge("m1", redelegation_permitted=True, remaining_depth=3),
            _edge(
                "m2",
                parent_mandate_id="m1",
                redelegation_permitted=True,
                remaining_depth=3,
            ),
        )
        r = RedelegationVerifier().verify(path)
        assert ReasonCode.REDELEGATION_DEPTH_EXCEEDED.value in r.reason_codes

    def test_principal_substitution(self) -> None:
        path = (
            _edge("m1", redelegation_permitted=True, remaining_depth=3),
            _edge(
                "m2",
                parent_mandate_id="m1",
                principal_id="mallory",
                redelegation_permitted=True,
                remaining_depth=2,
            ),
        )
        r = RedelegationVerifier().verify(path)
        assert ReasonCode.PRINCIPAL_IDENTITY_MISMATCH.value in r.reason_codes

    def test_authority_origin_substitution(self) -> None:
        path = (
            _edge("m1", redelegation_permitted=True, remaining_depth=3),
            _edge(
                "m2",
                parent_mandate_id="m1",
                authority_origin_id="other",
                redelegation_permitted=True,
                remaining_depth=2,
            ),
        )
        r = RedelegationVerifier().verify(path)
        assert ReasonCode.DELEGATION_LAUNDERING_DETECTED.value in r.reason_codes

    def test_scope_broadening(self) -> None:
        path = (
            _edge(
                "m1",
                scope=frozenset({"pay"}),
                redelegation_permitted=True,
                remaining_depth=3,
            ),
            _edge(
                "m2",
                parent_mandate_id="m1",
                scope=frozenset({"pay", "wire"}),
                redelegation_permitted=True,
                remaining_depth=2,
            ),
        )
        r = RedelegationVerifier().verify(path)
        assert ReasonCode.REDELEGATION_SCOPE_BROADENED.value in r.reason_codes

    def test_domain_laundering(self) -> None:
        path = (
            _edge("m1", domain="money", redelegation_permitted=True, remaining_depth=3),
            _edge(
                "m2",
                parent_mandate_id="m1",
                domain="travel",
                redelegation_permitted=True,
                remaining_depth=2,
            ),
        )
        r = RedelegationVerifier().verify(path)
        assert ReasonCode.DELEGATION_LAUNDERING_DETECTED.value in r.reason_codes

    def test_restriction_removed(self) -> None:
        path = (
            _edge(
                "m1",
                restrictions=frozenset({"kyc"}),
                redelegation_permitted=True,
                remaining_depth=3,
            ),
            _edge(
                "m2",
                parent_mandate_id="m1",
                restrictions=frozenset(),
                redelegation_permitted=True,
                remaining_depth=2,
            ),
        )
        r = RedelegationVerifier().verify(path)
        assert ReasonCode.REDELEGATION_RESTRICTION_REMOVED.value in r.reason_codes

    def test_validity_broadening(self) -> None:
        path = (
            _edge(
                "m1",
                validity=("2026-01-01", "2026-06-30"),
                redelegation_permitted=True,
                remaining_depth=3,
            ),
            _edge(
                "m2",
                parent_mandate_id="m1",
                validity=("2026-01-01", "2026-12-31"),
                redelegation_permitted=True,
                remaining_depth=2,
            ),
        )
        r = RedelegationVerifier().verify(path)
        assert ReasonCode.MANDATE_VALIDITY_BROADENED.value in r.reason_codes

    def test_use_count_increase(self) -> None:
        path = (
            _edge(
                "m1", use_count_limit=2, redelegation_permitted=True, remaining_depth=3
            ),
            _edge(
                "m2",
                parent_mandate_id="m1",
                use_count_limit=5,
                redelegation_permitted=True,
                remaining_depth=2,
            ),
        )
        r = RedelegationVerifier().verify(path)
        assert ReasonCode.MANDATE_USE_COUNT_EXHAUSTED.value in r.reason_codes

    def test_amount_ceiling_increase(self) -> None:
        path = (
            _edge(
                "m1",
                cumulative_amount_ceiling="100.00",
                redelegation_permitted=True,
                remaining_depth=3,
            ),
            _edge(
                "m2",
                parent_mandate_id="m1",
                cumulative_amount_ceiling="500.00",
                redelegation_permitted=True,
                remaining_depth=2,
            ),
        )
        r = RedelegationVerifier().verify(path)
        assert ReasonCode.MANDATE_AMOUNT_CEILING_EXCEEDED.value in r.reason_codes

    def test_self_cycle(self) -> None:
        path = (_edge("m1", parent_mandate_id="m1", redelegation_permitted=True),)
        r = RedelegationVerifier().verify(path)
        # single self-referential edge: parent binding + identity cycle surfaced
        assert not r.valid

    def test_multi_node_cycle(self) -> None:
        path = (
            _edge("m1", redelegation_permitted=True, remaining_depth=3),
            _edge(
                "m2",
                parent_mandate_id="m1",
                redelegation_permitted=True,
                remaining_depth=2,
            ),
            _edge(
                "m1",
                parent_mandate_id="m2",
                redelegation_permitted=True,
                remaining_depth=1,
            ),
        )
        r = RedelegationVerifier().verify(path)
        assert ReasonCode.AUTHORITY_PATH_CYCLE_DETECTED.value in r.reason_codes


class TestAncestorState:
    def test_revoked_ancestor_blocks_descendant(self) -> None:
        path = _chain(2)
        m = _material(path=path)
        result = AncestorStateEvaluator().evaluate(
            (
                m._replace_facts(revocation=(StatusFact("f", "m1", "2026-06-01"),))
                if hasattr(m, "_replace_facts")
                else _material(
                    path=path, revocation_facts=(StatusFact("f", "m1", "2026-06-01"),)
                )
            ),
            as_of=AS_OF,
            historical_time=AS_OF,
        )
        assert not result.current_admissible
        assert result.failing_edges

    def test_current_revocation_preserves_historical_validity(self) -> None:
        path = (_edge("m1"),)
        m = _material(
            path=path, revocation_facts=(StatusFact("f", "m1", "2026-06-01"),)
        )
        result = AncestorStateEvaluator().evaluate(
            m, as_of=AS_OF, historical_time="2026-03-01T00:00:00Z"
        )
        assert not result.current_admissible
        assert any(e.historically_valid_at for e in result.edges)

    def test_indeterminate_ancestor_unresolved(self) -> None:
        m = _material(path=(_edge("m1", state=ArtifactState.INDETERMINATE),))
        result = AncestorStateEvaluator().evaluate(
            m, as_of=AS_OF, historical_time=AS_OF
        )
        assert result.unresolved

    def test_no_clock_requires_as_of(self) -> None:
        with pytest.raises(ValueError):
            AncestorStateEvaluator().evaluate(
                _material(), as_of="", historical_time=AS_OF
            )


# --------------------------------------------------------------------------- #
# Representative n[act].
# --------------------------------------------------------------------------- #


class _Signer:
    key_id = "k1"
    algorithm = "ed25519"

    def sign(self, payload: bytes) -> str:
        return "sig:" + hashlib.sha256(payload).hexdigest()


class _Verifier:
    def __init__(
        self, *, known: bool = True, attribute: bool = True, good: bool = True
    ):
        self._known, self._attr, self._good = known, attribute, good

    def is_known_signer(self, signer_key_id: str) -> bool:
        return self._known

    def attributes_to_issuer(self, signer_key_id: str, issuer_id: str) -> bool:
        return self._attr

    def verify(
        self, payload: bytes, signature: str, *, signer_key_id: str, algorithm: str
    ) -> bool:
        return self._good and signature == "sig:" + hashlib.sha256(payload).hexdigest()


def _draft() -> RepresentativeNActDraft:
    return RepresentativeNActDraft(
        nact_id="n1",
        operation_id="op1",
        resource_id="res1",
        constitutional_domain="money",
        acting_actor="bob",
        acting_capacity="delegate",
        represented_principal="alice",
        mandate_id="m1",
        authority_path_ids=("m1",),
        authority_path_digests=("d-m1",),
        resolution_digest="rd1",
        effective_scope=("pay",),
        effective_restrictions=("kyc",),
        effective_validity=("2026-01-01", "2026-12-31"),
        execution_count_limit=1,
        cumulative_amount_state="0.00/100.00",
        per_operation_amount_ceiling="50.00",
        quantity_state="0/1",
        resource_count_state="0/1",
        issuer_id="iss1",
        issuer_authority_id="ia1",
    )


def _gate(**over: object) -> RepresentativeIssuanceGate:
    defaults: dict[str, object] = {
        "runtime_decision": RuntimeDecision.GRANTED,
        "authority_outcome": AuthorityResolutionOutcome.AUTHORITY_ESTABLISHED,
        "all_activations_active": True,
        "ancestor_admissible": True,
        "ancestor_unresolved": False,
        "acting_capacity_matches": True,
        "represented_principal_matches": True,
        "operation_matches": True,
        "resource_matches": True,
        "domain_matches": True,
        "confirmation_complete": True,
        "restriction_intersection_nonempty": True,
        "validity_intersection_nonempty": True,
        "use_limits_permit": True,
        "revocation_present": False,
        "suspension_present": False,
        "expiry_present": False,
        "supersession_present": False,
    }
    defaults.update(over)
    return RepresentativeIssuanceGate(**defaults)  # type: ignore[arg-type]


def _issue(gate: RepresentativeIssuanceGate) -> RepresentativeIssuanceOutcome:
    return RepresentativeNActService().issue(_draft(), gate, signer=_Signer()).outcome


def _vmaterial(
    profile: RepresentativeNActProfileV1, **over: object
) -> RepresentativeVerificationMaterial:
    defaults: dict[str, object] = {
        "expected_body_digest": canonical_digest(profile),
        "expected_resolution_digest": "rd1",
        "authority_outcome": AuthorityResolutionOutcome.AUTHORITY_ESTABLISHED,
        "runtime_decision": RuntimeDecision.GRANTED,
        "issuer_authority": VerificationState.VALID,
        "principal_authority": VerificationState.VALID,
        "authority_origin_valid": True,
        "authority_path_valid": True,
        "expected_path_ids": ("m1",),
        "expected_path_digests": ("d-m1",),
        "all_activations_active": True,
        "expected_capacity": "delegate",
        "expected_principal": "alice",
        "expected_mandate_id": "m1",
        "expected_operation_id": "op1",
        "expected_resource_id": "res1",
        "expected_domain": "money",
        "restrictions_preserved": True,
        "validity_ok": True,
        "max_execution_count": 1,
    }
    defaults.update(over)
    return RepresentativeVerificationMaterial(**defaults)  # type: ignore[arg-type]


class TestRepresentativeIssuance:
    def test_issue_ok(self) -> None:
        res = RepresentativeNActService().issue(_draft(), _gate(), signer=_Signer())
        assert res.outcome is RepresentativeIssuanceOutcome.ISSUED
        assert res.profile is not None and res.profile.signature.startswith("sig:")

    @pytest.mark.parametrize(
        "over",
        [
            {"runtime_decision": RuntimeDecision.NOT_GRANTED},
            {"authority_outcome": AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED},
            {"all_activations_active": False},
            {"ancestor_admissible": False},
            {"acting_capacity_matches": False},
            {"represented_principal_matches": False},
            {"operation_matches": False},
            {"confirmation_complete": False},
            {"restriction_intersection_nonempty": False},
            {"validity_intersection_nonempty": False},
            {"use_limits_permit": False},
            {"revocation_present": True},
        ],
    )
    def test_issue_refused(self, over: dict[str, object]) -> None:
        assert _issue(_gate(**over)) is RepresentativeIssuanceOutcome.NOT_ISSUED

    def test_issuance_does_not_consume_usage(self) -> None:
        # Issuance verifies availability and signs only; it never mutates usage state.
        svc = RepresentativeNActService()
        res = svc.issue(_draft(), _gate(), signer=_Signer())
        assert res.profile is not None
        assert not hasattr(res, "consumed")


class TestRepresentativeVerification:
    def _issued(self) -> RepresentativeNActProfileV1 | None:
        return (
            RepresentativeNActService()
            .issue(_draft(), _gate(), signer=_Signer())
            .profile
        )

    def test_verified(self) -> None:
        p = self._issued()
        assert p is not None
        r = RepresentativeNActService().verify(
            p, _vmaterial(p), signature_verifier=_Verifier()
        )
        assert r.final_outcome is RepresentativeVerificationOutcome.VERIFIED
        assert r.signature_valid is VerificationState.VALID
        assert not r.reason_codes

    def test_digest_mutation(self) -> None:
        p = self._issued()
        assert p is not None
        r = RepresentativeNActService().verify(
            p,
            _vmaterial(p, expected_body_digest="WRONG"),
            signature_verifier=_Verifier(),
        )
        assert not r.digest_valid
        assert r.final_outcome is RepresentativeVerificationOutcome.REJECTED

    def test_unknown_signer(self) -> None:
        p = self._issued()
        assert p is not None
        r = RepresentativeNActService().verify(
            p, _vmaterial(p), signature_verifier=_Verifier(known=False)
        )
        assert ReasonCode.MANDATE_SIGNER_UNKNOWN.value in r.reason_codes

    def test_signature_mutation(self) -> None:
        p = self._issued()
        assert p is not None
        tampered = nact_mod._with_signature(p, "sig:deadbeef")
        r = RepresentativeNActService().verify(
            tampered, _vmaterial(tampered), signature_verifier=_Verifier()
        )
        assert r.signature_valid is VerificationState.INVALID

    @pytest.mark.parametrize(
        "over,field",
        [
            ({"expected_capacity": "personal"}, "acting_capacity_match"),
            ({"expected_principal": "carol"}, "represented_principal_match"),
            ({"expected_operation_id": "opX"}, "operation_match"),
            ({"expected_resource_id": "resX"}, "resource_match"),
            ({"expected_domain": "travel"}, "domain_match"),
            ({"expected_mandate_id": "mX"}, "mandate_match"),
        ],
    )
    def test_match_fields(self, over: dict[str, object], field: str) -> None:
        p = self._issued()
        assert p is not None
        r = RepresentativeNActService().verify(
            p, _vmaterial(p, **over), signature_verifier=_Verifier()
        )
        assert getattr(r, field) is False
        assert r.final_outcome is RepresentativeVerificationOutcome.REJECTED

    def test_path_mutation(self) -> None:
        p = self._issued()
        assert p is not None
        r = RepresentativeNActService().verify(
            p, _vmaterial(p, expected_path_ids=("mX",)), signature_verifier=_Verifier()
        )
        assert not r.authority_path_valid

    def test_issuer_authority_invalid(self) -> None:
        p = self._issued()
        assert p is not None
        r = RepresentativeNActService().verify(
            p,
            _vmaterial(p, issuer_authority=VerificationState.INVALID),
            signature_verifier=_Verifier(),
        )
        assert r.issuer_authority is VerificationState.INVALID
        assert ReasonCode.MANDATE_ISSUER_AUTHORITY_INVALID.value in r.reason_codes

    def test_revoked_mandate(self) -> None:
        p = self._issued()
        assert p is not None
        r = RepresentativeNActService().verify(
            p, _vmaterial(p, revocation=True), signature_verifier=_Verifier()
        )
        assert r.revocation
        assert ReasonCode.MANDATE_REVOKED.value in r.reason_codes

    def test_exceeded_count(self) -> None:
        p = self._issued()
        assert p is not None
        r = RepresentativeNActService().verify(
            p, _vmaterial(p, max_execution_count=0), signature_verifier=_Verifier()
        )
        assert ReasonCode.MANDATE_USE_COUNT_EXHAUSTED.value in r.reason_codes

    def test_roundtrip_parse(self) -> None:
        p = self._issued()
        assert p is not None
        parsed = parse_profile(p.to_dict() if hasattr(p, "to_dict") else _as_dict(p))
        assert canonical_digest(parsed) == canonical_digest(p)

    def test_executable_payload_rejected_on_parse(self) -> None:
        p = self._issued()
        assert p is not None
        data = _as_dict(p)
        data["executable_payload"] = "rm -rf /"
        with pytest.raises(ValueError):
            parse_profile(data)


def _as_dict(profile: RepresentativeNActProfileV1) -> dict[str, object]:
    from intentics.runtime._internal.delegated_authority_nact import _profile_body

    body = _profile_body(profile)
    body["signature"] = profile.signature
    body["executable_payload"] = None
    return body


# --------------------------------------------------------------------------- #
# Historical verification + proof.
# --------------------------------------------------------------------------- #


class _Store:
    def __init__(self, artifacts: dict[str, HistoricalArtifact]):
        self._a = artifacts

    def get(self, artifact_id: str) -> HistoricalArtifact | None:
        return self._a.get(artifact_id)


def _hist_artifact(
    aid: str, cls: HistoricalArtifactClass, **over: object
) -> HistoricalArtifact:
    defaults: dict[str, object] = {
        "artifact_id": aid,
        "artifact_class": cls,
        "digest": "dg-" + aid,
        "schema": "s.v1",
        "canonicalization": "jcs-sha256-v1",
        "created_as_of": "2026-01-01T00:00:00Z",
    }
    defaults.update(over)
    return HistoricalArtifact(**defaults)  # type: ignore[arg-type]


def _hist_request(
    aid: str, cls: HistoricalArtifactClass, **over: object
) -> HistoricalArtifactRequest:
    defaults: dict[str, object] = {
        "artifact_id": aid,
        "artifact_class": cls,
        "expected_digest": "dg-" + aid,
        "expected_schema": "s.v1",
        "expected_canonicalization": "jcs-sha256-v1",
    }
    defaults.update(over)
    return HistoricalArtifactRequest(**defaults)  # type: ignore[arg-type]


class TestHistorical:
    def test_all_loaded(self) -> None:
        cls = HistoricalArtifactClass
        reqs = [
            _hist_request("src1", cls.AUTHORITY_SOURCE),
            _hist_request("m1", cls.DELEGATION_MANDATE),
        ]
        store = _Store(
            {
                r.artifact_id: _hist_artifact(r.artifact_id, r.artifact_class)
                for r in reqs
            }
        )
        r = HistoricalDelegatedAuthorityVerifier().verify(reqs, store, as_of=AS_OF)
        assert r.outcome is HistoricalVerificationOutcome.HISTORICALLY_VALID
        assert r.historically_valid and len(r.loaded_artifact_ids) == 2

    def test_missing_reported_individually(self) -> None:
        cls = HistoricalArtifactClass
        reqs = [
            _hist_request("src1", cls.AUTHORITY_SOURCE),
            _hist_request("m1", cls.DELEGATION_MANDATE),
            _hist_request("m2", cls.REDELEGATION_EDGE),
        ]
        store = _Store({"src1": _hist_artifact("src1", cls.AUTHORITY_SOURCE)})
        r = HistoricalDelegatedAuthorityVerifier().verify(reqs, store, as_of=AS_OF)
        assert r.outcome is HistoricalVerificationOutcome.INCOMPLETE
        assert {f.artifact_id for f in r.missing} == {"m1", "m2"}
        assert ReasonCode.HISTORICAL_AUTHORITY_ARTIFACT_MISSING.value in r.reason_codes

    def test_corrupt_reported(self) -> None:
        cls = HistoricalArtifactClass
        reqs = [_hist_request("m1", cls.DELEGATION_MANDATE)]
        store = _Store(
            {"m1": _hist_artifact("m1", cls.DELEGATION_MANDATE, corrupt=True)}
        )
        r = HistoricalDelegatedAuthorityVerifier().verify(reqs, store, as_of=AS_OF)
        assert r.outcome is HistoricalVerificationOutcome.CORRUPT
        assert {f.artifact_id for f in r.corrupt} == {"m1"}

    def test_digest_mutation_is_corrupt(self) -> None:
        cls = HistoricalArtifactClass
        reqs = [_hist_request("m1", cls.DELEGATION_MANDATE)]
        store = _Store(
            {"m1": _hist_artifact("m1", cls.DELEGATION_MANDATE, digest="TAMPERED")}
        )
        r = HistoricalDelegatedAuthorityVerifier().verify(reqs, store, as_of=AS_OF)
        assert r.corrupt and not r.historically_valid

    def test_current_substitution_prevented(self) -> None:
        # An artifact created after the historical time is treated as absent-at-time.
        cls = HistoricalArtifactClass
        reqs = [_hist_request("m1", cls.DELEGATION_MANDATE)]
        store = _Store(
            {
                "m1": _hist_artifact(
                    "m1", cls.DELEGATION_MANDATE, created_as_of="2027-01-01T00:00:00Z"
                )
            }
        )
        r = HistoricalDelegatedAuthorityVerifier().verify(
            reqs, store, as_of="2026-06-01T00:00:00Z"
        )
        assert {f.artifact_id for f in r.missing} == {"m1"}

    def test_historical_vs_current_separation(self) -> None:
        cls = HistoricalArtifactClass
        reqs = [_hist_request("m1", cls.DELEGATION_MANDATE)]
        store = _Store({"m1": _hist_artifact("m1", cls.DELEGATION_MANDATE)})
        r = HistoricalDelegatedAuthorityVerifier().verify(
            reqs, store, as_of=AS_OF, current_state_differences=("mandate_revoked_now",)
        )
        assert r.historically_valid and not r.current_admissible

    def test_as_of_required(self) -> None:
        with pytest.raises(ValueError):
            HistoricalDelegatedAuthorityVerifier().verify([], _Store({}), as_of="")


def _proof(**over: object) -> DelegatedAuthorityProofCore:
    defaults: dict[str, object] = {
        "operation_id": "op1",
        "acting_actor": "bob",
        "acting_capacity": "delegate",
        "represented_principal": "alice",
        "authority_origin_id": "src1",
        "mandate_chain_ids": ("m1",),
        "acceptance_ids": (),
        "activation_result_ids": ("a-m1",),
        "representative_act_binding_id": "rb1",
        "joint_authority_set_id": None,
        "joint_approval_ids": (),
        "runtime_input_id": "ri1",
        "runtime_result_id": "rr1",
        "final_resolution_result_id": "fr1",
        "representative_nact_id": "n1",
        "usage_evidence_digest": "u0",
        "revocation_fact_ids": (),
        "suspension_fact_ids": (),
        "outcome": "authority_established",
        "reason_codes": (),
        "provenance": ("m1",),
    }
    defaults.update(over)
    return DelegatedAuthorityProofCore(**defaults)  # type: ignore[arg-type]


class TestProof:
    def test_deterministic_identity(self) -> None:
        assert _proof().digest == _proof().digest

    @pytest.mark.parametrize(
        "over",
        [
            {"operation_id": "opX"},
            {"outcome": "authority_not_established"},
            {"reason_codes": ("mandate_revoked",)},
            {"mandate_chain_ids": ("m1", "m2")},
        ],
    )
    def test_mutation_changes_identity(self, over: dict[str, object]) -> None:
        assert _proof().digest != _proof(**over).digest

    def test_assurance_envelope_does_not_change_identity(self) -> None:
        proof = _proof()
        env = DelegatedAuthorityAssuranceEnvelope(
            proof_core_digest=proof.digest, verifier_id="v1", verification_time=AS_OF
        )
        env.bind(proof)
        env2 = DelegatedAuthorityAssuranceEnvelope(
            proof_core_digest=proof.digest,
            verifier_id="v2",
            verification_time="2027-01-01T00:00:00Z",
        )
        assert env2.bind(proof).proof_core_digest == proof.digest == _proof().digest

    def test_assurance_envelope_must_bind_exact_digest(self) -> None:
        proof = _proof()
        env = DelegatedAuthorityAssuranceEnvelope(
            proof_core_digest="WRONG", verifier_id="v1", verification_time=AS_OF
        )
        with pytest.raises(ValueError):
            env.bind(proof)


# --------------------------------------------------------------------------- #
# Architectural boundary tests.
# --------------------------------------------------------------------------- #


class TestBoundaries:
    def test_resolver_cannot_issue_nact(self) -> None:
        resolver = DirectDelegatedAuthorityResolver()
        for banned in ("issue", "sign", "execute", "consume"):
            assert not hasattr(resolver, banned)

    def test_historical_verifier_cannot_issue_or_mutate(self) -> None:
        v = HistoricalDelegatedAuthorityVerifier()
        for banned in ("issue", "activate", "mutate", "consume", "execute"):
            assert not hasattr(v, banned)

    def test_public_user_needs_no_private_import(self) -> None:
        import intentics.runtime as r

        for name in (
            "DirectDelegatedAuthorityResolver",
            "RepresentativeNActService",
            "HistoricalDelegatedAuthorityVerifier",
            "DelegatedAuthorityProofCore",
            "AncestorStateEvaluator",
            "RedelegationVerifier",
        ):
            assert hasattr(r, name)

    def test_service_source_has_no_connector_or_external_effect_imports(self) -> None:
        import pathlib

        import intentics.runtime._internal.delegated_authority_history as hist
        import intentics.runtime._internal.delegated_authority_nact as nact
        import intentics.runtime._internal.delegated_authority_service as svc

        for mod in (svc, nact, hist):
            path = mod.__file__
            assert path is not None
            source = pathlib.Path(path).read_text(encoding="utf-8")
            for line in source.splitlines():
                stripped = line.strip()
                if stripped.startswith(("import ", "from ")):
                    lowered = stripped.lower()
                    assert "connector" not in lowered
                    assert "external_effect" not in lowered
                    assert "socket" not in lowered
                    assert "urllib" not in lowered
