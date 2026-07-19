"""Executable RFC-0035 delegated-authority proof + historical verification (private).

Implements two executable public services:

* the **Delegated Authority Proof Core** builder (RFC-0035 §32) and its separate
  **Assurance Envelope** (variable assurance evidence never alters Proof Core
  identity); and
* the **complete historical delegated-authority verifier** (RFC-0035 §33; RFC-0011
  additive amendment), which loads the exact original artifact versions through a
  *supplied* historical store, verifies each artifact's identity/digest/schema/
  canonicalization/dependencies/path-position/as-of relevance, and reports missing
  and corrupt artifacts individually.

Boundaries (RFC-0035 §33; RFC-0011 amendment): the historical verifier substitutes no
current artifact, rule, membership, approval, or reason-code registry; issues no
authority; activates no mandate; issues no n[act]; mutates no usage state; invokes no
connector; and claims no execution or external effect. Historical validity and current
admissibility are reported separately. No ambient clock is read — the supplied as-of
time governs. Only closed RFC-0035 §34 reason codes are emitted.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any, Protocol

from intentics.runtime._internal.delegated_authority_service import ReasonCode

DELEGATED_PROOF_SCHEMA = "intentics.delegated.proof-core.v1"
DELEGATED_ASSURANCE_SCHEMA = "intentics.delegated.assurance-envelope.v1"


# --------------------------------------------------------------------------- #
# Delegated Authority Proof Core + Assurance Envelope (RFC-0035 §32).
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class DelegatedAuthorityProofCore:
    """Deterministic Delegated Authority Proof Core (RFC-0035 §32).

    Binds the complete verified chain. Its identity is the digest of the bound fields
    only; variable assurance evidence is carried separately (§32) and never alters this
    identity. The Proof Core is constructed *before* any Assurance Envelope (§10).
    """

    operation_id: str
    acting_actor: str
    acting_capacity: str
    represented_principal: str
    authority_origin_id: str
    mandate_chain_ids: tuple[str, ...]
    acceptance_ids: tuple[str, ...]
    activation_result_ids: tuple[str, ...]
    representative_act_binding_id: str
    joint_authority_set_id: str | None
    joint_approval_ids: tuple[str, ...]
    runtime_input_id: str
    runtime_result_id: str
    final_resolution_result_id: str
    representative_nact_id: str
    usage_evidence_digest: str
    revocation_fact_ids: tuple[str, ...]
    suspension_fact_ids: tuple[str, ...]
    outcome: str
    reason_codes: tuple[str, ...]
    provenance: tuple[str, ...]
    schema: str = DELEGATED_PROOF_SCHEMA

    def body(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "operation_id": self.operation_id,
            "acting_actor": self.acting_actor,
            "acting_capacity": self.acting_capacity,
            "represented_principal": self.represented_principal,
            "authority_origin_id": self.authority_origin_id,
            "mandate_chain_ids": list(self.mandate_chain_ids),
            "acceptance_ids": list(self.acceptance_ids),
            "activation_result_ids": list(self.activation_result_ids),
            "representative_act_binding_id": self.representative_act_binding_id,
            "joint_authority_set_id": self.joint_authority_set_id,
            "joint_approval_ids": list(self.joint_approval_ids),
            "runtime_input_id": self.runtime_input_id,
            "runtime_result_id": self.runtime_result_id,
            "final_resolution_result_id": self.final_resolution_result_id,
            "representative_nact_id": self.representative_nact_id,
            "usage_evidence_digest": self.usage_evidence_digest,
            "revocation_fact_ids": list(self.revocation_fact_ids),
            "suspension_fact_ids": list(self.suspension_fact_ids),
            "outcome": self.outcome,
            "reason_codes": list(self.reason_codes),
            "provenance": list(self.provenance),
        }

    @property
    def digest(self) -> str:
        return hashlib.sha256(
            json.dumps(self.body(), sort_keys=True, separators=(",", ":")).encode(
                "utf-8"
            )
        ).hexdigest()


@dataclass(frozen=True, slots=True)
class DelegatedAuthorityAssuranceEnvelope:
    """Variable assurance evidence bound to a completed Proof Core (RFC-0035 §32).

    The envelope binds the Proof Core digest but MUST NOT alter Proof Core identity; it
    carries only variable verification times, verifier identities, trust decisions, and
    disclosure metadata.
    """

    proof_core_digest: str
    verifier_id: str
    verification_time: str
    disclosure_profile_id: str | None = None
    trust_decision: str | None = None
    schema: str = DELEGATED_ASSURANCE_SCHEMA

    def bind(
        self, proof: DelegatedAuthorityProofCore
    ) -> DelegatedAuthorityAssuranceEnvelope:
        if self.proof_core_digest != proof.digest:
            raise ValueError("assurance envelope must bind the exact Proof Core digest")
        return self


def build_proof_core(**fields: Any) -> DelegatedAuthorityProofCore:
    """Construct a Delegated Authority Proof Core from the verified chain (§32)."""
    return DelegatedAuthorityProofCore(**fields)


# --------------------------------------------------------------------------- #
# Historical delegated-authority verification (RFC-0035 §33).
# --------------------------------------------------------------------------- #


class HistoricalArtifactClass(str, Enum):
    """The exact original artifact classes a historical verification loads (§33)."""

    AUTHORITY_SOURCE = "authority_source"
    PRINCIPAL_AUTHORITY = "principal_authority"
    DELEGATION_MANDATE = "delegation_mandate"
    PARENT_MANDATE = "parent_mandate"
    REDELEGATION_EDGE = "redelegation_edge"
    MANDATE_ACCEPTANCE = "mandate_acceptance"
    MANDATE_ACTIVATION = "mandate_activation"
    REPRESENTATIVE_ACT_BINDING = "representative_act_binding"
    JOINT_AUTHORITY_SET = "joint_authority_set"
    JOINT_MEMBERSHIP_VERSION = "joint_membership_version"
    JOINT_APPROVAL = "joint_approval"
    RUNTIME_INPUT = "runtime_input"
    RUNTIME_RESULT = "runtime_result"
    FINAL_RESOLUTION_RESULT = "final_resolution_result"
    REPRESENTATIVE_NACT = "representative_nact"
    USAGE_EVIDENCE = "usage_evidence"
    REVOCATION_FACT = "revocation_fact"
    SUSPENSION_FACT = "suspension_fact"
    PROOF_CORE = "proof_core"
    ASSURANCE_ENVELOPE = "assurance_envelope"


@dataclass(frozen=True, slots=True)
class HistoricalArtifactRequest:
    """A request to load one exact original artifact (§33)."""

    artifact_id: str
    artifact_class: HistoricalArtifactClass
    expected_digest: str
    expected_schema: str
    expected_canonicalization: str
    dependency_ids: tuple[str, ...] = ()
    path_position: int | None = None


@dataclass(frozen=True, slots=True)
class HistoricalArtifact:
    """An exact original artifact returned by a supplied historical store (§33)."""

    artifact_id: str
    artifact_class: HistoricalArtifactClass
    digest: str
    schema: str
    canonicalization: str
    created_as_of: str
    dependency_ids: tuple[str, ...] = ()
    path_position: int | None = None
    corrupt: bool = False


class HistoricalArtifactStore(Protocol):
    """A supplied read-only historical store (no discovery, no current substitution)."""

    def get(self, artifact_id: str) -> HistoricalArtifact | None: ...


@dataclass(frozen=True, slots=True)
class HistoricalArtifactFailure:
    artifact_id: str
    artifact_class: HistoricalArtifactClass
    reason_code: str


class HistoricalVerificationOutcome(str, Enum):
    HISTORICALLY_VALID = "historically_valid"
    INCOMPLETE = "incomplete"
    CORRUPT = "corrupt"
    PROOF_TAMPERED = "proof_tampered"


@dataclass(frozen=True, slots=True)
class HistoricalVerificationResult:
    """Separated historical-verification result (RFC-0035 §33)."""

    outcome: HistoricalVerificationOutcome
    historically_valid: bool
    current_admissible: bool
    loaded_artifact_ids: tuple[str, ...]
    missing: tuple[HistoricalArtifactFailure, ...]
    corrupt: tuple[HistoricalArtifactFailure, ...]
    proof_integrity_ok: bool
    current_state_differences: tuple[str, ...]
    reason_codes: tuple[str, ...]
    as_of: str


class HistoricalDelegatedAuthorityVerifier:
    """Complete public historical delegated-authority loader + verifier (RFC-0035 §33).

    Loads the exact original artifacts through a *supplied* historical store, verifying
    each artifact's identity, digest, schema, canonicalization, dependency identities,
    path position, and as-of relevance. It collects the **complete** failure inventory
    (missing + corrupt) rather than stopping at the first failure, and reports
    historical validity separately from current admissibility. It substitutes nothing
    current, issues nothing, mutates nothing, invokes no connector, and reads no clock.
    """

    def verify(
        self,
        requests: Sequence[HistoricalArtifactRequest],
        store: HistoricalArtifactStore,
        *,
        as_of: str,
        expected_proof_digest: str | None = None,
        actual_proof: DelegatedAuthorityProofCore | None = None,
        current_state_differences: Sequence[str] = (),
        include_assurance: bool = False,
    ) -> HistoricalVerificationResult:
        if not as_of:
            raise ValueError("as_of is required; ambient clocks are prohibited")
        loaded: list[str] = []
        missing: list[HistoricalArtifactFailure] = []
        corrupt: list[HistoricalArtifactFailure] = []
        reasons: list[str] = []

        for req in requests:
            if (
                not include_assurance
                and req.artifact_class is HistoricalArtifactClass.ASSURANCE_ENVELOPE
            ):
                continue
            artifact = store.get(req.artifact_id)
            if artifact is None or artifact.created_as_of > as_of:
                # Absent, or a later (current) version not relevant at the supplied
                # historical time — never substitute the current artifact (§33).
                missing.append(
                    HistoricalArtifactFailure(
                        req.artifact_id,
                        req.artifact_class,
                        ReasonCode.HISTORICAL_AUTHORITY_ARTIFACT_MISSING.value,
                    )
                )
                continue
            failure = _check_artifact(req, artifact)
            if failure is not None:
                corrupt.append(failure)
                continue
            loaded.append(req.artifact_id)

        if missing:
            reasons.append(ReasonCode.HISTORICAL_AUTHORITY_ARTIFACT_MISSING.value)
        if corrupt:
            reasons.append(ReasonCode.HISTORICAL_AUTHORITY_ARTIFACT_CORRUPT.value)

        proof_ok = True
        if expected_proof_digest is not None:
            if actual_proof is None:
                proof_ok = False
                reasons.append(ReasonCode.DELEGATED_PROOF_DIGEST_MISMATCH.value)
            elif actual_proof.digest != expected_proof_digest:
                proof_ok = False
                reasons.append(ReasonCode.DELEGATED_PROOF_TAMPERED.value)

        outcome = _historical_outcome(missing, corrupt, proof_ok)
        historically_valid = not missing and not corrupt and proof_ok
        return HistoricalVerificationResult(
            outcome=outcome,
            historically_valid=historically_valid,
            current_admissible=len(current_state_differences) == 0,
            loaded_artifact_ids=tuple(loaded),
            missing=tuple(missing),
            corrupt=tuple(corrupt),
            proof_integrity_ok=proof_ok,
            current_state_differences=tuple(current_state_differences),
            reason_codes=tuple(dict.fromkeys(reasons)),
            as_of=as_of,
        )


def _check_artifact(
    req: HistoricalArtifactRequest, artifact: HistoricalArtifact
) -> HistoricalArtifactFailure | None:
    reason = ReasonCode.HISTORICAL_AUTHORITY_ARTIFACT_CORRUPT.value
    if artifact.corrupt:
        return HistoricalArtifactFailure(req.artifact_id, req.artifact_class, reason)
    if artifact.artifact_class is not req.artifact_class:
        return HistoricalArtifactFailure(req.artifact_id, req.artifact_class, reason)
    if artifact.digest != req.expected_digest:
        return HistoricalArtifactFailure(req.artifact_id, req.artifact_class, reason)
    if artifact.schema != req.expected_schema:
        return HistoricalArtifactFailure(req.artifact_id, req.artifact_class, reason)
    if artifact.canonicalization != req.expected_canonicalization:
        return HistoricalArtifactFailure(req.artifact_id, req.artifact_class, reason)
    if tuple(artifact.dependency_ids) != tuple(req.dependency_ids):
        return HistoricalArtifactFailure(req.artifact_id, req.artifact_class, reason)
    if req.path_position is not None and artifact.path_position != req.path_position:
        return HistoricalArtifactFailure(req.artifact_id, req.artifact_class, reason)
    return None


def _historical_outcome(
    missing: Sequence[HistoricalArtifactFailure],
    corrupt: Sequence[HistoricalArtifactFailure],
    proof_ok: bool,
) -> HistoricalVerificationOutcome:
    if not proof_ok:
        return HistoricalVerificationOutcome.PROOF_TAMPERED
    if corrupt:
        return HistoricalVerificationOutcome.CORRUPT
    if missing:
        return HistoricalVerificationOutcome.INCOMPLETE
    return HistoricalVerificationOutcome.HISTORICALLY_VALID
