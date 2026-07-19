"""Public RFC-0035 delegated-authority boundary.

This module deliberately provides typed contracts and immutable artifacts only.
It does not evaluate constitutions, infer authority, issue n[act]s, or execute
operations.  Consumers use these contracts to cross the public Runtime
boundary without creating a parallel authority resolver.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from enum import Enum
from typing import Protocol

RFC_0035_CONTRACT_VERSION = "1.0"
REPRESENTATIVE_NACT_PROFILE_V1 = "intentics.nact.representative.v1"
DELEGATED_AUTHORITY_CANONICALIZATION_V1 = "jcs-sha256-v1"


class AuthorityResolutionOutcome(str, Enum):
    AUTHORITY_ESTABLISHED = "authority_established"
    AUTHORITY_NOT_ESTABLISHED = "authority_not_established"
    CONFIRMATION_REQUIRED = "confirmation_required"
    UNSUPPORTED = "unsupported"
    INVALID = "invalid"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True, slots=True)
class AuthorityStateEvidence:
    identity_valid: str
    signature_valid: str
    signer_attribution: str
    issuer_authority: str
    principal_authority: str
    mandate_status: str
    ancestor_path_status: str
    revocation_status: str
    suspension_status: str
    expiry_status: str
    confirmation_status: str
    use_count_availability: str
    amount_availability: str
    quantity_availability: str
    resource_count_availability: str


@dataclass(frozen=True, slots=True)
class AuthorityResolutionInput:
    """Exact artifact references supplied to the public resolver contract."""

    authority_source_id: str
    principal_authority_id: str
    mandate_id: str
    authority_path_ids: tuple[str, ...]
    acceptance_id: str | None
    activation_id: str
    representative_act_binding_id: str
    joint_authority_set_id: str | None
    joint_approval_ids: tuple[str, ...]
    as_of: str
    revocation_fact_ids: tuple[str, ...]
    suspension_fact_ids: tuple[str, ...]
    expiry_fact_ids: tuple[str, ...]
    supersession_fact_ids: tuple[str, ...]
    usage_state_digest: str
    runtime_input_id: str
    runtime_result_id: str

    def __post_init__(self) -> None:
        if not self.as_of:
            raise ValueError("as_of is required; ambient clocks are prohibited")
        if not self.authority_path_ids:
            raise ValueError("authority_path_ids must not be empty")
        if len(set(self.authority_path_ids)) != len(self.authority_path_ids):
            raise ValueError("authority path identities must be unique")


@dataclass(frozen=True, slots=True)
class AuthorityResolutionResult:
    outcome: AuthorityResolutionOutcome
    reason_codes: tuple[str, ...]
    state: AuthorityStateEvidence
    provenance: tuple[str, ...]
    digest: str

    @classmethod
    def from_parts(
        cls,
        outcome: AuthorityResolutionOutcome,
        reason_codes: tuple[str, ...],
        state: AuthorityStateEvidence,
        provenance: tuple[str, ...],
    ) -> AuthorityResolutionResult:
        body = {
            "outcome": outcome.value,
            "reason_codes": reason_codes,
            "provenance": provenance,
        }
        digest = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        return cls(outcome, reason_codes, state, provenance, digest)


@dataclass(frozen=True, slots=True)
class RepresentativeNActProfileV1:
    schema_identifier: str
    schema_version: str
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
    signer_key_id: str
    signature_algorithm: str
    signature: str
    canonicalization_contract: str = DELEGATED_AUTHORITY_CANONICALIZATION_V1
    executable_payload: None = None

    def __post_init__(self) -> None:
        if self.executable_payload is not None:
            raise ValueError("executable payload is prohibited")
        if self.execution_count_limit < 1:
            raise ValueError("execution count must be positive")
        if len(self.authority_path_ids) != len(self.authority_path_digests):
            raise ValueError("authority path identities and digests must align")


class DelegatedAuthorityResolver(Protocol):
    def resolve(self, request: AuthorityResolutionInput) -> AuthorityResolutionResult:
        """Resolve supplied authority facts without issuing or executing."""


@dataclass(frozen=True, slots=True)
class HistoricalArtifactLoadResult:
    loaded_artifact_ids: tuple[str, ...]
    missing_artifact_ids: tuple[str, ...]
    corrupt_artifact_ids: tuple[str, ...]
    as_of: str
    proof_core_digest: str


class HistoricalDelegatedAuthorityLoader(Protocol):
    def load(
        self,
        artifact_ids: tuple[str, ...],
        *,
        as_of: str,
        include_assurance: bool = False,
    ) -> HistoricalArtifactLoadResult:
        """Load exact historical artifacts; never mutate, issue, or execute."""
