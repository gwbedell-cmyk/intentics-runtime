"""Private definition of the RFC-0009 attestation object model.

This module defines a **typed, immutable representation** of a constitutional
*attestation* — a **bounded claim** an attestor makes about a constitutional
artifact (RFC-0009). It models the attestation as **data**: an
:class:`Attestation` plus the small typed structures it is built from (principal /
subject / evidence / signature references) and the closed
:class:`AttestationLifecycleStatus`, :class:`AttestationSubjectType`, and
:class:`AttestationClaimType` vocabularies.

An attestation is deliberately **none** of the following: it is not a signature,
not authority, not trust, not package validity, and not a decision (RFC-0009).
Constructing an :class:`Attestation` claims something; it proves nothing, confers
nothing, and decides nothing.

This module is **object model only**. It does **not**:

* validate an attestation, canonicalize it, sign it, or verify a signature;
* resolve ``attestor_authority_reference`` or any other reference;
* resolve attestor authority, apply trust policy, or evaluate any package;
* make any constitutional decision or produce any allow/deny/authorize/enforce/
  escalate/score outcome;
* read a clock, generate randomness, or perform any network / filesystem /
  registry / external / key-management I/O.

**Lifecycle status is represented, not computed.** ``lifecycle_status`` is a
caller-supplied :class:`AttestationLifecycleStatus`; this module never derives
``active`` / ``expired`` / ``withdrawn`` / ``superseded`` / ``indeterminate`` from
the validity window, withdrawal or supersession records, signatures, trust policy,
or authority resolution. The window is validated only for **structural
consistency** (``validity_end`` not before ``validity_start``).

Two claims are especially descriptive-only: an ``authority_revoked`` (or granted /
suspended) ``claim_type`` is a *stated claim*, **not** an actual change to any
authority's status; and a present ``signature_reference`` is an *opaque locator*,
**not** a verified — or even checked — signature.

:func:`dominant_attestation_lifecycle_status` is a **pure ordering helper** over the
RFC-0009 lifecycle precedence (``withdrawn > superseded > expired > indeterminate >
active``). It combines two *already-supplied* status values; it computes nothing
from external facts.

This is a private module. Consumers must import the attestation object model
through the public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import datetime
from enum import Enum
from typing import Any

from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _require_aware_datetime,
    _require_non_empty_str,
)


class AttestationLifecycleStatus(Enum):
    """The RFC-0009 attestation lifecycle status set.

    Exactly one status describes an attestation's lifecycle. ``active`` is the only
    status that affirms a live attestation; ``expired`` / ``withdrawn`` /
    ``superseded`` are the determinate ways it is no longer live; and
    ``indeterminate`` is the one *unresolved* status — the Runtime cannot determine
    the lifecycle from the admitted material, not that it is active or ended.

    This enum only *names* the states. In this object-model sprint, an
    attestation's status is supplied by the caller; it is never computed from time,
    withdrawal/supersession records, signatures, trust, or authority.
    """

    ACTIVE = "active"
    EXPIRED = "expired"
    WITHDRAWN = "withdrawn"
    SUPERSEDED = "superseded"
    INDETERMINATE = "indeterminate"

    @property
    def precedence(self) -> int:
        """The RFC-0009 lifecycle precedence rank (higher rank dominates).

        ``withdrawn > superseded > expired > indeterminate > active``. This is a
        pure property of the status value; it consults no external fact.
        """
        return _LIFECYCLE_PRECEDENCE[self]


# Precedence ranks: higher dominates. Determinate endings dominate ``indeterminate``
# (a determinate "no longer live" outranks "cannot determine"); ``indeterminate``
# dominates ``active`` (a live conclusion is never reached while unresolved).
_LIFECYCLE_PRECEDENCE: Mapping[AttestationLifecycleStatus, int] = {
    AttestationLifecycleStatus.ACTIVE: 0,
    AttestationLifecycleStatus.INDETERMINATE: 1,
    AttestationLifecycleStatus.EXPIRED: 2,
    AttestationLifecycleStatus.SUPERSEDED: 3,
    AttestationLifecycleStatus.WITHDRAWN: 4,
}


def dominant_attestation_lifecycle_status(
    first: AttestationLifecycleStatus, second: AttestationLifecycleStatus
) -> AttestationLifecycleStatus:
    """Return the dominant of two lifecycle values under RFC-0009 precedence.

    This is a **pure combination** of two *already-supplied*
    :class:`AttestationLifecycleStatus` values ("highest precedence wins"). It does
    **not** compute lifecycle status from dates, withdrawal/supersession records,
    signatures, or any external fact; both inputs must already be status values.
    """
    if not isinstance(first, AttestationLifecycleStatus):
        raise TypeError(
            f"first must be an AttestationLifecycleStatus, got {type(first).__name__}"
        )
    if not isinstance(second, AttestationLifecycleStatus):
        raise TypeError(
            "second must be an AttestationLifecycleStatus, "
            f"got {type(second).__name__}"
        )
    return first if first.precedence >= second.precedence else second


class AttestationSubjectType(Enum):
    """The closed RFC-0009 v1 vocabulary of attestation subject kinds.

    Names *what kind* of constitutional artifact an attestation is about. The
    vocabulary is closed in v1; an unsupported subject type cannot be represented
    (a non-member value fails structurally at construction).
    """

    CONSTITUTION_PACKAGE = "constitution_package"
    EVALUATION_RECORD = "evaluation_record"
    EVALUATION_MANIFEST = "evaluation_manifest"
    AUTHORITY_RECORD = "authority_record"
    CRL_RULE_SET = "crl_rule_set"


class AttestationClaimType(Enum):
    """The closed RFC-0009 v1 vocabulary of attestation claim kinds.

    Names *what is being claimed*. The vocabulary is closed in v1; an unsupported
    claim type cannot be represented. Note that ``authority_granted`` /
    ``authority_revoked`` / ``authority_suspended`` are *descriptive claims about*
    authority — they are not, and never perform, an actual authority state change.
    """

    ISSUED_BY = "issued_by"
    APPROVED_FOR_PURPOSE = "approved_for_purpose"
    EVALUATED_UNDER = "evaluated_under"
    CONFORMS_TO_PACKAGE = "conforms_to_package"
    SUPERSEDES = "supersedes"
    REVOKES = "revokes"
    AUTHORITY_GRANTED = "authority_granted"
    AUTHORITY_REVOKED = "authority_revoked"
    AUTHORITY_SUSPENDED = "authority_suspended"


@dataclass(frozen=True, slots=True)
class AttestationPrincipalReference:
    """A reference to the attestor — the party making the claim (RFC-0009).

    A principal is a *named party*, referenced and never embedded as an
    identity-with-secrets. ``key_reference`` is an opaque locator for a public key
    (a key id/URI/fingerprint), never key bytes and never a private key; its
    presence does not imply the key was resolved or any signature verified.

    Naming the attestor is not authenticating it; identity is not authority.
    """

    principal_id: str
    key_reference: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "principal_id",
            _require_non_empty_str(self.principal_id, "principal_id"),
        )
        if self.key_reference is not None:
            object.__setattr__(
                self,
                "key_reference",
                _require_non_empty_str(self.key_reference, "key_reference"),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "principal_id": self.principal_id,
            "key_reference": self.key_reference,
        }


@dataclass(frozen=True, slots=True)
class AttestationSubjectReference:
    """A reference to the artifact an attestation is about (RFC-0009).

    ``reference_id`` is an opaque identifier of the subject artifact, optionally
    pinned to ``reference_version``. It is a locator only — this module resolves,
    dereferences, and validates nothing about the referenced artifact.
    """

    reference_id: str
    reference_version: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "reference_id",
            _require_non_empty_str(self.reference_id, "reference_id"),
        )
        if self.reference_version is not None:
            object.__setattr__(
                self,
                "reference_version",
                _require_non_empty_str(self.reference_version, "reference_version"),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "reference_id": self.reference_id,
            "reference_version": self.reference_version,
        }


@dataclass(frozen=True, slots=True)
class AttestationEvidenceReference:
    """An opaque reference to an artifact evidencing a claim (RFC-0009).

    ``reference_type`` (serialized as ``"type"``) is an opaque kind (``manifest``,
    ``digest``, ``signature``, ``external``, ...); ``value`` is an opaque handle.
    This module defines **no** resolution, dereferencing, fetching, or validation
    of evidence references; a reference's presence asserts nothing about the
    referenced artifact.
    """

    reference_type: str
    value: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "reference_type",
            _require_non_empty_str(self.reference_type, "reference_type"),
        )
        object.__setattr__(self, "value", _require_non_empty_str(self.value, "value"))

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.reference_type, "value": self.value}


@dataclass(frozen=True, slots=True)
class AttestationSignatureReference:
    """An opaque reference to signature material over an attestation (RFC-0009).

    ``reference`` is an opaque locator for a signature artifact; ``algorithm`` and
    ``signer_reference`` are optional opaque descriptors. This is **linkage data
    only**: its presence is **not** a signature, is **not** verified, and is not
    even checked here. Signing and verification are later, separate concerns.
    """

    reference: str
    algorithm: str | None = None
    signer_reference: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "reference", _require_non_empty_str(self.reference, "reference")
        )
        if self.algorithm is not None:
            object.__setattr__(
                self, "algorithm", _require_non_empty_str(self.algorithm, "algorithm")
            )
        if self.signer_reference is not None:
            object.__setattr__(
                self,
                "signer_reference",
                _require_non_empty_str(self.signer_reference, "signer_reference"),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "reference": self.reference,
            "algorithm": self.algorithm,
            "signer_reference": self.signer_reference,
        }


@dataclass(frozen=True, slots=True)
class Attestation:
    """An immutable attestation — a bounded claim about an artifact (RFC-0009).

    An attestation expresses one bounded claim: *attestor asserts ``claim_type`` /
    ``claim_value`` about a ``subject_type`` subject, within ``claim_scope`` /
    ``declared_purpose`` / optional ``declared_jurisdiction`` / window.* It is typed
    and structurally validated; it proves nothing, confers nothing, and decides
    nothing.

    Fields (required first, then optional, per dataclass ordering):

    * ``attestation_id`` / ``attestation_version`` — stable identity of this
      attestation; a new version supersedes prior ones (supersession is a later
      concern, not applied here).
    * ``attestor_reference`` — the claiming principal (a reference, not an identity).
    * ``subject_type`` — the RFC-0009 v1 kind of the subject artifact.
    * ``subject_reference`` — which subject artifact the claim is about.
    * ``claim_type`` — the RFC-0009 v1 kind of claim.
    * ``claim_value`` — the asserted value (opaque, claim-type specific; not
      interpreted here).
    * ``claim_scope`` — the opaque bound within which the claim is asserted.
    * ``declared_purpose`` — the purpose the claim is declared for.
    * ``lifecycle_status`` — a caller-supplied :class:`AttestationLifecycleStatus`.
      **Represented, not computed.**
    * ``attestor_authority_reference`` — optional opaque locator for the authority
      the attestor claims to act under. **Never resolved.**
    * ``declared_jurisdiction`` — optional opaque jurisdiction token.
    * ``validity_start`` / ``validity_end`` — optional timezone-aware window bounds,
      validated only for structural consistency; no expiry is inferred.
    * ``evidence_references`` — optional opaque supporting references.
    * ``package_reference`` / ``evaluation_record_reference`` / ``manifest_reference``
      — optional opaque locators for related artifacts (never resolved).
    * ``signature_reference`` — optional opaque signature locator. Presence is not
      verification.
    * ``metadata`` — optional descriptive string-to-string metadata.
    """

    attestation_id: str
    attestation_version: str
    attestor_reference: AttestationPrincipalReference
    subject_type: AttestationSubjectType
    subject_reference: AttestationSubjectReference
    claim_type: AttestationClaimType
    claim_value: str
    claim_scope: str
    declared_purpose: str
    lifecycle_status: AttestationLifecycleStatus
    attestor_authority_reference: str | None = None
    declared_jurisdiction: str | None = None
    validity_start: datetime | None = None
    validity_end: datetime | None = None
    evidence_references: Sequence[AttestationEvidenceReference] = ()
    package_reference: str | None = None
    evaluation_record_reference: str | None = None
    manifest_reference: str | None = None
    signature_reference: AttestationSignatureReference | None = None
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "attestation_id",
            _require_non_empty_str(self.attestation_id, "attestation_id"),
        )
        object.__setattr__(
            self,
            "attestation_version",
            _require_non_empty_str(self.attestation_version, "attestation_version"),
        )
        if not isinstance(self.attestor_reference, AttestationPrincipalReference):
            raise TypeError(
                "attestor_reference must be an AttestationPrincipalReference, "
                f"got {type(self.attestor_reference).__name__}"
            )
        if not isinstance(self.subject_type, AttestationSubjectType):
            raise TypeError(
                "subject_type must be an AttestationSubjectType, "
                f"got {type(self.subject_type).__name__}"
            )
        if not isinstance(self.subject_reference, AttestationSubjectReference):
            raise TypeError(
                "subject_reference must be an AttestationSubjectReference, "
                f"got {type(self.subject_reference).__name__}"
            )
        if not isinstance(self.claim_type, AttestationClaimType):
            raise TypeError(
                "claim_type must be an AttestationClaimType, "
                f"got {type(self.claim_type).__name__}"
            )
        object.__setattr__(
            self, "claim_value", _require_non_empty_str(self.claim_value, "claim_value")
        )
        object.__setattr__(
            self, "claim_scope", _require_non_empty_str(self.claim_scope, "claim_scope")
        )
        object.__setattr__(
            self,
            "declared_purpose",
            _require_non_empty_str(self.declared_purpose, "declared_purpose"),
        )
        if not isinstance(self.lifecycle_status, AttestationLifecycleStatus):
            raise TypeError(
                "lifecycle_status must be an AttestationLifecycleStatus, "
                f"got {type(self.lifecycle_status).__name__}"
            )
        if self.attestor_authority_reference is not None:
            object.__setattr__(
                self,
                "attestor_authority_reference",
                _require_non_empty_str(
                    self.attestor_authority_reference, "attestor_authority_reference"
                ),
            )
        if self.declared_jurisdiction is not None:
            object.__setattr__(
                self,
                "declared_jurisdiction",
                _require_non_empty_str(
                    self.declared_jurisdiction, "declared_jurisdiction"
                ),
            )
        if self.validity_start is not None:
            _require_aware_datetime(self.validity_start, "validity_start")
        if self.validity_end is not None:
            _require_aware_datetime(self.validity_end, "validity_end")
        if (
            self.validity_start is not None
            and self.validity_end is not None
            and self.validity_end < self.validity_start
        ):
            raise ValueError("validity_end must not be before validity_start")
        object.__setattr__(
            self,
            "evidence_references",
            _freeze_object_tuple(
                self.evidence_references,
                AttestationEvidenceReference,
                "evidence_references",
            ),
        )
        if self.package_reference is not None:
            object.__setattr__(
                self,
                "package_reference",
                _require_non_empty_str(self.package_reference, "package_reference"),
            )
        if self.evaluation_record_reference is not None:
            object.__setattr__(
                self,
                "evaluation_record_reference",
                _require_non_empty_str(
                    self.evaluation_record_reference, "evaluation_record_reference"
                ),
            )
        if self.manifest_reference is not None:
            object.__setattr__(
                self,
                "manifest_reference",
                _require_non_empty_str(self.manifest_reference, "manifest_reference"),
            )
        if self.signature_reference is not None and not isinstance(
            self.signature_reference, AttestationSignatureReference
        ):
            raise TypeError(
                "signature_reference must be an AttestationSignatureReference, "
                f"got {type(self.signature_reference).__name__}"
            )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "attestation_id": self.attestation_id,
            "attestation_version": self.attestation_version,
            "attestor_reference": self.attestor_reference.to_dict(),
            "subject_type": self.subject_type.value,
            "subject_reference": self.subject_reference.to_dict(),
            "claim_type": self.claim_type.value,
            "claim_value": self.claim_value,
            "claim_scope": self.claim_scope,
            "declared_purpose": self.declared_purpose,
            "lifecycle_status": self.lifecycle_status.value,
            "attestor_authority_reference": self.attestor_authority_reference,
            "declared_jurisdiction": self.declared_jurisdiction,
            "validity_start": (
                None if self.validity_start is None else self.validity_start.isoformat()
            ),
            "validity_end": (
                None if self.validity_end is None else self.validity_end.isoformat()
            ),
            "evidence_references": [
                reference.to_dict() for reference in self.evidence_references
            ],
            "package_reference": self.package_reference,
            "evaluation_record_reference": self.evaluation_record_reference,
            "manifest_reference": self.manifest_reference,
            "signature_reference": (
                None
                if self.signature_reference is None
                else self.signature_reference.to_dict()
            ),
            "metadata": dict(self.metadata),
        }
