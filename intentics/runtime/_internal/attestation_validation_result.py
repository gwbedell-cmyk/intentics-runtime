"""Private definition of the attestation validation result.

This module defines the **typed output shape** a *future* attestation validator may
return: :class:`AttestationValidationResult`. It carries the RFC-0009 judgment
across its **four separate axes** - structural validity, attestation lifecycle
status, attestor-authority status, and trust status - **without performing any of
the underlying evaluation**.

**Representation, not computation.** This object records outcomes that some other
component produced; it computes none of them. It does **not** validate an
attestation, compute lifecycle status, evaluate a validity window, process a
withdrawal or supersession claim, verify a signature, resolve attestor authority,
apply trust policy, evaluate a package, or make any decision. It may *represent*
that a validator found something valid/invalid/indeterminate, active/expired/...,
trusted/not_trusted, etc. - but it never derives those outcomes.

**Four axes, kept separate (RFC-0009).** The axes are carried as four independent
status values and are **never** collapsed into a single allow/deny/authorize
decision or an aggregate "valid_attestation" boolean:

* ``structural_status`` (:class:`AttestationStructuralStatus`: valid / invalid /
  indeterminate);
* ``lifecycle_status`` (the Sprint 34 :class:`AttestationLifecycleStatus`);
* ``attestor_authority_status`` (the existing :class:`AuthorityStatus`, carried
  verbatim - authority is **not** re-resolved here);
* ``trust_status`` (the canonical RFC-0010 :class:`TrustResultStatus`: trusted /
  not_trusted / indeterminate - carried verbatim; there is no trust policy evaluator
  here). Since Sprint 48 this axis uses the one canonical trust vocabulary;
  ``AttestationTrustStatus`` is retained only as a compatibility alias to
  :class:`TrustResultStatus`.

An unassessed axis is ``indeterminate`` (each vocabulary has that member); it is
never guessed and never defaulted to a positive value. ``structural_status`` valid
is not trust; ``lifecycle_status`` active is not trust; attestor-authority active is
not trust; ``trust_status`` trusted is not authorization; a signature result is
neither trust nor authorization.

**Reasons vs. errors.** ``reasons`` (:class:`AttestationValidationReason`) record
*honest validation conditions or indeterminacy* (why an axis is what it is); an
``error`` (:class:`RuntimeErrorDetail`) records a *malformed result or a failed
evaluation process*. An honest "not valid" or "indeterminate" is a reason, never an
error.

This is a private module. Consumers must import the validation result through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from enum import Enum
from typing import Any

from intentics.runtime._internal.attestation import AttestationLifecycleStatus
from intentics.runtime._internal.authority import AuthorityStatus
from intentics.runtime._internal.result import RuntimeErrorDetail, RuntimeResult
from intentics.runtime._internal.trust_status import TrustResultStatus
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _require_non_empty_str,
)


class AttestationStructuralStatus(Enum):
    """The structural-validity axis of attestation judgment (RFC-0009).

    ``valid`` / ``invalid`` are the determinate outcomes of a structural check;
    ``indeterminate`` means the check could not be determined from the admitted
    material (never that it is valid or invalid). This enum only *names* the
    outcomes; nothing here performs a structural check.
    """

    VALID = "valid"
    INVALID = "invalid"
    INDETERMINATE = "indeterminate"


# Compatibility alias (Sprint 48). ``AttestationTrustStatus`` was introduced in
# Sprint 39 as an attestation-scoped placeholder before the RFC-0010 trust module
# existed. It is now the same object as the canonical ``TrustResultStatus`` - not a
# separate independent enum - and is retained under this name only for backward
# compatibility. New code should use ``TrustResultStatus`` directly. Because it is an
# alias, ``AttestationTrustStatus is TrustResultStatus`` and the two share every
# member (``AttestationTrustStatus.TRUSTED is TrustResultStatus.TRUSTED``, etc.).
AttestationTrustStatus = TrustResultStatus


@dataclass(frozen=True, slots=True)
class AttestationValidationReason:
    """A structured, machine-readable reason for a validation outcome.

    A *reason* is an honest validation condition or indeterminacy (why an axis is
    what it is) - distinct from an ``error`` (a malformed result or failed
    evaluation process). ``code`` and ``message`` are required; ``details`` is an
    optional string-to-string map.
    """

    code: str
    message: str
    details: Mapping[str, str] = dataclass_field(default_factory=lambda: _EMPTY_STR_MAP)

    def __post_init__(self) -> None:
        object.__setattr__(self, "code", _require_non_empty_str(self.code, "code"))
        object.__setattr__(
            self, "message", _require_non_empty_str(self.message, "message")
        )
        object.__setattr__(
            self, "details", _freeze_str_mapping(self.details, "details")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "details": dict(self.details),
        }


@dataclass(frozen=True, slots=True)
class AttestationValidationResult:
    """An immutable result carrying the four RFC-0009 attestation-judgment axes.

    It echoes the identity of the validation question and the attestation, and
    records the four axis outcomes plus optional signature evidence, reasons,
    errors, and metadata. It is representation only: it computes nothing, collapses
    the axes into no decision, and carries no aggregate ``valid_attestation``
    boolean.

    Fields:

    * ``validation_id`` / ``trace_id`` - identity of the validation question.
    * ``attestation_id`` / ``attestation_version`` - identity of the attestation
      judged.
    * ``structural_status`` / ``lifecycle_status`` / ``attestor_authority_status`` /
      ``trust_status`` - the four RFC-0009 axes, each a status value (an unassessed
      axis is ``indeterminate``).
    * ``signature_verification_result`` - optional already-computed
      :class:`RuntimeResult` for a prior signature verification (not performed here).
    * ``reasons`` - optional honest validation conditions / indeterminacy.
    * ``errors`` - optional malformed-result / failed-process details.
    * ``metadata`` - optional descriptive string-to-string metadata.
    """

    validation_id: str
    trace_id: str
    attestation_id: str
    attestation_version: str
    structural_status: AttestationStructuralStatus
    lifecycle_status: AttestationLifecycleStatus
    attestor_authority_status: AuthorityStatus
    trust_status: TrustResultStatus
    signature_verification_result: RuntimeResult | None = None
    reasons: Sequence[AttestationValidationReason] = ()
    errors: Sequence[RuntimeErrorDetail] = ()
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        for name in (
            "validation_id",
            "trace_id",
            "attestation_id",
            "attestation_version",
        ):
            object.__setattr__(
                self, name, _require_non_empty_str(getattr(self, name), name)
            )
        if not isinstance(self.structural_status, AttestationStructuralStatus):
            raise TypeError(
                "structural_status must be an AttestationStructuralStatus, "
                f"got {type(self.structural_status).__name__}"
            )
        if not isinstance(self.lifecycle_status, AttestationLifecycleStatus):
            raise TypeError(
                "lifecycle_status must be an AttestationLifecycleStatus, "
                f"got {type(self.lifecycle_status).__name__}"
            )
        if not isinstance(self.attestor_authority_status, AuthorityStatus):
            raise TypeError(
                "attestor_authority_status must be an AuthorityStatus, "
                f"got {type(self.attestor_authority_status).__name__}"
            )
        if not isinstance(self.trust_status, TrustResultStatus):
            raise TypeError(
                "trust_status must be a TrustResultStatus, "
                f"got {type(self.trust_status).__name__}"
            )
        if self.signature_verification_result is not None and not isinstance(
            self.signature_verification_result, RuntimeResult
        ):
            raise TypeError(
                "signature_verification_result must be a RuntimeResult, "
                f"got {type(self.signature_verification_result).__name__}"
            )
        object.__setattr__(
            self,
            "reasons",
            _freeze_object_tuple(self.reasons, AttestationValidationReason, "reasons"),
        )
        object.__setattr__(
            self,
            "errors",
            _freeze_object_tuple(self.errors, RuntimeErrorDetail, "errors"),
        )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "validation_id": self.validation_id,
            "trace_id": self.trace_id,
            "attestation_id": self.attestation_id,
            "attestation_version": self.attestation_version,
            "structural_status": self.structural_status.value,
            "lifecycle_status": self.lifecycle_status.value,
            "attestor_authority_status": self.attestor_authority_status.value,
            "trust_status": self.trust_status.value,
            "signature_verification_result": (
                None
                if self.signature_verification_result is None
                else self.signature_verification_result.to_dict()
            ),
            "reasons": [reason.to_dict() for reason in self.reasons],
            "errors": [error.to_dict() for error in self.errors],
            "metadata": dict(self.metadata),
        }
