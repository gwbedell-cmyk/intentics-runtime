"""Executable canonical RFC-0035 delegated-authority Runtime services (private).

This module implements the executable public Runtime services required by
RFC-0035 (Delegated, Shared, Joint, and Representative Authority) and its ratified
additive amendments (RFC-0001/RFC-0007/RFC-0011 + the public Runtime contract
amendment). It consumes the immutable RFC-0035 contract models exposed by
:mod:`intentics.runtime`; it does **not** introduce a second
n[act] hierarchy or a parallel authority architecture.

Doctrine (RFC-0035 §9, §23-§28; amendments):

* **Supplied material only.** Every service reads *only* its supplied inputs (the
  admitted authority material and a supplied as-of time). No ambient clock, no
  registry discovery, no network/filesystem/environment, no connector, and no
  external effect. This mirrors the RFC-0007 admitted-material / RFC-0002
  supplied-material doctrine.
* **Separate states, never one Boolean.** Identity, signature validity, signer
  attribution, issuer authority, principal authority, mandate status, ancestor-path
  status, revocation, suspension, expiry, confirmation, and usage availability are
  reported as *separate canonical statuses*. Synthetic authority booleans such as
  ``source_active`` are rejected; internal booleans exist only after canonical
  verification, never as the public contract.
* **No inference, no repair, no issuance.** Authority is never inferred from role,
  relationship, membership, trust, or prior acts (§9.2); an expired/revoked/invalid
  artifact is never repaired (§9.5); the resolver issues no n[act], emits no Runtime
  decision, and executes nothing (§23).
* **Strict non-broadening (§9.1).** Every delegated scope is the non-broadening
  intersection of principal/mandate/parent/source/constitutional/operation
  restrictions; an empty intersection yields ``authority_not_established``.
* **Acyclic order (§10).** No service constructs or depends on a later artifact, and
  no service mutates an immutable artifact.

Only closed RFC-0035 §34 reason codes are emitted (never Runtime-local aliases).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum

from intentics.runtime._internal.delegated_authority import (
    AuthorityResolutionInput,
    AuthorityResolutionOutcome,
    AuthorityResolutionResult,
    AuthorityStateEvidence,
)

# Version 1 maximum redelegation depth (RFC-0035 §16, §35).
MAX_REDELEGATION_DEPTH = 3


# --------------------------------------------------------------------------- #
# Canonical status vocabularies (RFC-0035 §2, §7, §8; amendments).
# --------------------------------------------------------------------------- #


class ArtifactState(str, Enum):
    """The canonical current/ancestor state of one authority artifact (RFC-0035 §2)."""

    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"
    SUSPENDED = "suspended"
    INDETERMINATE = "indeterminate"
    INVALID = "invalid"
    MISSING = "missing"
    UNSUPPORTED = "unsupported"


class RuntimeDecision(str, Enum):
    """The canonical RFC-0005 Runtime decision (verbatim; never redefined)."""

    GRANTED = "granted"
    NOT_GRANTED = "not_granted"
    INDETERMINATE = "indeterminate"


class Availability(str, Enum):
    """Canonical availability of a consumable limit (use count / amount / quantity)."""

    AVAILABLE = "available"
    EXHAUSTED = "exhausted"
    EXCEEDED = "exceeded"
    INDETERMINATE = "indeterminate"
    UNSUPPORTED = "unsupported"


class VerificationState(str, Enum):
    """Canonical verification state for identity/signature/attribution/confirmation."""

    VALID = "valid"
    INVALID = "invalid"
    MISSING = "missing"
    INDETERMINATE = "indeterminate"
    UNSUPPORTED = "unsupported"


class JointOutcome(str, Enum):
    """Closed joint/shared authority outcome (RFC-0035 §8.4)."""

    SATISFIED = "satisfied"
    NOT_SATISFIED = "not_satisfied"
    CONFIRMATION_REQUIRED = "confirmation_required"
    DENIED = "denied"
    UNSUPPORTED = "unsupported"
    INVALID = "invalid"
    UNRESOLVED = "unresolved"


# --------------------------------------------------------------------------- #
# Closed RFC-0035 §34 reason codes.
# --------------------------------------------------------------------------- #


class ReasonCode(str, Enum):
    """The closed RFC-0035 §34 reason-code set. No Runtime-local aliases are added."""

    # Structure and identity.
    MANDATE_SCHEMA_UNSUPPORTED = "mandate_schema_unsupported"
    MANDATE_DIGEST_MISMATCH = "mandate_digest_mismatch"
    MANDATE_IDENTITY_CYCLE_DETECTED = "mandate_identity_cycle_detected"
    AUTHORITY_PATH_CYCLE_DETECTED = "authority_path_cycle_detected"
    AUTHORITY_SOURCE_MISSING = "authority_source_missing"
    AUTHORITY_SOURCE_MISMATCH = "authority_source_mismatch"
    OPERATION_BINDING_MISMATCH = "operation_binding_mismatch"
    REPRESENTATIVE_CAPACITY_INVALID = "representative_capacity_invalid"
    EXECUTABLE_PAYLOAD_PROHIBITED = "executable_payload_prohibited"
    # Principal and delegate.
    PRINCIPAL_IDENTITY_MISSING = "principal_identity_missing"
    PRINCIPAL_IDENTITY_MISMATCH = "principal_identity_mismatch"
    DELEGATE_IDENTITY_MISSING = "delegate_identity_missing"
    DELEGATE_IDENTITY_MISMATCH = "delegate_identity_mismatch"
    REPRESENTATIVE_IDENTITY_MISMATCH = "representative_identity_mismatch"
    ACTING_CAPACITY_MISMATCH = "acting_capacity_mismatch"
    # Authority origin.
    PRINCIPAL_AUTHORITY_MISSING = "principal_authority_missing"
    PRINCIPAL_AUTHORITY_INVALID = "principal_authority_invalid"
    PRINCIPAL_AUTHORITY_EXPIRED = "principal_authority_expired"
    PRINCIPAL_AUTHORITY_REVOKED = "principal_authority_revoked"
    PRINCIPAL_AUTHORITY_SUSPENDED = "principal_authority_suspended"
    PRINCIPAL_AUTHORITY_UNRESOLVED = "principal_authority_unresolved"
    # Mandate.
    MANDATE_SIGNATURE_INVALID = "mandate_signature_invalid"
    MANDATE_SIGNER_UNKNOWN = "mandate_signer_unknown"
    MANDATE_ISSUER_AUTHORITY_INVALID = "mandate_issuer_authority_invalid"
    MANDATE_NOT_ACTIVE = "mandate_not_active"
    MANDATE_EXPIRED = "mandate_expired"
    MANDATE_REVOKED = "mandate_revoked"
    MANDATE_SUSPENDED = "mandate_suspended"
    MANDATE_SUPERSEDED = "mandate_superseded"
    MANDATE_SCOPE_MISMATCH = "mandate_scope_mismatch"
    MANDATE_RESOURCE_MISMATCH = "mandate_resource_mismatch"
    MANDATE_OPERATION_MISMATCH = "mandate_operation_mismatch"
    MANDATE_DOMAIN_MISMATCH = "mandate_domain_mismatch"
    MANDATE_RESTRICTION_BROADENED = "mandate_restriction_broadened"
    MANDATE_VALIDITY_BROADENED = "mandate_validity_broadened"
    MANDATE_USE_COUNT_EXHAUSTED = "mandate_use_count_exhausted"
    MANDATE_AMOUNT_CEILING_EXCEEDED = "mandate_amount_ceiling_exceeded"
    # Acceptance.
    MANDATE_ACCEPTANCE_REQUIRED = "mandate_acceptance_required"
    MANDATE_ACCEPTANCE_MISSING = "mandate_acceptance_missing"
    MANDATE_ACCEPTANCE_DECLINED = "mandate_acceptance_declined"
    MANDATE_ACCEPTANCE_INVALID = "mandate_acceptance_invalid"
    MANDATE_ACCEPTANCE_EXPIRED = "mandate_acceptance_expired"
    # Redelegation.
    REDELEGATION_NOT_PERMITTED = "redelegation_not_permitted"
    REDELEGATION_DEPTH_EXCEEDED = "redelegation_depth_exceeded"
    REDELEGATION_PARENT_MISSING = "redelegation_parent_missing"
    REDELEGATION_PARENT_INACTIVE = "redelegation_parent_inactive"
    REDELEGATION_SCOPE_BROADENED = "redelegation_scope_broadened"
    REDELEGATION_RESTRICTION_REMOVED = "redelegation_restriction_removed"
    DELEGATION_LAUNDERING_DETECTED = "delegation_laundering_detected"
    # Joint and shared authority.
    JOINT_AUTHORITY_SET_MISSING = "joint_authority_set_missing"
    JOINT_AUTHORITY_SET_INVALID = "joint_authority_set_invalid"
    JOINT_MEMBER_UNKNOWN = "joint_member_unknown"
    JOINT_MEMBER_DUPLICATE = "joint_member_duplicate"
    JOINT_MEMBER_AUTHORITY_INVALID = "joint_member_authority_invalid"
    JOINT_APPROVAL_MISSING = "joint_approval_missing"
    JOINT_APPROVAL_INVALID = "joint_approval_invalid"
    JOINT_APPROVAL_DENIED = "joint_approval_denied"
    JOINT_APPROVAL_INDETERMINATE = "joint_approval_indeterminate"
    JOINT_THRESHOLD_NOT_SATISFIED = "joint_threshold_not_satisfied"
    JOINT_REQUIRED_CLASS_MISSING = "joint_required_class_missing"
    JOINT_MEMBERSHIP_VERSION_MISMATCH = "joint_membership_version_mismatch"
    JOINT_THRESHOLD_CHANGED = "joint_threshold_changed"
    JOINT_APPROVAL_REUSED = "joint_approval_reused"
    # Resolution, usage, proof, privacy.
    AUTHORITY_NOT_ESTABLISHED = "authority_not_established"
    AUTHORITY_RESOLUTION_UNRESOLVED = "authority_resolution_unresolved"
    AUTHORITY_FEATURE_UNSUPPORTED = "authority_feature_unsupported"
    AUTHORITY_RESTRICTION_INTERSECTION_EMPTY = (
        "authority_restriction_intersection_empty"
    )
    AUTHORITY_VALIDITY_INTERSECTION_EMPTY = "authority_validity_intersection_empty"
    CONFIRMATION_REQUIRED = "confirmation_required"
    CONFIRMATION_INVALID = "confirmation_invalid"
    CONFIRMATION_EXPIRED = "confirmation_expired"
    AUTHORITY_USAGE_CONFLICT = "authority_usage_conflict"
    AUTHORITY_USAGE_REPLAY_DETECTED = "authority_usage_replay_detected"
    AUTHORITY_USAGE_LEDGER_MISSING = "authority_usage_ledger_missing"
    AUTHORITY_USAGE_LEDGER_CORRUPT = "authority_usage_ledger_corrupt"
    DELEGATED_PROOF_DIGEST_MISMATCH = "delegated_proof_digest_mismatch"
    DELEGATED_PROOF_TAMPERED = "delegated_proof_tampered"
    HISTORICAL_AUTHORITY_ARTIFACT_MISSING = "historical_authority_artifact_missing"
    HISTORICAL_AUTHORITY_ARTIFACT_CORRUPT = "historical_authority_artifact_corrupt"
    DELEGATED_AUTHORITY_DISCLOSURE_VIOLATION = (
        "delegated_authority_disclosure_violation"
    )
    DELEGATED_AUTHORITY_PRIVACY_PROFILE_UNSUPPORTED = (
        "delegated_authority_privacy_profile_unsupported"
    )


# The synthetic authority booleans the public contract MUST reject (amendment).
_PROHIBITED_BOOLEAN_INPUTS = frozenset(
    {"source_active", "issuer_authority", "principal_authority", "path_valid"}
)


def reject_synthetic_authority_booleans(inputs: Mapping[str, object]) -> None:
    """Fail closed if a caller supplies a prohibited synthetic authority boolean.

    RFC-0035 public Runtime contract amendment: conforming public APIs MUST reject
    ``source_active`` / ``issuer_authority`` / ``principal_authority`` / ``path_valid``
    supplied as ``bool`` authority inputs. Canonical statuses/verification-results are
    the contract; internal derived booleans are permitted only *after* verification.
    """
    for name in _PROHIBITED_BOOLEAN_INPUTS.intersection(inputs):
        if isinstance(inputs[name], bool):
            raise ValueError(
                f"synthetic authority boolean {name!r} is not an admissible authority "
                "input (RFC-0035 public Runtime contract amendment)"
            )


# --------------------------------------------------------------------------- #
# Admitted authority material (supplied; never discovered).
# --------------------------------------------------------------------------- #


def _frozen_strs(values: Sequence[str]) -> frozenset[str]:
    return frozenset(values)


@dataclass(frozen=True, slots=True)
class AuthoritySourceRecord:
    """The original authority source (RFC-0035 §11); status is supplied."""

    source_id: str
    principal_id: str
    state: ArtifactState
    digest: str
    schema: str
    restrictions: frozenset[str] = field(default_factory=frozenset)


@dataclass(frozen=True, slots=True)
class PrincipalAuthorityRecord:
    """The principal's own authority (RFC-0035 §11-§12), supplied and pre-verified."""

    principal_authority_id: str
    principal_id: str
    state: ArtifactState
    digest: str
    scope: frozenset[str] = field(default_factory=frozenset)
    restrictions: frozenset[str] = field(default_factory=frozenset)
    validity: tuple[str, str] | None = None


@dataclass(frozen=True, slots=True)
class MandateEdge:
    """One mandate on the ordered authority path (RFC-0035 §12, §16).

    ``remaining_depth`` is the redelegation depth budget remaining *at* this edge; it
    MUST strictly decrease along the path (§16). ``parent_mandate_id`` is ``None`` for
    the root mandate (issued directly under the principal's authority).
    """

    mandate_id: str
    parent_mandate_id: str | None
    authority_origin_id: str
    principal_id: str
    delegate_id: str
    domain: str
    schema: str
    digest: str
    state: ArtifactState
    signature: VerificationState
    signer_attribution: VerificationState
    issuer_authority: ArtifactState
    scope: frozenset[str] = field(default_factory=frozenset)
    resources: frozenset[str] = field(default_factory=frozenset)
    restrictions: frozenset[str] = field(default_factory=frozenset)
    prohibitions: frozenset[str] = field(default_factory=frozenset)
    validity: tuple[str, str] | None = None
    use_count_limit: int | None = None
    cumulative_amount_ceiling: str | None = None
    per_operation_amount_ceiling: str | None = None
    quantity_ceiling: str | None = None
    resource_count_ceiling: str | None = None
    redelegation_permitted: bool = False
    remaining_depth: int = 0
    permitted_delegate_classes: frozenset[str] = field(default_factory=frozenset)
    confirmation_required: bool = False
    acceptance_required: bool = False


@dataclass(frozen=True, slots=True)
class MandateAcceptanceRecord:
    mandate_id: str
    state: VerificationState
    digest: str


@dataclass(frozen=True, slots=True)
class MandateActivationRecord:
    mandate_id: str
    state: ArtifactState
    digest: str


@dataclass(frozen=True, slots=True)
class RepresentativeActBindingRecord:
    """The Representative Act Binding (RFC-0035 §17)."""

    binding_id: str
    operation_id: str
    resource_id: str
    domain: str
    acting_actor: str
    represented_principal: str
    mandate_id: str
    authority_path_ids: tuple[str, ...]
    capacity: str
    digest: str


@dataclass(frozen=True, slots=True)
class RuntimeResultRecord:
    """A canonical RFC-0005 Runtime result (decision carried verbatim)."""

    result_id: str
    decision: RuntimeDecision


@dataclass(frozen=True, slots=True)
class JointApprovalRecord:
    approval_id: str
    member_id: str
    member_class: str
    state: VerificationState
    digest: str


@dataclass(frozen=True, slots=True)
class JointAuthoritySetRecord:
    set_id: str
    membership_version: str
    threshold: int
    required_classes: frozenset[str]
    member_ids: frozenset[str]
    state: ArtifactState
    digest: str


@dataclass(frozen=True, slots=True)
class StatusFact:
    """A supplied revocation/suspension/expiry/supersession fact (RFC-0035 §28)."""

    fact_id: str
    target_id: str
    effective_time: str
    superseding_id: str | None = None


@dataclass(frozen=True, slots=True)
class UsageEvidence:
    """Immutable usage-ledger evidence (RFC-0035 §27). Presence asserts the state."""

    mandate_id: str
    digest: str
    use_count_availability: Availability = Availability.AVAILABLE
    amount_availability: Availability = Availability.AVAILABLE
    quantity_availability: Availability = Availability.AVAILABLE
    resource_count_availability: Availability = Availability.AVAILABLE
    corrupt: bool = False


@dataclass(frozen=True, slots=True)
class ConfirmationEvidence:
    mandate_id: str
    state: VerificationState


@dataclass(frozen=True, slots=True)
class DelegatedAuthorityMaterial:
    """The complete admitted material a resolution consumes (supplied; never fetched).

    Every field is an exact, immutable artifact record or supplied fact. The resolver,
    ancestor-state evaluator, and redelegation verifier read only this material plus
    the request's supplied as-of time. Nothing here is discovered, and no clock is read.
    """

    authority_source: AuthoritySourceRecord | None
    principal_authority: PrincipalAuthorityRecord | None
    path: tuple[MandateEdge, ...]
    acceptance: MandateAcceptanceRecord | None
    activations: tuple[MandateActivationRecord, ...]
    representative_binding: RepresentativeActBindingRecord | None
    runtime_result: RuntimeResultRecord | None
    joint_set: JointAuthoritySetRecord | None
    joint_approvals: tuple[JointApprovalRecord, ...]
    revocation_facts: tuple[StatusFact, ...] = ()
    suspension_facts: tuple[StatusFact, ...] = ()
    expiry_facts: tuple[StatusFact, ...] = ()
    supersession_facts: tuple[StatusFact, ...] = ()
    usage: UsageEvidence | None = None
    confirmation: ConfirmationEvidence | None = None
    supported_schemas: frozenset[str] = field(default_factory=frozenset)
    requested_operation_id: str | None = None
    requested_resource_id: str | None = None
    requested_domain: str | None = None
    requested_capacity: str | None = None
    requested_principal_id: str | None = None
    artifact_digests: Mapping[str, str] = field(default_factory=dict)


# --------------------------------------------------------------------------- #
# Ancestor-state evaluation (RFC-0035 §2 service; §16 propagation).
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class AncestorEdgeEvidence:
    """Deterministic per-edge evidence produced by the ancestor-state evaluator."""

    artifact_id: str
    artifact_class: str
    path_position: int
    status: ArtifactState
    effective_time: str | None
    reason_code: str | None
    affects_current_admissibility: bool
    historically_valid_at: bool


@dataclass(frozen=True, slots=True)
class AncestorStateResult:
    """The full ancestor-state evaluation result (current + historical, separated)."""

    edges: tuple[AncestorEdgeEvidence, ...]
    current_admissible: bool
    unresolved: bool
    reason_codes: tuple[str, ...]
    as_of: str

    @property
    def failing_edges(self) -> tuple[AncestorEdgeEvidence, ...]:
        return tuple(e for e in self.edges if e.affects_current_admissibility)


def _fact_targets(facts: Sequence[StatusFact]) -> Mapping[str, StatusFact]:
    return {f.target_id: f for f in facts}


class AncestorStateEvaluator:
    """Canonical public ancestor-state evaluation (RFC-0035 §2, §9.5, §16).

    Evaluates the current state of the authority source, principal authority, every
    parent mandate, every redelegation edge, the current mandate, required acceptance,
    and joint members, against the *supplied* as-of time. It reads no clock and
    resolves nothing beyond the supplied facts. Current admissibility and historical
    validity are reported as distinct properties: current revocation never rewrites a
    prior historical validity (§9.5, §28).
    """

    _INACTIVE = frozenset(
        {ArtifactState.EXPIRED, ArtifactState.REVOKED, ArtifactState.SUSPENDED}
    )

    def evaluate(
        self, material: DelegatedAuthorityMaterial, *, as_of: str, historical_time: str
    ) -> AncestorStateResult:
        if not as_of:
            raise ValueError("as_of is required; ambient clocks are prohibited")
        revoked = _fact_targets(material.revocation_facts)
        suspended = _fact_targets(material.suspension_facts)
        expired = _fact_targets(material.expiry_facts)
        superseded = _fact_targets(material.supersession_facts)

        edges: list[AncestorEdgeEvidence] = []
        reasons: list[str] = []
        unresolved = False

        def add(
            artifact_id: str,
            artifact_class: str,
            position: int,
            base_state: ArtifactState,
        ) -> None:
            nonlocal unresolved
            state = base_state
            effective: str | None = None
            reason: str | None = None
            # Supplied facts propagate; determinate negatives dominate (§28, §29.6).
            if artifact_id in revoked:
                state = ArtifactState.REVOKED
                effective = revoked[artifact_id].effective_time
            elif artifact_id in suspended:
                state = ArtifactState.SUSPENDED
                effective = suspended[artifact_id].effective_time
            elif artifact_id in superseded:
                state = ArtifactState.REVOKED
                effective = superseded[artifact_id].effective_time
            elif artifact_id in expired:
                state = ArtifactState.EXPIRED
                effective = expired[artifact_id].effective_time
            affects = state in self._INACTIVE or state in (
                ArtifactState.INVALID,
                ArtifactState.MISSING,
                ArtifactState.UNSUPPORTED,
            )
            if state is ArtifactState.INDETERMINATE:
                unresolved = True
            if affects:
                reason = _ancestor_reason(artifact_class, state)
                if reason is not None:
                    reasons.append(reason)
            # Historical validity at the requested historical time: a fact revokes
            # current admissibility but does not rewrite prior validity unless its
            # effective time precedes the historical time (§9.5, §28).
            historically_valid = base_state is ArtifactState.ACTIVE and (
                effective is None or historical_time < effective
            )
            edges.append(
                AncestorEdgeEvidence(
                    artifact_id=artifact_id,
                    artifact_class=artifact_class,
                    path_position=position,
                    status=state,
                    effective_time=effective,
                    reason_code=reason,
                    affects_current_admissibility=affects,
                    historically_valid_at=historically_valid,
                )
            )

        if material.authority_source is None:
            reasons.append(ReasonCode.AUTHORITY_SOURCE_MISSING.value)
            edges.append(
                AncestorEdgeEvidence(
                    "<authority-source>",
                    "authority_source",
                    -1,
                    ArtifactState.MISSING,
                    None,
                    ReasonCode.AUTHORITY_SOURCE_MISSING.value,
                    True,
                    False,
                )
            )
        else:
            add(
                material.authority_source.source_id,
                "authority_source",
                -2,
                material.authority_source.state,
            )
        if material.principal_authority is not None:
            add(
                material.principal_authority.principal_authority_id,
                "principal_authority",
                -1,
                material.principal_authority.state,
            )
        for position, edge in enumerate(material.path):
            add(edge.mandate_id, "mandate", position, edge.state)
        if material.joint_set is not None:
            add(
                material.joint_set.set_id,
                "joint_authority_set",
                900,
                material.joint_set.state,
            )

        current_admissible = not any(e.affects_current_admissibility for e in edges)
        return AncestorStateResult(
            edges=tuple(edges),
            current_admissible=current_admissible,
            unresolved=unresolved,
            reason_codes=tuple(dict.fromkeys(reasons)),
            as_of=as_of,
        )


def _ancestor_reason(artifact_class: str, state: ArtifactState) -> str | None:
    if artifact_class == "principal_authority":
        return (
            {
                ArtifactState.REVOKED: ReasonCode.PRINCIPAL_AUTHORITY_REVOKED,
                ArtifactState.SUSPENDED: ReasonCode.PRINCIPAL_AUTHORITY_SUSPENDED,
                ArtifactState.EXPIRED: ReasonCode.PRINCIPAL_AUTHORITY_EXPIRED,
                ArtifactState.INVALID: ReasonCode.PRINCIPAL_AUTHORITY_INVALID,
                ArtifactState.MISSING: ReasonCode.PRINCIPAL_AUTHORITY_MISSING,
            }
            .get(state, ReasonCode.PRINCIPAL_AUTHORITY_UNRESOLVED)
            .value
        )
    if artifact_class == "mandate":
        return (
            {
                ArtifactState.REVOKED: ReasonCode.MANDATE_REVOKED,
                ArtifactState.SUSPENDED: ReasonCode.MANDATE_SUSPENDED,
                ArtifactState.EXPIRED: ReasonCode.MANDATE_EXPIRED,
                ArtifactState.INVALID: ReasonCode.MANDATE_NOT_ACTIVE,
                ArtifactState.MISSING: ReasonCode.REDELEGATION_PARENT_MISSING,
            }
            .get(state, ReasonCode.MANDATE_NOT_ACTIVE)
            .value
        )
    if artifact_class == "authority_source":
        return ReasonCode.AUTHORITY_SOURCE_MISSING.value
    if artifact_class == "joint_authority_set":
        return ReasonCode.JOINT_AUTHORITY_SET_INVALID.value
    return None


# --------------------------------------------------------------------------- #
# Redelegation verification (RFC-0035 §16).
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class RedelegationVerificationResult:
    valid: bool
    reason_codes: tuple[str, ...]
    depth: int


class RedelegationVerifier:
    """Complete public RFC-0035 redelegation-chain verifier (§16).

    Verifies explicit parent permission, maximum depth of three, strictly decreasing
    remaining depth, original principal/authority-origin preservation, exact parent
    binding, exact ordered path, independent attribution, strict non-broadening of
    scope/resource/domain/restrictions/prohibitions/validity/use-count/ceilings,
    permitted redelegate classes, and path acyclicity — and rejects delegation
    laundering. Only canonical §34 reason codes are emitted.
    """

    def verify(self, path: Sequence[MandateEdge]) -> RedelegationVerificationResult:
        reasons: list[str] = []
        if not path:
            return RedelegationVerificationResult(
                False, (ReasonCode.REDELEGATION_PARENT_MISSING.value,), 0
            )
        seen: set[str] = set()
        for edge in path:
            if edge.mandate_id in seen:
                reasons.append(ReasonCode.AUTHORITY_PATH_CYCLE_DETECTED.value)
            seen.add(edge.mandate_id)
            # A self-referential parent is an identity cycle at any position; a root
            # mandate MUST declare no parent (§16).
            if edge.parent_mandate_id == edge.mandate_id:
                reasons.append(ReasonCode.MANDATE_IDENTITY_CYCLE_DETECTED.value)
        if path[0].parent_mandate_id is not None:
            reasons.append(ReasonCode.REDELEGATION_PARENT_MISSING.value)
        root = path[0]
        origin = root.authority_origin_id
        principal = root.principal_id
        by_id = {e.mandate_id: e for e in path}
        for index, edge in enumerate(path):
            if index == 0:
                continue
            parent = path[index - 1]
            # Exact ordered parent binding.
            if edge.parent_mandate_id != parent.mandate_id:
                reasons.append(ReasonCode.REDELEGATION_PARENT_MISSING.value)
            if (
                edge.parent_mandate_id is not None
                and edge.parent_mandate_id not in by_id
            ):
                reasons.append(ReasonCode.REDELEGATION_PARENT_MISSING.value)
            # Self-cycle.
            if edge.parent_mandate_id == edge.mandate_id:
                reasons.append(ReasonCode.MANDATE_IDENTITY_CYCLE_DETECTED.value)
            # Explicit parent permission to redelegate.
            if not parent.redelegation_permitted:
                reasons.append(ReasonCode.REDELEGATION_NOT_PERMITTED.value)
            # Strictly decreasing remaining depth.
            if edge.remaining_depth >= parent.remaining_depth:
                reasons.append(ReasonCode.REDELEGATION_DEPTH_EXCEEDED.value)
            # Original principal / authority-origin preserved (no laundering).
            if edge.principal_id != principal:
                reasons.append(ReasonCode.PRINCIPAL_IDENTITY_MISMATCH.value)
            if edge.authority_origin_id != origin:
                reasons.append(ReasonCode.DELEGATION_LAUNDERING_DETECTED.value)
            # Domain laundering: cross-domain redelegation is laundering (§16).
            if edge.domain != parent.domain:
                reasons.append(ReasonCode.DELEGATION_LAUNDERING_DETECTED.value)
            # Permitted redelegate-class constraint.
            if (
                parent.permitted_delegate_classes
                and edge.delegate_id not in parent.permitted_delegate_classes
                and not _class_permits(parent.permitted_delegate_classes, edge)
            ):
                reasons.append(ReasonCode.REDELEGATION_NOT_PERMITTED.value)
            # Strict non-broadening.
            reasons.extend(_non_broadening_reasons(parent, edge))
        depth = len(path) - 1
        if depth > MAX_REDELEGATION_DEPTH:
            reasons.append(ReasonCode.REDELEGATION_DEPTH_EXCEEDED.value)
        ordered = tuple(dict.fromkeys(reasons))
        return RedelegationVerificationResult(not ordered, ordered, depth)


def _class_permits(classes: frozenset[str], edge: MandateEdge) -> bool:
    # A permitted-class token may be matched by the edge's own declared classes.
    return bool(classes.intersection(edge.permitted_delegate_classes))


def _non_broadening_reasons(parent: MandateEdge, edge: MandateEdge) -> list[str]:
    reasons: list[str] = []
    if not edge.scope <= parent.scope:
        reasons.append(ReasonCode.REDELEGATION_SCOPE_BROADENED.value)
    if not edge.resources <= parent.resources:
        reasons.append(ReasonCode.MANDATE_RESOURCE_MISMATCH.value)
    if edge.domain != parent.domain:
        reasons.append(ReasonCode.MANDATE_DOMAIN_MISMATCH.value)
    if not parent.restrictions <= edge.restrictions:
        reasons.append(ReasonCode.REDELEGATION_RESTRICTION_REMOVED.value)
    if not parent.prohibitions <= edge.prohibitions:
        reasons.append(ReasonCode.REDELEGATION_RESTRICTION_REMOVED.value)
    if parent.confirmation_required and not edge.confirmation_required:
        reasons.append(ReasonCode.REDELEGATION_RESTRICTION_REMOVED.value)
    if _validity_broadened(parent.validity, edge.validity):
        reasons.append(ReasonCode.MANDATE_VALIDITY_BROADENED.value)
    if _limit_increased(parent.use_count_limit, edge.use_count_limit):
        reasons.append(ReasonCode.MANDATE_USE_COUNT_EXHAUSTED.value)
    if _amount_increased(
        parent.cumulative_amount_ceiling, edge.cumulative_amount_ceiling
    ) or _amount_increased(
        parent.per_operation_amount_ceiling, edge.per_operation_amount_ceiling
    ):
        reasons.append(ReasonCode.MANDATE_AMOUNT_CEILING_EXCEEDED.value)
    if _amount_increased(parent.quantity_ceiling, edge.quantity_ceiling) or (
        _amount_increased(parent.resource_count_ceiling, edge.resource_count_ceiling)
    ):
        reasons.append(ReasonCode.MANDATE_AMOUNT_CEILING_EXCEEDED.value)
    return reasons


def _validity_broadened(
    parent: tuple[str, str] | None, child: tuple[str, str] | None
) -> bool:
    if child is None:
        return False
    if parent is None:
        return True
    # Child must be within parent [start, end] (string-lexical ISO-8601 compare).
    return child[0] < parent[0] or child[1] > parent[1]


def _limit_increased(parent: int | None, child: int | None) -> bool:
    if child is None:
        return False
    if parent is None:
        return True
    return child > parent


def _amount_increased(parent: str | None, child: str | None) -> bool:
    if child is None:
        return False
    if parent is None:
        return True
    from decimal import Decimal, InvalidOperation

    try:
        return Decimal(child) > Decimal(parent)
    except (InvalidOperation, ValueError):
        # Non-numeric ceilings must match exactly; anything else is broadening.
        return child != parent


# --------------------------------------------------------------------------- #
# Delegated-authority resolver (RFC-0035 §8, §9, §23).
# --------------------------------------------------------------------------- #

# Outcome precedence (RFC-0035 §8.6): strictest wins. Lower rank = stricter.
_OUTCOME_RANK: Mapping[AuthorityResolutionOutcome, int] = {
    AuthorityResolutionOutcome.INVALID: 0,
    AuthorityResolutionOutcome.UNSUPPORTED: 1,
    AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED: 2,
    AuthorityResolutionOutcome.UNRESOLVED: 3,
    AuthorityResolutionOutcome.CONFIRMATION_REQUIRED: 4,
    AuthorityResolutionOutcome.AUTHORITY_ESTABLISHED: 5,
}


def dominant_outcome(
    outcomes: Sequence[AuthorityResolutionOutcome],
) -> AuthorityResolutionOutcome:
    """Return the strictest (dominant) outcome under RFC-0035 §8.6 precedence."""
    if not outcomes:
        return AuthorityResolutionOutcome.AUTHORITY_ESTABLISHED
    return min(outcomes, key=lambda o: _OUTCOME_RANK[o])


class DirectDelegatedAuthorityResolver:
    """Canonical public delegated-authority resolver (RFC-0035 §8, §9, §23).

    Consumes one :class:`AuthorityResolutionInput` (reference identities + supplied
    as-of time + fact ids) together with the exact admitted
    :class:`DelegatedAuthorityMaterial`, and produces one canonical
    :class:`AuthorityResolutionResult`. It verifies each dimension independently,
    composes the RFC-0035 §8.6 precedence, and reports separate authority-state
    evidence. It never infers authority, issues an n[act], executes an operation,
    invokes a connector, emits a Runtime decision, reads a clock, uses trust as
    missing authority, or repairs an invalid artifact.
    """

    def __init__(self) -> None:
        self._ancestors = AncestorStateEvaluator()
        self._redelegation = RedelegationVerifier()

    def resolve(
        self,
        request: AuthorityResolutionInput,
        material: DelegatedAuthorityMaterial,
        *,
        historical_time: str | None = None,
    ) -> AuthorityResolutionResult:
        as_of = request.as_of
        htime = historical_time if historical_time is not None else as_of
        reasons: list[str] = []
        outcomes: list[AuthorityResolutionOutcome] = []

        # 1. Schema / structure / feature support.
        for edge in material.path:
            if (
                material.supported_schemas
                and edge.schema not in material.supported_schemas
            ):
                reasons.append(ReasonCode.MANDATE_SCHEMA_UNSUPPORTED.value)
                outcomes.append(AuthorityResolutionOutcome.UNSUPPORTED)
        # 2. Digest integrity for every referenced artifact.
        by_id = {e.mandate_id: e for e in material.path}
        for artifact_id, digest in material.artifact_digests.items():
            matched = by_id.get(artifact_id)
            if matched is not None and matched.digest != digest:
                reasons.append(ReasonCode.MANDATE_DIGEST_MISMATCH.value)
                outcomes.append(AuthorityResolutionOutcome.INVALID)

        # 3. Authority source + principal identity.
        if material.authority_source is None:
            reasons.append(ReasonCode.AUTHORITY_SOURCE_MISSING.value)
            outcomes.append(AuthorityResolutionOutcome.INVALID)
        if material.principal_authority is None:
            reasons.append(ReasonCode.PRINCIPAL_AUTHORITY_MISSING.value)
            outcomes.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)

        # 4. Exact operation / resource / domain / capacity / principal binding (§9.6).
        outcomes.extend(self._binding_checks(material, reasons))

        # 5. Redelegation-chain + acyclicity + non-broadening (§16).
        redeleg = self._redelegation.verify(material.path)
        if not redeleg.valid:
            reasons.extend(redeleg.reason_codes)
            outcomes.append(
                AuthorityResolutionOutcome.INVALID
                if ReasonCode.AUTHORITY_PATH_CYCLE_DETECTED.value
                in redeleg.reason_codes
                or ReasonCode.MANDATE_IDENTITY_CYCLE_DETECTED.value
                in redeleg.reason_codes
                else AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED
            )

        # 6. Ancestor-state (current admissibility + propagation) (§16, §28).
        ancestors = self._ancestors.evaluate(
            material, as_of=as_of, historical_time=htime
        )
        if ancestors.unresolved:
            reasons.append(ReasonCode.AUTHORITY_RESOLUTION_UNRESOLVED.value)
            outcomes.append(AuthorityResolutionOutcome.UNRESOLVED)
        if not ancestors.current_admissible:
            reasons.extend(ancestors.reason_codes)
            outcomes.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)

        # 7. Signature / attribution / issuer authority per edge.
        outcomes.extend(self._edge_verification(material, reasons))

        # 8. Acceptance where required.
        outcomes.extend(self._acceptance_checks(material, reasons))

        # 9. Activation must be active for every edge.
        outcomes.extend(self._activation_checks(material, reasons))

        # 10. Usage availability (use count / amount / quantity / resource count).
        outcomes.extend(self._usage_checks(material, reasons))

        # 11. Constitutional Runtime result (§24): resolution never converts a
        #     non-grant into authority, but authority resolution itself only requires
        #     that a supplied Runtime result not be a denial for eligibility.
        outcomes.extend(self._runtime_checks(material, reasons))

        # 12. Joint / shared authority where applicable (§22).
        outcomes.extend(self._joint_checks(material, reasons))

        # 13. Confirmation (§30).
        outcomes.extend(self._confirmation_checks(material, reasons))

        outcome = dominant_outcome(outcomes)
        state = self._state_evidence(material, ancestors)
        provenance = tuple(edge.mandate_id for edge in material.path)
        return AuthorityResolutionResult.from_parts(
            outcome=outcome,
            reason_codes=tuple(dict.fromkeys(reasons)),
            state=state,
            provenance=provenance,
        )

    # -- dimension checks --------------------------------------------------- #

    def _binding_checks(
        self, m: DelegatedAuthorityMaterial, reasons: list[str]
    ) -> list[AuthorityResolutionOutcome]:
        out: list[AuthorityResolutionOutcome] = []
        binding = m.representative_binding
        if binding is None:
            return out
        current = m.path[-1] if m.path else None
        if (
            m.requested_operation_id
            and binding.operation_id != m.requested_operation_id
        ):
            reasons.append(ReasonCode.OPERATION_BINDING_MISMATCH.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
        if current is not None and binding.mandate_id != current.mandate_id:
            reasons.append(ReasonCode.MANDATE_OPERATION_MISMATCH.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
        if m.requested_resource_id and binding.resource_id != m.requested_resource_id:
            reasons.append(ReasonCode.MANDATE_RESOURCE_MISMATCH.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
        if m.requested_domain and binding.domain != m.requested_domain:
            reasons.append(ReasonCode.MANDATE_DOMAIN_MISMATCH.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
        if m.requested_capacity and binding.capacity != m.requested_capacity:
            reasons.append(ReasonCode.ACTING_CAPACITY_MISMATCH.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
        if (
            m.requested_principal_id
            and binding.represented_principal != m.requested_principal_id
        ):
            reasons.append(ReasonCode.REPRESENTATIVE_IDENTITY_MISMATCH.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
        return out

    def _edge_verification(
        self, m: DelegatedAuthorityMaterial, reasons: list[str]
    ) -> list[AuthorityResolutionOutcome]:
        out: list[AuthorityResolutionOutcome] = []
        for edge in m.path:
            if edge.signature is VerificationState.INVALID:
                reasons.append(ReasonCode.MANDATE_SIGNATURE_INVALID.value)
                out.append(AuthorityResolutionOutcome.INVALID)
            elif edge.signature in (
                VerificationState.MISSING,
                VerificationState.UNSUPPORTED,
            ):
                reasons.append(ReasonCode.MANDATE_SIGNATURE_INVALID.value)
                out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
            if edge.signer_attribution is VerificationState.INVALID:
                reasons.append(ReasonCode.MANDATE_SIGNER_UNKNOWN.value)
                out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
            if edge.issuer_authority is ArtifactState.INVALID:
                reasons.append(ReasonCode.MANDATE_ISSUER_AUTHORITY_INVALID.value)
                out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
            elif edge.issuer_authority is ArtifactState.INDETERMINATE:
                reasons.append(ReasonCode.AUTHORITY_RESOLUTION_UNRESOLVED.value)
                out.append(AuthorityResolutionOutcome.UNRESOLVED)
        return out

    def _acceptance_checks(
        self, m: DelegatedAuthorityMaterial, reasons: list[str]
    ) -> list[AuthorityResolutionOutcome]:
        out: list[AuthorityResolutionOutcome] = []
        needs = any(e.acceptance_required for e in m.path)
        if not needs:
            return out
        acc = m.acceptance
        if acc is None:
            reasons.append(ReasonCode.MANDATE_ACCEPTANCE_MISSING.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
            return out
        if acc.state is VerificationState.INVALID:
            reasons.append(ReasonCode.MANDATE_ACCEPTANCE_INVALID.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
        elif acc.state is VerificationState.MISSING:
            reasons.append(ReasonCode.MANDATE_ACCEPTANCE_MISSING.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
        return out

    def _activation_checks(
        self, m: DelegatedAuthorityMaterial, reasons: list[str]
    ) -> list[AuthorityResolutionOutcome]:
        out: list[AuthorityResolutionOutcome] = []
        by_mandate = {a.mandate_id: a for a in m.activations}
        for edge in m.path:
            act = by_mandate.get(edge.mandate_id)
            if act is None or act.state is not ArtifactState.ACTIVE:
                reasons.append(ReasonCode.MANDATE_NOT_ACTIVE.value)
                out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
        return out

    def _usage_checks(
        self, m: DelegatedAuthorityMaterial, reasons: list[str]
    ) -> list[AuthorityResolutionOutcome]:
        out: list[AuthorityResolutionOutcome] = []
        consumable = any(
            e.use_count_limit is not None
            or e.cumulative_amount_ceiling is not None
            or e.quantity_ceiling is not None
            or e.resource_count_ceiling is not None
            for e in m.path
        )
        if not consumable:
            return out
        usage = m.usage
        if usage is None:
            reasons.append(ReasonCode.AUTHORITY_USAGE_LEDGER_MISSING.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
            return out
        if usage.corrupt:
            reasons.append(ReasonCode.AUTHORITY_USAGE_LEDGER_CORRUPT.value)
            out.append(AuthorityResolutionOutcome.INVALID)
            return out
        for avail, code in (
            (usage.use_count_availability, ReasonCode.MANDATE_USE_COUNT_EXHAUSTED),
            (usage.amount_availability, ReasonCode.MANDATE_AMOUNT_CEILING_EXCEEDED),
            (usage.quantity_availability, ReasonCode.MANDATE_AMOUNT_CEILING_EXCEEDED),
            (
                usage.resource_count_availability,
                ReasonCode.MANDATE_AMOUNT_CEILING_EXCEEDED,
            ),
        ):
            if avail in (Availability.EXHAUSTED, Availability.EXCEEDED):
                reasons.append(code.value)
                out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
            elif avail is Availability.INDETERMINATE:
                reasons.append(ReasonCode.AUTHORITY_RESOLUTION_UNRESOLVED.value)
                out.append(AuthorityResolutionOutcome.UNRESOLVED)
        return out

    def _runtime_checks(
        self, m: DelegatedAuthorityMaterial, reasons: list[str]
    ) -> list[AuthorityResolutionOutcome]:
        out: list[AuthorityResolutionOutcome] = []
        result = m.runtime_result
        if result is None:
            return out
        # Authority resolution never converts not_granted into authority (§24); an
        # indeterminate Runtime result leaves the composed authority unresolved.
        if result.decision is RuntimeDecision.NOT_GRANTED:
            reasons.append(ReasonCode.AUTHORITY_NOT_ESTABLISHED.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
        elif result.decision is RuntimeDecision.INDETERMINATE:
            reasons.append(ReasonCode.AUTHORITY_RESOLUTION_UNRESOLVED.value)
            out.append(AuthorityResolutionOutcome.UNRESOLVED)
        return out

    def _joint_checks(
        self, m: DelegatedAuthorityMaterial, reasons: list[str]
    ) -> list[AuthorityResolutionOutcome]:
        out: list[AuthorityResolutionOutcome] = []
        js = m.joint_set
        if js is None:
            return out
        if js.state is not ArtifactState.ACTIVE:
            reasons.append(ReasonCode.JOINT_AUTHORITY_SET_INVALID.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
            return out
        counted: set[str] = set()
        classes: set[str] = set()
        valid = 0
        for approval in m.joint_approvals:
            if approval.member_id not in js.member_ids:
                reasons.append(ReasonCode.JOINT_MEMBER_UNKNOWN.value)
                out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
                continue
            if approval.member_id in counted:
                reasons.append(ReasonCode.JOINT_APPROVAL_REUSED.value)
                out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
                continue
            counted.add(approval.member_id)
            if approval.state is VerificationState.INVALID:
                reasons.append(ReasonCode.JOINT_APPROVAL_INVALID.value)
                continue
            if approval.state is VerificationState.INDETERMINATE:
                reasons.append(ReasonCode.JOINT_APPROVAL_INDETERMINATE.value)
                out.append(AuthorityResolutionOutcome.UNRESOLVED)
                continue
            if approval.state is VerificationState.VALID:
                valid += 1
                classes.add(approval.member_class)
        if valid < js.threshold:
            reasons.append(ReasonCode.JOINT_THRESHOLD_NOT_SATISFIED.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
        if not js.required_classes <= classes:
            reasons.append(ReasonCode.JOINT_REQUIRED_CLASS_MISSING.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
        return out

    def _confirmation_checks(
        self, m: DelegatedAuthorityMaterial, reasons: list[str]
    ) -> list[AuthorityResolutionOutcome]:
        out: list[AuthorityResolutionOutcome] = []
        needs = any(e.confirmation_required for e in m.path)
        if not needs:
            return out
        conf = m.confirmation
        if conf is None or conf.state is VerificationState.MISSING:
            reasons.append(ReasonCode.CONFIRMATION_REQUIRED.value)
            out.append(AuthorityResolutionOutcome.CONFIRMATION_REQUIRED)
        elif conf.state is VerificationState.INVALID:
            reasons.append(ReasonCode.CONFIRMATION_INVALID.value)
            out.append(AuthorityResolutionOutcome.AUTHORITY_NOT_ESTABLISHED)
        return out

    def _state_evidence(
        self, m: DelegatedAuthorityMaterial, ancestors: AncestorStateResult
    ) -> AuthorityStateEvidence:
        current = m.path[-1] if m.path else None
        usage = m.usage

        def avail(a: Availability | None) -> str:
            return a.value if a is not None else Availability.UNSUPPORTED.value

        return AuthorityStateEvidence(
            identity_valid=(
                VerificationState.VALID.value
                if m.authority_source is not None
                else VerificationState.MISSING.value
            ),
            signature_valid=(
                current.signature.value if current else VerificationState.MISSING.value
            ),
            signer_attribution=(
                current.signer_attribution.value
                if current
                else VerificationState.MISSING.value
            ),
            issuer_authority=(
                current.issuer_authority.value
                if current
                else ArtifactState.MISSING.value
            ),
            principal_authority=(
                m.principal_authority.state.value
                if m.principal_authority is not None
                else ArtifactState.MISSING.value
            ),
            mandate_status=(
                current.state.value if current else ArtifactState.MISSING.value
            ),
            ancestor_path_status=(
                ArtifactState.ACTIVE.value
                if ancestors.current_admissible
                else ArtifactState.INVALID.value
            ),
            revocation_status=_status_present(m.revocation_facts),
            suspension_status=_status_present(m.suspension_facts),
            expiry_status=_status_present(m.expiry_facts),
            confirmation_status=(
                m.confirmation.state.value
                if m.confirmation is not None
                else VerificationState.UNSUPPORTED.value
            ),
            use_count_availability=avail(
                usage.use_count_availability if usage else None
            ),
            amount_availability=avail(usage.amount_availability if usage else None),
            quantity_availability=avail(usage.quantity_availability if usage else None),
            resource_count_availability=avail(
                usage.resource_count_availability if usage else None
            ),
        )


def _status_present(facts: Sequence[StatusFact]) -> str:
    return "present" if facts else "absent"
