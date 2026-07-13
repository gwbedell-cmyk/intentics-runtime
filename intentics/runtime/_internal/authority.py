"""Private definition of the RFC-0007 authority record object model.

This module defines a **typed, immutable representation** of constitutional
*authority* — the standing of a subject to perform a class of constitutional
operations, conferred by an issuer under stated limits (RFC-0007). It models
authority as **data**: an :class:`AuthorityRecord` (a grant) plus the small,
typed structures it is built from (principal references, scopes, boundaries,
jurisdiction, delegation references, evidence references) and the closed
:class:`AuthorityStatus` state set.

Authority is a **first-class Runtime concept**, and it is deliberately none of
the following: it is not identity, not a signature, not an attestation, not
trust, and not an authorization decision (RFC-0007 §23-§26). Constructing an
:class:`AuthorityRecord` confers nothing and decides nothing.

This module is **object model only**. It does **not**:

* resolve authority against a demand, or locate a covering grant;
* evaluate delegation chains, attenuation, or supersession;
* look up or apply revocation or suspension facts;
* apply trust policy, validate attestations, or evaluate constitution packages;
* make any constitutional decision, or produce any allow/deny/authorize/enforce/
  escalate/score outcome;
* read a clock, generate randomness, or perform any network / filesystem /
  registry / database / external / key-management I/O.

**Status is represented, not computed.** ``status`` is a caller-supplied
:class:`AuthorityStatus`; this module never derives ``active`` / ``expired`` /
``revoked`` / ``suspended`` / ``indeterminate`` from ``valid_from`` /
``valid_until``, from revocation material, from delegation chains, or from any
external record. The temporal window is validated only for **structural
consistency** (``valid_until`` not before ``valid_from``); no expiry is inferred.

:func:`dominant_authority_status` is a **pure ordering helper** over the RFC-0007
§20.3 status precedence (``revoked ► suspended ► expired ► indeterminate ►
active``). It combines two *already-supplied* status values; it resolves nothing
from external facts.

This is a private module. Consumers must import the authority object model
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
    _freeze_str_tuple,
    _require_aware_datetime,
    _require_non_empty_str,
)

# The closed vocabulary of principal roles (RFC-0007 §9). ``principal_kind`` is a
# role-in-this-record, not a global property; the same principal id may be a
# ``subject`` in one record and an ``issuer`` in the next (that is delegation).
_PRINCIPAL_KINDS = frozenset({"issuer", "subject", "delegate"})

# The closed vocabulary of boundary kinds (RFC-0007 §14). Extensible in a later
# RFC; unknown kinds are rejected here rather than silently admitted.
_BOUNDARY_KINDS = frozenset({"context", "purpose", "jurisdiction"})


class AuthorityStatus(Enum):
    """The RFC-0007 §20.1 minimal authority status set.

    Exactly one status describes an authority record, chain, or resolved demand.
    ``active`` is the *only* status that affirms authority; ``expired`` /
    ``revoked`` / ``suspended`` are the determinate ways authority is absent; and
    ``indeterminate`` is the one *unresolved* status — it means the Runtime
    cannot determine authority status from the admitted material, not that
    authority is active, absent, denied, or revoked.

    This enum only *names* the states. In this object-model sprint, a record's
    status is supplied by the caller; it is never computed from time, revocation
    material, delegation chains, or external records.
    """

    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"
    SUSPENDED = "suspended"
    INDETERMINATE = "indeterminate"

    @property
    def precedence(self) -> int:
        """The RFC-0007 §20.3 precedence rank (higher rank dominates).

        ``revoked ► suspended ► expired ► indeterminate ► active``. This is a
        pure property of the status value; it consults no external fact.
        """
        return _STATUS_PRECEDENCE[self]


# Precedence ranks: higher dominates (RFC-0007 §20.3). Determinate negatives
# dominate ``indeterminate`` (a determinate "no" outranks "cannot determine");
# ``indeterminate`` dominates ``active`` (a positive conclusion is never reached
# while a required signal is unresolved).
_STATUS_PRECEDENCE: Mapping[AuthorityStatus, int] = {
    AuthorityStatus.ACTIVE: 0,
    AuthorityStatus.INDETERMINATE: 1,
    AuthorityStatus.EXPIRED: 2,
    AuthorityStatus.SUSPENDED: 3,
    AuthorityStatus.REVOKED: 4,
}


def dominant_authority_status(
    first: AuthorityStatus, second: AuthorityStatus
) -> AuthorityStatus:
    """Return the dominant of two status values under RFC-0007 §20.3 precedence.

    This is a **pure combination** of two *already-supplied* :class:`AuthorityStatus`
    values (the §20.3 "highest wins" rule). It does **not** resolve authority
    status from dates, revocation material, delegation chains, or any external
    fact; both inputs must already be status values.

    Worked rules (RFC-0007 §20.3): ``revoked`` + ``indeterminate`` = ``revoked``;
    ``indeterminate`` + ``active`` = ``indeterminate``; and so on.
    """
    if not isinstance(first, AuthorityStatus):
        raise TypeError(f"first must be an AuthorityStatus, got {type(first).__name__}")
    if not isinstance(second, AuthorityStatus):
        raise TypeError(
            f"second must be an AuthorityStatus, got {type(second).__name__}"
        )
    return first if first.precedence >= second.precedence else second


@dataclass(frozen=True, slots=True)
class AuthorityPrincipalReference:
    """A reference to an authority principal (RFC-0007 §9).

    A principal is a *named party* — referenced, never embedded as an
    identity-with-secrets. ``key_reference`` is an opaque locator for a public
    key (a key id/URI/fingerprint), never key bytes and never a private key; its
    presence does not imply the key was resolved or the record verified.

    Identity here is a name plus an optional key locator; **identity is not
    authority**.
    """

    principal_id: str
    principal_kind: str
    key_reference: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "principal_id",
            _require_non_empty_str(self.principal_id, "principal_id"),
        )
        kind = _require_non_empty_str(self.principal_kind, "principal_kind")
        if kind not in _PRINCIPAL_KINDS:
            raise ValueError(
                f"principal_kind must be one of {sorted(_PRINCIPAL_KINDS)}, "
                f"got {kind!r}"
            )
        object.__setattr__(self, "principal_kind", kind)
        if self.key_reference is not None:
            object.__setattr__(
                self,
                "key_reference",
                _require_non_empty_str(self.key_reference, "key_reference"),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "principal_id": self.principal_id,
            "principal_kind": self.principal_kind,
            "key_reference": self.key_reference,
        }


@dataclass(frozen=True, slots=True)
class AuthorityScope:
    """A structured scope descriptor bounding *what* a grant covers (RFC-0007 §12).

    ``domain`` is the operation family; ``operations`` and ``resources`` are the
    covered operations/resources, with the single element ``"*"`` meaning *all*.
    This object represents the descriptor; it performs no scope *matching*
    (matching is authority resolution, deferred).
    """

    domain: str
    operations: Sequence[str]
    resources: Sequence[str]

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "domain", _require_non_empty_str(self.domain, "domain")
        )
        operations = _freeze_str_tuple(self.operations, "operations")
        if not operations:
            raise ValueError("operations must be a non-empty sequence of str")
        object.__setattr__(self, "operations", operations)
        resources = _freeze_str_tuple(self.resources, "resources")
        if not resources:
            raise ValueError("resources must be a non-empty sequence of str")
        object.__setattr__(self, "resources", resources)

    def to_dict(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "operations": list(self.operations),
            "resources": list(self.resources),
        }


@dataclass(frozen=True, slots=True)
class AuthorityBoundary:
    """An additional condition constraining exercise of a grant (RFC-0007 §14).

    Boundaries make authority context-, purpose-, or jurisdiction-bound.
    ``satisfied_by`` is an opaque reference to the fact/evidence that *would*
    discharge the boundary; it is **not** evaluated here. Representing a boundary
    never asserts it is satisfied.
    """

    kind: str
    reference: str
    satisfied_by: str | None = None

    def __post_init__(self) -> None:
        kind = _require_non_empty_str(self.kind, "kind")
        if kind not in _BOUNDARY_KINDS:
            raise ValueError(
                f"kind must be one of {sorted(_BOUNDARY_KINDS)}, got {kind!r}"
            )
        object.__setattr__(self, "kind", kind)
        object.__setattr__(
            self, "reference", _require_non_empty_str(self.reference, "reference")
        )
        if self.satisfied_by is not None:
            object.__setattr__(
                self,
                "satisfied_by",
                _require_non_empty_str(self.satisfied_by, "satisfied_by"),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "reference": self.reference,
            "satisfied_by": self.satisfied_by,
        }


@dataclass(frozen=True, slots=True)
class AuthorityEvidenceReference:
    """An opaque reference to an artifact that evidences a grant (RFC-0007 §21).

    ``reference_type`` (serialized as ``"type"``) is an opaque kind (``manifest``,
    ``digest``, ``signature``, ``external``, …); ``value`` is an opaque handle.
    This module defines **no** resolution, dereferencing, fetching, or validation
    of evidence references; a reference's presence asserts nothing about the
    referenced artifact's validity.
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
class AuthorityDelegationReference:
    """A reference to a delegating/parent authority (RFC-0007 §16-§17).

    It structurally records that a grant derives from another authority (by
    ``authority_id``, optionally pinned to an ``authority_version``). It is
    **linkage data only**: this module evaluates no delegation chain, checks no
    attenuation, and enforces no depth. Chain evaluation is a later sprint.
    """

    authority_id: str
    authority_version: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "authority_id",
            _require_non_empty_str(self.authority_id, "authority_id"),
        )
        if self.authority_version is not None:
            object.__setattr__(
                self,
                "authority_version",
                _require_non_empty_str(self.authority_version, "authority_version"),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "authority_id": self.authority_id,
            "authority_version": self.authority_version,
        }


@dataclass(frozen=True, slots=True)
class AuthorityRecord:
    """An immutable authority grant (RFC-0007 §9-§22), as data only.

    A record expresses one conferral of authority: *issuer confers ``scopes`` /
    ``purposes`` upon subject, within ``boundaries`` / ``jurisdiction`` /
    window.* It is typed and structurally validated; it resolves nothing,
    evaluates no chain, checks no revocation, applies no trust, and makes no
    decision.

    Fields:

    * ``authority_id`` — stable identifier naming the grant.
    * ``authority_version`` — version string; a new version with the same
      ``authority_id`` supersedes prior ones (supersession semantics are for a
      later resolution layer, not applied here).
    * ``issuer_reference`` / ``subject_reference`` — the conferring and receiving
      principals (references, not identities-with-secrets).
    * ``status`` — a caller-supplied :class:`AuthorityStatus`. **Represented, not
      computed**: never derived from time, revocation, chains, or external data.
    * ``scopes`` — a non-empty tuple of :class:`AuthorityScope` (what is covered).
    * ``purposes`` — a non-empty tuple of opaque purpose identifiers (why it may
      be exercised); ``"*"`` means *any purpose*.
    * ``boundaries`` — optional additional conditions (:class:`AuthorityBoundary`).
    * ``jurisdiction`` — optional opaque jurisdiction token (RFC-0007 §15).
    * ``valid_from`` / ``valid_until`` — optional timezone-aware window bounds.
      Validated only for structural consistency (``valid_until`` not before
      ``valid_from``); no expiry is inferred from them.
    * ``delegation_references`` — optional links to delegating/parent authorities.
    * ``evidence_references`` — optional opaque references to supporting artifacts.
    * ``metadata`` — optional descriptive string-to-string metadata.

    Note (object-model scope): this sprint models the record itself. A record's
    ``canonicalization`` policy id and its delegation *parameters*
    (``delegable`` / ``max_depth``) belong to the later serialization/manifest
    and delegation-chain layers respectively, and are intentionally not embedded
    here.
    """

    authority_id: str
    authority_version: str
    issuer_reference: AuthorityPrincipalReference
    subject_reference: AuthorityPrincipalReference
    status: AuthorityStatus
    scopes: Sequence[AuthorityScope]
    purposes: Sequence[str]
    boundaries: Sequence[AuthorityBoundary] = ()
    jurisdiction: str | None = None
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    delegation_references: Sequence[AuthorityDelegationReference] = ()
    evidence_references: Sequence[AuthorityEvidenceReference] = ()
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "authority_id",
            _require_non_empty_str(self.authority_id, "authority_id"),
        )
        object.__setattr__(
            self,
            "authority_version",
            _require_non_empty_str(self.authority_version, "authority_version"),
        )
        if not isinstance(self.issuer_reference, AuthorityPrincipalReference):
            raise TypeError(
                "issuer_reference must be an AuthorityPrincipalReference, "
                f"got {type(self.issuer_reference).__name__}"
            )
        if not isinstance(self.subject_reference, AuthorityPrincipalReference):
            raise TypeError(
                "subject_reference must be an AuthorityPrincipalReference, "
                f"got {type(self.subject_reference).__name__}"
            )
        if not isinstance(self.status, AuthorityStatus):
            raise TypeError(
                f"status must be an AuthorityStatus, got {type(self.status).__name__}"
            )
        scopes = _freeze_object_tuple(self.scopes, AuthorityScope, "scopes")
        if not scopes:
            raise ValueError("scopes must be a non-empty sequence of AuthorityScope")
        object.__setattr__(self, "scopes", scopes)
        purposes = _freeze_str_tuple(self.purposes, "purposes")
        if not purposes:
            raise ValueError(
                "purposes must be a non-empty sequence of purpose identifiers"
            )
        object.__setattr__(self, "purposes", purposes)
        object.__setattr__(
            self,
            "boundaries",
            _freeze_object_tuple(self.boundaries, AuthorityBoundary, "boundaries"),
        )
        if self.jurisdiction is not None:
            object.__setattr__(
                self,
                "jurisdiction",
                _require_non_empty_str(self.jurisdiction, "jurisdiction"),
            )
        if self.valid_from is not None:
            _require_aware_datetime(self.valid_from, "valid_from")
        if self.valid_until is not None:
            _require_aware_datetime(self.valid_until, "valid_until")
        if (
            self.valid_from is not None
            and self.valid_until is not None
            and self.valid_until < self.valid_from
        ):
            raise ValueError("valid_until must not be before valid_from")
        object.__setattr__(
            self,
            "delegation_references",
            _freeze_object_tuple(
                self.delegation_references,
                AuthorityDelegationReference,
                "delegation_references",
            ),
        )
        object.__setattr__(
            self,
            "evidence_references",
            _freeze_object_tuple(
                self.evidence_references,
                AuthorityEvidenceReference,
                "evidence_references",
            ),
        )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "authority_id": self.authority_id,
            "authority_version": self.authority_version,
            "issuer_reference": self.issuer_reference.to_dict(),
            "subject_reference": self.subject_reference.to_dict(),
            "status": self.status.value,
            "scopes": [scope.to_dict() for scope in self.scopes],
            "purposes": list(self.purposes),
            "boundaries": [boundary.to_dict() for boundary in self.boundaries],
            "jurisdiction": self.jurisdiction,
            "valid_from": (
                None if self.valid_from is None else self.valid_from.isoformat()
            ),
            "valid_until": (
                None if self.valid_until is None else self.valid_until.isoformat()
            ),
            "delegation_references": [
                reference.to_dict() for reference in self.delegation_references
            ],
            "evidence_references": [
                reference.to_dict() for reference in self.evidence_references
            ],
            "metadata": dict(self.metadata),
        }
