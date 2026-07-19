"""Executable RFC-0035 Representative n[act] Profile v1 service (private).

Implements canonical construction, canonicalization, signing, parsing, and
verification for the RFC-0035 Representative n[act] Profile v1 (RFC-0035 §26; RFC-0001
additive amendment) *through the existing public n[act] contract model*
(:class:`~intentics.runtime.RepresentativeNActProfileV1`). It does
not create a second n[act] hierarchy.

Boundaries (RFC-0035 §26, §27, §23):

* Issuance requires **both** a canonical Runtime ``granted`` decision and a Final
  Authority Resolution Result of ``authority_established`` (§24); issuance never
  infers, repairs, executes, or consumes usage (availability, reservation,
  consumption, and execution remain distinct — §27).
* Verification reports each dimension separately (structure, digest, signature,
  signer attribution, issuer/principal authority, authority origin/path, activation,
  Runtime result, resolution binding, capacity/principal/mandate/operation/resource/
  domain matches, restriction/validity preservation, revocation/suspension/expiry/
  supersession, and every consumable-limit availability). It never returns only a
  final Boolean, and it emits only closed RFC-0035 §34 reason codes.
* No ambient clock, no connector, no external effect, no private-module dependency.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Protocol

from intentics.runtime._internal.delegated_authority import (
    DELEGATED_AUTHORITY_CANONICALIZATION_V1,
    REPRESENTATIVE_NACT_PROFILE_V1,
    AuthorityResolutionOutcome,
    RepresentativeNActProfileV1,
)
from intentics.runtime._internal.delegated_authority_service import (
    Availability,
    ReasonCode,
    RuntimeDecision,
    VerificationState,
)

REPRESENTATIVE_NACT_SCHEMA_VERSION = "1.0"


class RepresentativeIssuanceOutcome(str, Enum):
    ISSUED = "issued"
    NOT_ISSUED = "not_issued"


class RepresentativeVerificationOutcome(str, Enum):
    VERIFIED = "verified"
    REJECTED = "rejected"
    UNRESOLVED = "unresolved"


# --------------------------------------------------------------------------- #
# Signing / verification collaborators (supplied; no ambient key discovery).
# --------------------------------------------------------------------------- #


class RepresentativeNActSigner(Protocol):
    """A supplied signer. Signing binds an already-constructed canonical payload."""

    @property
    def key_id(self) -> str: ...

    @property
    def algorithm(self) -> str: ...

    def sign(self, payload: bytes) -> str: ...


class RepresentativeNActSignatureVerifier(Protocol):
    """A supplied signature/attribution verifier (no keyring discovery here)."""

    def is_known_signer(self, signer_key_id: str) -> bool: ...

    def attributes_to_issuer(self, signer_key_id: str, issuer_id: str) -> bool: ...

    def verify(
        self, payload: bytes, signature: str, *, signer_key_id: str, algorithm: str
    ) -> bool: ...


# --------------------------------------------------------------------------- #
# Canonicalization (RFC-0035 canonicalization contract).
# --------------------------------------------------------------------------- #


def _profile_body(profile: RepresentativeNActProfileV1) -> dict[str, Any]:
    """The normative, signature-excluded body used for canonicalization + digest."""
    return {
        "schema_identifier": profile.schema_identifier,
        "schema_version": profile.schema_version,
        "nact_id": profile.nact_id,
        "operation_id": profile.operation_id,
        "resource_id": profile.resource_id,
        "constitutional_domain": profile.constitutional_domain,
        "acting_actor": profile.acting_actor,
        "acting_capacity": profile.acting_capacity,
        "represented_principal": profile.represented_principal,
        "mandate_id": profile.mandate_id,
        "authority_path_ids": list(profile.authority_path_ids),
        "authority_path_digests": list(profile.authority_path_digests),
        "resolution_digest": profile.resolution_digest,
        "effective_scope": list(profile.effective_scope),
        "effective_restrictions": list(profile.effective_restrictions),
        "effective_validity": list(profile.effective_validity),
        "execution_count_limit": profile.execution_count_limit,
        "cumulative_amount_state": profile.cumulative_amount_state,
        "per_operation_amount_ceiling": profile.per_operation_amount_ceiling,
        "quantity_state": profile.quantity_state,
        "resource_count_state": profile.resource_count_state,
        "issuer_id": profile.issuer_id,
        "issuer_authority_id": profile.issuer_authority_id,
        "signer_key_id": profile.signer_key_id,
        "signature_algorithm": profile.signature_algorithm,
        "canonicalization_contract": profile.canonicalization_contract,
    }


def canonical_payload(profile: RepresentativeNActProfileV1) -> bytes:
    """Deterministic canonical bytes of the signature-excluded profile body."""
    if profile.canonicalization_contract != DELEGATED_AUTHORITY_CANONICALIZATION_V1:
        raise ValueError("unsupported canonicalization contract")
    return json.dumps(
        _profile_body(profile), sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def canonical_digest(profile: RepresentativeNActProfileV1) -> str:
    """The deterministic content digest of the signature-excluded profile body."""
    return hashlib.sha256(canonical_payload(profile)).hexdigest()


def parse_profile(data: dict[str, Any]) -> RepresentativeNActProfileV1:
    """Parse a mapping into a validated Representative n[act] profile.

    Rejects an executable payload structurally (the model's ``__post_init__`` enforces
    the prohibition, positive execution count, and path/digest alignment).
    """
    if "executable_payload" in data and data["executable_payload"] is not None:
        raise ValueError("executable payload is prohibited")
    return RepresentativeNActProfileV1(
        schema_identifier=data["schema_identifier"],
        schema_version=data["schema_version"],
        nact_id=data["nact_id"],
        operation_id=data["operation_id"],
        resource_id=data["resource_id"],
        constitutional_domain=data["constitutional_domain"],
        acting_actor=data["acting_actor"],
        acting_capacity=data["acting_capacity"],
        represented_principal=data["represented_principal"],
        mandate_id=data["mandate_id"],
        authority_path_ids=tuple(data["authority_path_ids"]),
        authority_path_digests=tuple(data["authority_path_digests"]),
        resolution_digest=data["resolution_digest"],
        effective_scope=tuple(data["effective_scope"]),
        effective_restrictions=tuple(data["effective_restrictions"]),
        effective_validity=(
            data["effective_validity"][0],
            data["effective_validity"][1],
        ),
        execution_count_limit=int(data["execution_count_limit"]),
        cumulative_amount_state=data["cumulative_amount_state"],
        per_operation_amount_ceiling=data.get("per_operation_amount_ceiling"),
        quantity_state=data["quantity_state"],
        resource_count_state=data["resource_count_state"],
        issuer_id=data["issuer_id"],
        issuer_authority_id=data["issuer_authority_id"],
        signer_key_id=data["signer_key_id"],
        signature_algorithm=data["signature_algorithm"],
        signature=data["signature"],
        canonicalization_contract=data.get(
            "canonicalization_contract", DELEGATED_AUTHORITY_CANONICALIZATION_V1
        ),
    )


# --------------------------------------------------------------------------- #
# Issuance (RFC-0035 §24, §26).
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class RepresentativeNActDraft:
    """The unsigned normative content the issuance service will bind and sign."""

    nact_id: str
    operation_id: str
    resource_id: str
    constitutional_domain: str
    acting_actor: str
    acting_capacity: str
    represented_principal: str
    mandate_id: str
    authority_path_ids: tuple[str, ...]
    authority_path_digests: tuple[str, ...]
    resolution_digest: str
    effective_scope: tuple[str, ...]
    effective_restrictions: tuple[str, ...]
    effective_validity: tuple[str, str]
    execution_count_limit: int
    cumulative_amount_state: str
    per_operation_amount_ceiling: str | None
    quantity_state: str
    resource_count_state: str
    issuer_id: str
    issuer_authority_id: str


@dataclass(frozen=True, slots=True)
class RepresentativeIssuanceGate:
    """The canonical gating facts the issuance service checks (RFC-0035 §24, §26)."""

    runtime_decision: RuntimeDecision
    authority_outcome: AuthorityResolutionOutcome
    all_activations_active: bool
    ancestor_admissible: bool
    ancestor_unresolved: bool
    acting_capacity_matches: bool
    represented_principal_matches: bool
    operation_matches: bool
    resource_matches: bool
    domain_matches: bool
    confirmation_complete: bool
    restriction_intersection_nonempty: bool
    validity_intersection_nonempty: bool
    use_limits_permit: bool
    revocation_present: bool
    suspension_present: bool
    expiry_present: bool
    supersession_present: bool


@dataclass(frozen=True, slots=True)
class RepresentativeIssuanceResult:
    outcome: RepresentativeIssuanceOutcome
    profile: RepresentativeNActProfileV1 | None
    reason_codes: tuple[str, ...]


class RepresentativeNActService:
    """Public RFC-0035 Representative n[act] Profile v1 construction + verification."""

    def issue(
        self,
        draft: RepresentativeNActDraft,
        gate: RepresentativeIssuanceGate,
        *,
        signer: RepresentativeNActSigner,
    ) -> RepresentativeIssuanceResult:
        """Issue only when every RFC-0035 §24/§26 condition holds; otherwise refuse.

        Issuance verifies availability but MUST NOT consume usage state (§27); the
        distinction between availability verification, reservation, consumption, and
        execution is preserved — this service performs availability verification and
        signing only.
        """
        reasons: list[str] = []
        if gate.runtime_decision is not RuntimeDecision.GRANTED:
            reasons.append(ReasonCode.AUTHORITY_NOT_ESTABLISHED.value)
        if (
            gate.authority_outcome
            is not AuthorityResolutionOutcome.AUTHORITY_ESTABLISHED
        ):
            reasons.append(gate.authority_outcome.value)
        if not gate.all_activations_active:
            reasons.append(ReasonCode.MANDATE_NOT_ACTIVE.value)
        if gate.ancestor_unresolved:
            reasons.append(ReasonCode.AUTHORITY_RESOLUTION_UNRESOLVED.value)
        if not gate.ancestor_admissible:
            reasons.append(ReasonCode.REDELEGATION_PARENT_INACTIVE.value)
        if not gate.acting_capacity_matches:
            reasons.append(ReasonCode.ACTING_CAPACITY_MISMATCH.value)
        if not gate.represented_principal_matches:
            reasons.append(ReasonCode.REPRESENTATIVE_IDENTITY_MISMATCH.value)
        if not gate.operation_matches:
            reasons.append(ReasonCode.OPERATION_BINDING_MISMATCH.value)
        if not gate.resource_matches:
            reasons.append(ReasonCode.MANDATE_RESOURCE_MISMATCH.value)
        if not gate.domain_matches:
            reasons.append(ReasonCode.MANDATE_DOMAIN_MISMATCH.value)
        if not gate.confirmation_complete:
            reasons.append(ReasonCode.CONFIRMATION_REQUIRED.value)
        if not gate.restriction_intersection_nonempty:
            reasons.append(ReasonCode.AUTHORITY_RESTRICTION_INTERSECTION_EMPTY.value)
        if not gate.validity_intersection_nonempty:
            reasons.append(ReasonCode.AUTHORITY_VALIDITY_INTERSECTION_EMPTY.value)
        if not gate.use_limits_permit:
            reasons.append(ReasonCode.MANDATE_USE_COUNT_EXHAUSTED.value)
        if gate.revocation_present:
            reasons.append(ReasonCode.MANDATE_REVOKED.value)
        if gate.suspension_present:
            reasons.append(ReasonCode.MANDATE_SUSPENDED.value)
        if gate.expiry_present:
            reasons.append(ReasonCode.MANDATE_EXPIRED.value)
        if gate.supersession_present:
            reasons.append(ReasonCode.MANDATE_SUPERSEDED.value)
        if reasons:
            return RepresentativeIssuanceResult(
                RepresentativeIssuanceOutcome.NOT_ISSUED,
                None,
                tuple(dict.fromkeys(reasons)),
            )
        profile = self._construct_and_sign(draft, signer)
        return RepresentativeIssuanceResult(
            RepresentativeIssuanceOutcome.ISSUED, profile, ()
        )

    def _construct_and_sign(
        self, draft: RepresentativeNActDraft, signer: RepresentativeNActSigner
    ) -> RepresentativeNActProfileV1:
        unsigned = RepresentativeNActProfileV1(
            schema_identifier=REPRESENTATIVE_NACT_PROFILE_V1,
            schema_version=REPRESENTATIVE_NACT_SCHEMA_VERSION,
            nact_id=draft.nact_id,
            operation_id=draft.operation_id,
            resource_id=draft.resource_id,
            constitutional_domain=draft.constitutional_domain,
            acting_actor=draft.acting_actor,
            acting_capacity=draft.acting_capacity,
            represented_principal=draft.represented_principal,
            mandate_id=draft.mandate_id,
            authority_path_ids=draft.authority_path_ids,
            authority_path_digests=draft.authority_path_digests,
            resolution_digest=draft.resolution_digest,
            effective_scope=draft.effective_scope,
            effective_restrictions=draft.effective_restrictions,
            effective_validity=draft.effective_validity,
            execution_count_limit=draft.execution_count_limit,
            cumulative_amount_state=draft.cumulative_amount_state,
            per_operation_amount_ceiling=draft.per_operation_amount_ceiling,
            quantity_state=draft.quantity_state,
            resource_count_state=draft.resource_count_state,
            issuer_id=draft.issuer_id,
            issuer_authority_id=draft.issuer_authority_id,
            signer_key_id=signer.key_id,
            signature_algorithm=signer.algorithm,
            signature="",
        )
        signature = signer.sign(canonical_payload(unsigned))
        return _with_signature(unsigned, signature)

    # -- verification ------------------------------------------------------- #

    def verify(
        self,
        profile: RepresentativeNActProfileV1,
        material: RepresentativeVerificationMaterial,
        *,
        signature_verifier: RepresentativeNActSignatureVerifier,
    ) -> RepresentativeNActVerificationResult:
        """Verify a Representative n[act] with separate per-dimension results."""
        reasons: list[str] = []

        structural = (
            profile.executable_payload is None and profile.execution_count_limit >= 1
        )
        if not structural:
            reasons.append(ReasonCode.EXECUTABLE_PAYLOAD_PROHIBITED.value)

        digest_ok = canonical_digest(profile) == material.expected_body_digest
        if not digest_ok:
            reasons.append(ReasonCode.MANDATE_DIGEST_MISMATCH.value)

        signer_known = signature_verifier.is_known_signer(profile.signer_key_id)
        signature_ok = signer_known and signature_verifier.verify(
            canonical_payload(profile),
            profile.signature,
            signer_key_id=profile.signer_key_id,
            algorithm=profile.signature_algorithm,
        )
        signature_state = (
            VerificationState.VALID if signature_ok else VerificationState.INVALID
        )
        if not signer_known:
            reasons.append(ReasonCode.MANDATE_SIGNER_UNKNOWN.value)
        elif not signature_ok:
            reasons.append(ReasonCode.MANDATE_SIGNATURE_INVALID.value)

        attribution_ok = signature_verifier.attributes_to_issuer(
            profile.signer_key_id, profile.issuer_id
        )
        if not attribution_ok:
            reasons.append(ReasonCode.MANDATE_SIGNER_UNKNOWN.value)

        if material.issuer_authority is not VerificationState.VALID:
            reasons.append(ReasonCode.MANDATE_ISSUER_AUTHORITY_INVALID.value)
        if material.principal_authority is not VerificationState.VALID:
            reasons.append(ReasonCode.PRINCIPAL_AUTHORITY_INVALID.value)

        origin_ok = material.authority_origin_valid
        if not origin_ok:
            reasons.append(ReasonCode.AUTHORITY_SOURCE_MISMATCH.value)
        path_ok = (
            material.authority_path_valid
            and tuple(profile.authority_path_ids) == material.expected_path_ids
            and tuple(profile.authority_path_digests) == material.expected_path_digests
        )
        if not path_ok:
            reasons.append(ReasonCode.AUTHORITY_PATH_CYCLE_DETECTED.value)

        if not material.all_activations_active:
            reasons.append(ReasonCode.MANDATE_NOT_ACTIVE.value)
        if material.runtime_decision is RuntimeDecision.NOT_GRANTED:
            reasons.append(ReasonCode.AUTHORITY_NOT_ESTABLISHED.value)
        elif material.runtime_decision is RuntimeDecision.INDETERMINATE:
            reasons.append(ReasonCode.AUTHORITY_RESOLUTION_UNRESOLVED.value)

        resolution_ok = (
            profile.resolution_digest == material.expected_resolution_digest
            and material.authority_outcome
            is AuthorityResolutionOutcome.AUTHORITY_ESTABLISHED
        )
        if not resolution_ok:
            reasons.append(ReasonCode.AUTHORITY_NOT_ESTABLISHED.value)

        reasons.extend(self._match_reasons(profile, material))
        reasons.extend(self._preservation_reasons(profile, material))
        reasons.extend(self._status_reasons(material))
        reasons.extend(self._availability_reasons(material))

        outcome = self._outcome(reasons, material)
        return RepresentativeNActVerificationResult(
            structural_valid=structural,
            digest_valid=digest_ok,
            signature_valid=signature_state,
            signer_attribution=(
                VerificationState.VALID if attribution_ok else VerificationState.INVALID
            ),
            issuer_authority=material.issuer_authority,
            principal_authority=material.principal_authority,
            authority_origin_valid=origin_ok,
            authority_path_valid=path_ok,
            mandate_activation=material.all_activations_active,
            runtime_result=material.runtime_decision,
            resolution_binding_valid=resolution_ok,
            acting_capacity_match=profile.acting_capacity == material.expected_capacity,
            represented_principal_match=(
                profile.represented_principal == material.expected_principal
            ),
            mandate_match=profile.mandate_id == material.expected_mandate_id,
            operation_match=profile.operation_id == material.expected_operation_id,
            resource_match=profile.resource_id == material.expected_resource_id,
            domain_match=profile.constitutional_domain == material.expected_domain,
            restriction_preservation=material.restrictions_preserved,
            validity_ok=material.validity_ok,
            revocation=material.revocation,
            suspension=material.suspension,
            expiry=material.expiry,
            supersession=material.supersession,
            use_count_availability=material.use_count_availability,
            cumulative_amount_availability=material.cumulative_amount_availability,
            per_operation_amount_availability=material.per_operation_amount_availability,
            quantity_availability=material.quantity_availability,
            resource_count_availability=material.resource_count_availability,
            executable_payload_absent=profile.executable_payload is None,
            final_outcome=outcome,
            reason_codes=tuple(dict.fromkeys(reasons)),
        )

    def _match_reasons(
        self,
        profile: RepresentativeNActProfileV1,
        m: RepresentativeVerificationMaterial,
    ) -> list[str]:
        reasons: list[str] = []
        if profile.acting_capacity != m.expected_capacity:
            reasons.append(ReasonCode.ACTING_CAPACITY_MISMATCH.value)
        if profile.represented_principal != m.expected_principal:
            reasons.append(ReasonCode.REPRESENTATIVE_IDENTITY_MISMATCH.value)
        if profile.mandate_id != m.expected_mandate_id:
            reasons.append(ReasonCode.MANDATE_OPERATION_MISMATCH.value)
        if profile.operation_id != m.expected_operation_id:
            reasons.append(ReasonCode.OPERATION_BINDING_MISMATCH.value)
        if profile.resource_id != m.expected_resource_id:
            reasons.append(ReasonCode.MANDATE_RESOURCE_MISMATCH.value)
        if profile.constitutional_domain != m.expected_domain:
            reasons.append(ReasonCode.MANDATE_DOMAIN_MISMATCH.value)
        return reasons

    def _preservation_reasons(
        self,
        profile: RepresentativeNActProfileV1,
        m: RepresentativeVerificationMaterial,
    ) -> list[str]:
        reasons: list[str] = []
        if not m.restrictions_preserved:
            reasons.append(ReasonCode.MANDATE_RESTRICTION_BROADENED.value)
        if not m.validity_ok:
            reasons.append(ReasonCode.MANDATE_VALIDITY_BROADENED.value)
        if profile.execution_count_limit > m.max_execution_count:
            reasons.append(ReasonCode.MANDATE_USE_COUNT_EXHAUSTED.value)
        return reasons

    def _status_reasons(self, m: RepresentativeVerificationMaterial) -> list[str]:
        reasons: list[str] = []
        if m.revocation:
            reasons.append(ReasonCode.MANDATE_REVOKED.value)
        if m.suspension:
            reasons.append(ReasonCode.MANDATE_SUSPENDED.value)
        if m.expiry:
            reasons.append(ReasonCode.MANDATE_EXPIRED.value)
        if m.supersession:
            reasons.append(ReasonCode.MANDATE_SUPERSEDED.value)
        return reasons

    def _availability_reasons(self, m: RepresentativeVerificationMaterial) -> list[str]:
        reasons: list[str] = []
        for avail in (
            m.use_count_availability,
            m.cumulative_amount_availability,
            m.per_operation_amount_availability,
            m.quantity_availability,
            m.resource_count_availability,
        ):
            if avail in (Availability.EXHAUSTED, Availability.EXCEEDED):
                reasons.append(ReasonCode.MANDATE_USE_COUNT_EXHAUSTED.value)
        return reasons

    def _outcome(
        self, reasons: list[str], m: RepresentativeVerificationMaterial
    ) -> RepresentativeVerificationOutcome:
        if not reasons:
            return RepresentativeVerificationOutcome.VERIFIED
        unresolved_only = set(reasons) <= {
            ReasonCode.AUTHORITY_RESOLUTION_UNRESOLVED.value
        }
        if unresolved_only or (
            m.runtime_decision is RuntimeDecision.INDETERMINATE
            and set(reasons)
            <= {
                ReasonCode.AUTHORITY_RESOLUTION_UNRESOLVED.value,
                ReasonCode.AUTHORITY_NOT_ESTABLISHED.value,
            }
        ):
            return RepresentativeVerificationOutcome.UNRESOLVED
        return RepresentativeVerificationOutcome.REJECTED


def _with_signature(
    profile: RepresentativeNActProfileV1, signature: str
) -> RepresentativeNActProfileV1:
    return RepresentativeNActProfileV1(
        schema_identifier=profile.schema_identifier,
        schema_version=profile.schema_version,
        nact_id=profile.nact_id,
        operation_id=profile.operation_id,
        resource_id=profile.resource_id,
        constitutional_domain=profile.constitutional_domain,
        acting_actor=profile.acting_actor,
        acting_capacity=profile.acting_capacity,
        represented_principal=profile.represented_principal,
        mandate_id=profile.mandate_id,
        authority_path_ids=profile.authority_path_ids,
        authority_path_digests=profile.authority_path_digests,
        resolution_digest=profile.resolution_digest,
        effective_scope=profile.effective_scope,
        effective_restrictions=profile.effective_restrictions,
        effective_validity=profile.effective_validity,
        execution_count_limit=profile.execution_count_limit,
        cumulative_amount_state=profile.cumulative_amount_state,
        per_operation_amount_ceiling=profile.per_operation_amount_ceiling,
        quantity_state=profile.quantity_state,
        resource_count_state=profile.resource_count_state,
        issuer_id=profile.issuer_id,
        issuer_authority_id=profile.issuer_authority_id,
        signer_key_id=profile.signer_key_id,
        signature_algorithm=profile.signature_algorithm,
        signature=signature,
        canonicalization_contract=profile.canonicalization_contract,
    )


@dataclass(frozen=True, slots=True)
class RepresentativeVerificationMaterial:
    """Supplied canonical facts a Representative n[act] check is verified against."""

    expected_body_digest: str
    expected_resolution_digest: str
    authority_outcome: AuthorityResolutionOutcome
    runtime_decision: RuntimeDecision
    issuer_authority: VerificationState
    principal_authority: VerificationState
    authority_origin_valid: bool
    authority_path_valid: bool
    expected_path_ids: tuple[str, ...]
    expected_path_digests: tuple[str, ...]
    all_activations_active: bool
    expected_capacity: str
    expected_principal: str
    expected_mandate_id: str
    expected_operation_id: str
    expected_resource_id: str
    expected_domain: str
    restrictions_preserved: bool
    validity_ok: bool
    max_execution_count: int
    revocation: bool = False
    suspension: bool = False
    expiry: bool = False
    supersession: bool = False
    use_count_availability: Availability = Availability.AVAILABLE
    cumulative_amount_availability: Availability = Availability.AVAILABLE
    per_operation_amount_availability: Availability = Availability.AVAILABLE
    quantity_availability: Availability = Availability.AVAILABLE
    resource_count_availability: Availability = Availability.AVAILABLE


@dataclass(frozen=True, slots=True)
class RepresentativeNActVerificationResult:
    """Structured per-dimension verification result (never only a final Boolean)."""

    structural_valid: bool
    digest_valid: bool
    signature_valid: VerificationState
    signer_attribution: VerificationState
    issuer_authority: VerificationState
    principal_authority: VerificationState
    authority_origin_valid: bool
    authority_path_valid: bool
    mandate_activation: bool
    runtime_result: RuntimeDecision
    resolution_binding_valid: bool
    acting_capacity_match: bool
    represented_principal_match: bool
    mandate_match: bool
    operation_match: bool
    resource_match: bool
    domain_match: bool
    restriction_preservation: bool
    validity_ok: bool
    revocation: bool
    suspension: bool
    expiry: bool
    supersession: bool
    use_count_availability: Availability
    cumulative_amount_availability: Availability
    per_operation_amount_availability: Availability
    quantity_availability: Availability
    resource_count_availability: Availability
    executable_payload_absent: bool
    final_outcome: RepresentativeVerificationOutcome
    reason_codes: tuple[str, ...] = field(default_factory=tuple)
