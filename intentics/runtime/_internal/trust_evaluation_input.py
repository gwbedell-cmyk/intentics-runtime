"""Private definition of the trust evaluation input.

This module defines a **typed, immutable, closed** input object that a *future*
trust evaluator may consume: :class:`TrustEvaluationInput`. It pins down the exact
trust question being asked - the :class:`TrustPolicy` to apply and the
:class:`AttestationValidationResult` under consideration - together with the
optional **supporting material** explicitly admitted for that question.

**Closed input, by construction.** Like the attestation validation input (Sprint 38)
and the authority resolution input, this object is the *only* thing a trust evaluator
is meant to read. It performs **no** external calls, **no** registry access
(``TrustPolicyRegistry`` / ``AttestationRegistry`` / ``AuthorityRecordRegistry``),
**no** query (``TrustPolicyQuery`` / ``AttestationQuery``), **no** resolver call,
**no** network/filesystem access, and **no** clock access, and carries **no** hidden
context. It admits only what the caller supplies and infers nothing from missing
data: an absent optional field is simply absent, never guessed.

**Input, not answer.** This object does not evaluate trust. It does **not** evaluate
a policy's accepted filters, apply positive trust grants, apply required-material
rules, apply RFC-0010 trust precedence, resolve a trust anchor, resolve
``trusted_issuers`` / ``trusted_attestors`` / ``trusted_authority_references``,
validate an attestation, verify a signature, resolve authority, evaluate a package,
or make any decision. It **preserves** the trust policy, the attestation validation
result, the supporting validation results, and the trust-anchor references verbatim,
in order, without selecting, combining, interpreting, resolving, or mutating them.

**Pre-computed material is data.** ``signature_verification_result`` (a
:class:`RuntimeResult`) is an *already-computed* outcome produced by another layer and
passed in as input; carrying it does **not** verify a signature.
``trust_anchor_references`` are opaque :class:`TrustAnchorReference` locators (Sprint
41), preserved without resolution. The optional ``issuer_reference`` /
``attestor_reference`` / ``attestor_authority_reference`` are opaque identifier
strings (v1), never dereferenced here.

Time is data. ``reference_time`` is an *optional* as-of instant supplied by the
caller (RFC-0010 does not require it); if present it must be timezone-aware. The
Runtime never calls the clock to fill it, and this sprint computes nothing from it.

Nothing here produces ``trusted`` / ``not_trusted`` / ``indeterminate``: this object
carries the policy and material a later evaluator will read; it makes no judgment
about them.

This is a private module. Consumers must import the evaluation input through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import datetime
from typing import Any

from intentics.runtime._internal.attestation import (
    Attestation,
    AttestationClaimType,
    AttestationSubjectType,
)
from intentics.runtime._internal.attestation_validation_result import (
    AttestationValidationResult,
)
from intentics.runtime._internal.result import RuntimeResult
from intentics.runtime._internal.trust_policy import TrustAnchorReference, TrustPolicy
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _require_aware_datetime,
    _require_non_empty_str,
)

_OPTIONAL_STR_FIELDS = (
    "declared_jurisdiction",
    "claim_scope",
    "issuer_reference",
    "attestor_reference",
    "attestor_authority_reference",
)


@dataclass(frozen=True, slots=True)
class TrustEvaluationInput:
    """An immutable, closed input describing one trust-evaluation question.

    It binds the :class:`TrustPolicy` to apply to the
    :class:`AttestationValidationResult` under consideration, plus the optional
    supporting material admitted for it. It is typed and structurally validated; it
    evaluates nothing, computes no trust status, resolves nothing, and makes no
    decision.

    Fields:

    * ``evaluation_id`` - stable identifier of this trust-evaluation question.
    * ``trace_id`` - the request/trace identifier this question belongs to.
    * ``trust_policy`` - the :class:`TrustPolicy` to apply (required, preserved
      without evaluation).
    * ``attestation_validation_result`` - the :class:`AttestationValidationResult`
      under consideration (required, preserved without reinterpretation).
    * ``declared_purpose`` - the purpose the evaluation is scoped to.
    * ``attestation`` - optional :class:`Attestation` the result pertains to.
    * ``declared_jurisdiction`` - optional jurisdiction token.
    * ``subject_type`` / ``claim_type`` - optional RFC-0009 subject/claim type.
    * ``claim_scope`` - optional opaque scope token.
    * ``issuer_reference`` / ``attestor_reference`` /
      ``attestor_authority_reference`` - optional opaque identifier strings (v1),
      never dereferenced here.
    * ``trust_anchor_references`` - optional opaque :class:`TrustAnchorReference`
      locators, preserved verbatim and in order, without resolution.
    * ``signature_verification_result`` - optional *already-computed*
      :class:`RuntimeResult` reporting a prior signature verification (not performed
      here).
    * ``reference_time`` - optional as-of instant; if present it must be
      timezone-aware. Input data only - never sourced from a clock.
    * ``supporting_attestation_validation_results`` - optional supporting
      :class:`AttestationValidationResult` objects, preserved verbatim and in order;
      duplicates are kept, never deduplicated, selected, or combined.
    * ``metadata`` - optional descriptive string-to-string metadata.

    The object is *closed*: it reads only these supplied values and never consults a
    registry, query, resolver, the network, the filesystem, a clock, or any ambient
    context.
    """

    evaluation_id: str
    trace_id: str
    trust_policy: TrustPolicy
    attestation_validation_result: AttestationValidationResult
    declared_purpose: str
    attestation: Attestation | None = None
    declared_jurisdiction: str | None = None
    subject_type: AttestationSubjectType | None = None
    claim_type: AttestationClaimType | None = None
    claim_scope: str | None = None
    issuer_reference: str | None = None
    attestor_reference: str | None = None
    attestor_authority_reference: str | None = None
    trust_anchor_references: Sequence[TrustAnchorReference] = ()
    signature_verification_result: RuntimeResult | None = None
    reference_time: datetime | None = None
    supporting_attestation_validation_results: Sequence[AttestationValidationResult] = (
        ()
    )
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        for name in ("evaluation_id", "trace_id", "declared_purpose"):
            object.__setattr__(
                self, name, _require_non_empty_str(getattr(self, name), name)
            )
        if not isinstance(self.trust_policy, TrustPolicy):
            raise TypeError(
                "trust_policy must be a TrustPolicy, "
                f"got {type(self.trust_policy).__name__}"
            )
        if not isinstance(
            self.attestation_validation_result, AttestationValidationResult
        ):
            raise TypeError(
                "attestation_validation_result must be an "
                "AttestationValidationResult, got "
                f"{type(self.attestation_validation_result).__name__}"
            )
        if self.attestation is not None and not isinstance(
            self.attestation, Attestation
        ):
            raise TypeError(
                "attestation must be an Attestation, "
                f"got {type(self.attestation).__name__}"
            )
        for name in _OPTIONAL_STR_FIELDS:
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _require_non_empty_str(value, name))
        if self.subject_type is not None and not isinstance(
            self.subject_type, AttestationSubjectType
        ):
            raise TypeError(
                "subject_type must be an AttestationSubjectType, "
                f"got {type(self.subject_type).__name__}"
            )
        if self.claim_type is not None and not isinstance(
            self.claim_type, AttestationClaimType
        ):
            raise TypeError(
                "claim_type must be an AttestationClaimType, "
                f"got {type(self.claim_type).__name__}"
            )
        # Preserve trust-anchor references verbatim and in order (opaque locators,
        # never resolved): normalize to an immutable tuple.
        object.__setattr__(
            self,
            "trust_anchor_references",
            _freeze_object_tuple(
                self.trust_anchor_references,
                TrustAnchorReference,
                "trust_anchor_references",
            ),
        )
        if self.signature_verification_result is not None and not isinstance(
            self.signature_verification_result, RuntimeResult
        ):
            raise TypeError(
                "signature_verification_result must be a RuntimeResult, "
                f"got {type(self.signature_verification_result).__name__}"
            )
        if self.reference_time is not None:
            _require_aware_datetime(self.reference_time, "reference_time")
        # Preserve supporting validation results verbatim and in order: no
        # deduplication, selection, or combination - duplicates are kept.
        object.__setattr__(
            self,
            "supporting_attestation_validation_results",
            _freeze_object_tuple(
                self.supporting_attestation_validation_results,
                AttestationValidationResult,
                "supporting_attestation_validation_results",
            ),
        )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "evaluation_id": self.evaluation_id,
            "trace_id": self.trace_id,
            "trust_policy": self.trust_policy.to_dict(),
            "attestation_validation_result": (
                self.attestation_validation_result.to_dict()
            ),
            "declared_purpose": self.declared_purpose,
            "attestation": (
                None if self.attestation is None else self.attestation.to_dict()
            ),
            "declared_jurisdiction": self.declared_jurisdiction,
            "subject_type": (
                None if self.subject_type is None else self.subject_type.value
            ),
            "claim_type": None if self.claim_type is None else self.claim_type.value,
            "claim_scope": self.claim_scope,
            "issuer_reference": self.issuer_reference,
            "attestor_reference": self.attestor_reference,
            "attestor_authority_reference": self.attestor_authority_reference,
            "trust_anchor_references": [
                reference.to_dict() for reference in self.trust_anchor_references
            ],
            "signature_verification_result": (
                None
                if self.signature_verification_result is None
                else self.signature_verification_result.to_dict()
            ),
            "reference_time": (
                None if self.reference_time is None else self.reference_time.isoformat()
            ),
            "supporting_attestation_validation_results": [
                result.to_dict()
                for result in self.supporting_attestation_validation_results
            ],
            "metadata": dict(self.metadata),
        }
