"""Private definition of the attestation validation input.

This module defines a **typed, immutable, closed** input object that a *future*
attestation validator may consume: :class:`AttestationValidationInput`. It pins
down the exact attestation-validation question being asked - the attestation under
review, the declared purpose/jurisdiction and expectations it is checked against -
together with the **supporting materials** explicitly admitted for that question.

**Closed input, by construction.** Like the authority resolution input, this object
is the *only* thing a validator is meant to read. It performs **no** external
calls, **no** registry access, **no** network/filesystem access, and carries **no**
hidden context. It admits only what the caller supplies and infers nothing from
missing data: an absent optional field is simply absent, never guessed.

**Input, not answer.** This object does not validate the attestation. It does
**not** compute lifecycle status, evaluate a validity window, process a withdrawal
or supersession claim, apply lifecycle precedence, canonicalize or verify a
signature, resolve attestor authority, apply trust policy, evaluate a package, or
make any decision. It **preserves** its attestation and supporting attestations
verbatim, in order, without selecting among them or mutating them.

**Pre-computed results are data.** ``attestor_authority_result`` (an
:class:`AuthorityResolutionResult`) and ``signature_verification_result`` (a
:class:`RuntimeResult`) are *already-computed* outcomes produced by other layers and
passed in as input. Carrying an authority resolution result does **not** resolve
authority; carrying a signature-verification result does **not** verify a signature.
This input neither performs nor re-interprets them - a later validator does.

Time is data. ``reference_time`` is an *optional* as-of instant supplied by the
caller; if present it must be timezone-aware. The Runtime never calls the clock to
fill it, and this sprint computes no lifecycle status from it.

A structurally valid attestation is neither *trusted* (a trust-policy concern) nor
*authoritative* (an attestor-authority concern). This object carries attestations
and results; it makes no judgment about them.

This is a private module. Consumers must import the validation input through the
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
    AttestationSubjectReference,
    AttestationSubjectType,
)
from intentics.runtime._internal.authority_resolution_result import (
    AuthorityResolutionResult,
)
from intentics.runtime._internal.result import RuntimeResult
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _require_aware_datetime,
    _require_non_empty_str,
)


@dataclass(frozen=True, slots=True)
class AttestationValidationInput:
    """An immutable, closed input describing one attestation-validation question.

    It binds the attestation under review to the expectations it is checked against
    and the supporting material admitted for it. It is typed and structurally
    validated; it validates nothing, computes no status, verifies nothing, resolves
    nothing, and makes no decision.

    Fields:

    * ``validation_id`` - stable identifier of this validation question.
    * ``trace_id`` - the request/trace identifier this question belongs to.
    * ``attestation`` - the :class:`Attestation` under review (required).
    * ``declared_purpose`` - the purpose the attestation is checked for.
    * ``declared_jurisdiction`` - optional jurisdiction token the check is scoped to.
    * ``subject_reference`` - optional expected subject the attestation must be about
      (an :class:`AttestationSubjectReference`).
    * ``expected_subject_type`` - optional expected RFC-0009 subject type.
    * ``expected_claim_type`` - optional expected RFC-0009 claim type.
    * ``attestor_authority_result`` - optional *already-computed*
      :class:`AuthorityResolutionResult` for the attestor's authority (produced by
      the authority layer, not resolved here).
    * ``signature_verification_result`` - optional *already-computed*
      :class:`RuntimeResult` reporting a prior signature verification (not performed
      here).
    * ``reference_time`` - optional as-of instant; if present it must be
      timezone-aware. Input data only - never sourced from a clock, and no lifecycle
      status is computed from it here.
    * ``supporting_attestations`` - optional supporting attestations (e.g. cited
      withdrawal/supersession/issuance attestations), preserved verbatim and in
      order; duplicates and versions are kept, never deduplicated or selected.
    * ``metadata`` - optional descriptive string-to-string metadata.

    The object is *closed*: it reads only these supplied values and never consults a
    registry, the network, the filesystem, a clock, or any ambient context.
    """

    validation_id: str
    trace_id: str
    attestation: Attestation
    declared_purpose: str
    declared_jurisdiction: str | None = None
    subject_reference: AttestationSubjectReference | None = None
    expected_subject_type: AttestationSubjectType | None = None
    expected_claim_type: AttestationClaimType | None = None
    attestor_authority_result: AuthorityResolutionResult | None = None
    signature_verification_result: RuntimeResult | None = None
    reference_time: datetime | None = None
    supporting_attestations: Sequence[Attestation] = ()
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        for name in ("validation_id", "trace_id", "declared_purpose"):
            object.__setattr__(
                self, name, _require_non_empty_str(getattr(self, name), name)
            )
        if not isinstance(self.attestation, Attestation):
            raise TypeError(
                "attestation must be an Attestation, "
                f"got {type(self.attestation).__name__}"
            )
        if self.declared_jurisdiction is not None:
            object.__setattr__(
                self,
                "declared_jurisdiction",
                _require_non_empty_str(
                    self.declared_jurisdiction, "declared_jurisdiction"
                ),
            )
        if self.subject_reference is not None and not isinstance(
            self.subject_reference, AttestationSubjectReference
        ):
            raise TypeError(
                "subject_reference must be an AttestationSubjectReference, "
                f"got {type(self.subject_reference).__name__}"
            )
        if self.expected_subject_type is not None and not isinstance(
            self.expected_subject_type, AttestationSubjectType
        ):
            raise TypeError(
                "expected_subject_type must be an AttestationSubjectType, "
                f"got {type(self.expected_subject_type).__name__}"
            )
        if self.expected_claim_type is not None and not isinstance(
            self.expected_claim_type, AttestationClaimType
        ):
            raise TypeError(
                "expected_claim_type must be an AttestationClaimType, "
                f"got {type(self.expected_claim_type).__name__}"
            )
        if self.attestor_authority_result is not None and not isinstance(
            self.attestor_authority_result, AuthorityResolutionResult
        ):
            raise TypeError(
                "attestor_authority_result must be an AuthorityResolutionResult, "
                f"got {type(self.attestor_authority_result).__name__}"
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
        # Preserve supporting attestations verbatim and in order: normalize to an
        # immutable tuple, validating each is an Attestation. No deduplication and
        # no selection - duplicates and versions are kept.
        object.__setattr__(
            self,
            "supporting_attestations",
            _freeze_object_tuple(
                self.supporting_attestations, Attestation, "supporting_attestations"
            ),
        )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "validation_id": self.validation_id,
            "trace_id": self.trace_id,
            "attestation": self.attestation.to_dict(),
            "declared_purpose": self.declared_purpose,
            "declared_jurisdiction": self.declared_jurisdiction,
            "subject_reference": (
                None
                if self.subject_reference is None
                else self.subject_reference.to_dict()
            ),
            "expected_subject_type": (
                None
                if self.expected_subject_type is None
                else self.expected_subject_type.value
            ),
            "expected_claim_type": (
                None
                if self.expected_claim_type is None
                else self.expected_claim_type.value
            ),
            "attestor_authority_result": (
                None
                if self.attestor_authority_result is None
                else self.attestor_authority_result.to_dict()
            ),
            "signature_verification_result": (
                None
                if self.signature_verification_result is None
                else self.signature_verification_result.to_dict()
            ),
            "reference_time": (
                None if self.reference_time is None else self.reference_time.isoformat()
            ),
            "supporting_attestations": [
                attestation.to_dict() for attestation in self.supporting_attestations
            ],
            "metadata": dict(self.metadata),
        }
