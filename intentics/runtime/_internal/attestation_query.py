"""Private definition of the attestation query mechanism.

This module provides **deterministic candidate selection** over RFC-0009
attestations: a typed :class:`AttestationQuery` (the explicit filter criteria) and
an :class:`AttestationQueryEngine` that returns the attestations matching a query,
in source order. It filters :class:`Attestation` objects (Sprint 34) held in an
:class:`AttestationRegistry` (Sprint 35) or any iterable of attestations.

**Querying candidates is not validating attestations.** The query filters *explicit
attestation fields* by literal equality and nothing more. It does **not** validate
an attestation, verify a signature, resolve ``attestor_authority_reference`` or any
reference, resolve attestor authority, infer what a claim *means* or whether it is
true, process an ``authority_revoked`` claim as an actual revocation, compute
``active``/``expired``/``withdrawn``/``superseded`` from dates or external records
(lifecycle filtering is *exact-value* only, no precedence), apply trust policy,
evaluate packages, or make any decision. It infers nothing: a missing filter is
simply not applied, and a missing (``None``) attestation field never matches a
present filter.

Object-typed fields are filtered by their **identity sub-field**, mirroring the
Sprint 28 authority query (which matches principal references by ``principal_id``):
``attestor_principal_id`` matches ``attestor_reference.principal_id``,
``subject_reference_id`` matches ``subject_reference.reference_id``, and
``signature_reference`` matches the opaque ``signature_reference.reference`` locator.
Matching a signature locator string is **not** checking or verifying a signature.

A returned attestation is neither *trusted* (a trust-policy concern) nor
*authoritative* (an attestor-authority concern). The query returns candidates; it
makes no judgment about them.

This is a private module. Consumers must import the query mechanism through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from intentics.runtime._internal.attestation import (
    Attestation,
    AttestationClaimType,
    AttestationLifecycleStatus,
    AttestationSubjectType,
)
from intentics.runtime._internal.validation import _require_non_empty_str

_STR_FILTER_FIELDS = (
    "attestation_id",
    "attestation_version",
    "attestor_principal_id",
    "attestor_authority_reference",
    "subject_reference_id",
    "claim_value",
    "claim_scope",
    "declared_purpose",
    "declared_jurisdiction",
    "package_reference",
    "evaluation_record_reference",
    "manifest_reference",
    "signature_reference",
)


@dataclass(frozen=True, slots=True)
class AttestationQuery:
    """Typed, immutable filter criteria over explicit attestation fields.

    Every field is optional; a field left as ``None`` is **not** applied. All
    provided filters are combined with **AND** semantics (an attestation matches
    only if it satisfies every provided filter). A query with no fields set is the
    *empty query* and matches every attestation.

    String filters (exact-string match on the named field):
    ``attestation_id``, ``attestation_version``, ``attestor_authority_reference``,
    ``claim_value``, ``claim_scope``, ``declared_purpose``,
    ``declared_jurisdiction``, ``package_reference``,
    ``evaluation_record_reference``, ``manifest_reference``.

    Identity filters (exact-string match on an object field's identity sub-field):

    * ``attestor_principal_id`` — the ``attestor_reference.principal_id``.
    * ``subject_reference_id`` — the ``subject_reference.reference_id``.
    * ``signature_reference`` — the opaque ``signature_reference.reference`` locator
      (matching a locator is not verifying a signature).

    Enum filters (exact value, no precedence): ``subject_type``, ``claim_type``,
    ``lifecycle_status``.

    An attestation whose optional field is absent (``None``) never matches a present
    filter for that field. Filter *values* are validated structurally (malformed
    values fail clearly); an unsupported field is a constructor ``TypeError``
    (unexpected keyword).
    """

    attestation_id: str | None = None
    attestation_version: str | None = None
    attestor_principal_id: str | None = None
    attestor_authority_reference: str | None = None
    subject_type: AttestationSubjectType | None = None
    subject_reference_id: str | None = None
    claim_type: AttestationClaimType | None = None
    claim_value: str | None = None
    claim_scope: str | None = None
    declared_purpose: str | None = None
    declared_jurisdiction: str | None = None
    lifecycle_status: AttestationLifecycleStatus | None = None
    package_reference: str | None = None
    evaluation_record_reference: str | None = None
    manifest_reference: str | None = None
    signature_reference: str | None = None

    def __post_init__(self) -> None:
        for name in _STR_FILTER_FIELDS:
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
        if self.lifecycle_status is not None and not isinstance(
            self.lifecycle_status, AttestationLifecycleStatus
        ):
            raise TypeError(
                "lifecycle_status must be an AttestationLifecycleStatus, "
                f"got {type(self.lifecycle_status).__name__}"
            )

    def is_empty(self) -> bool:
        """Return whether no filter is set (the query matches every attestation)."""
        return all(getattr(self, name) is None for name in self.__slots__)

    def to_dict(self) -> dict[str, Any]:
        return {
            "attestation_id": self.attestation_id,
            "attestation_version": self.attestation_version,
            "attestor_principal_id": self.attestor_principal_id,
            "attestor_authority_reference": self.attestor_authority_reference,
            "subject_type": (
                None if self.subject_type is None else self.subject_type.value
            ),
            "subject_reference_id": self.subject_reference_id,
            "claim_type": None if self.claim_type is None else self.claim_type.value,
            "claim_value": self.claim_value,
            "claim_scope": self.claim_scope,
            "declared_purpose": self.declared_purpose,
            "declared_jurisdiction": self.declared_jurisdiction,
            "lifecycle_status": (
                None if self.lifecycle_status is None else self.lifecycle_status.value
            ),
            "package_reference": self.package_reference,
            "evaluation_record_reference": self.evaluation_record_reference,
            "manifest_reference": self.manifest_reference,
            "signature_reference": self.signature_reference,
        }


def _attestation_matches(query: AttestationQuery, attestation: Attestation) -> bool:
    """Return whether ``attestation`` satisfies every set filter (AND).

    Each clause is "filter not set, or the explicit field matches literally" - so an
    unset filter is skipped and every set filter must hold (AND semantics). A
    ``None`` attestation field never matches a present filter.
    """
    return (
        (
            query.attestation_id is None
            or attestation.attestation_id == query.attestation_id
        )
        and (
            query.attestation_version is None
            or attestation.attestation_version == query.attestation_version
        )
        and (
            query.attestor_principal_id is None
            or attestation.attestor_reference.principal_id
            == query.attestor_principal_id
        )
        and (
            query.attestor_authority_reference is None
            or attestation.attestor_authority_reference
            == query.attestor_authority_reference
        )
        and (
            query.subject_type is None or attestation.subject_type is query.subject_type
        )
        and (
            query.subject_reference_id is None
            or attestation.subject_reference.reference_id == query.subject_reference_id
        )
        and (query.claim_type is None or attestation.claim_type is query.claim_type)
        and (query.claim_value is None or attestation.claim_value == query.claim_value)
        and (query.claim_scope is None or attestation.claim_scope == query.claim_scope)
        and (
            query.declared_purpose is None
            or attestation.declared_purpose == query.declared_purpose
        )
        and (
            query.declared_jurisdiction is None
            or attestation.declared_jurisdiction == query.declared_jurisdiction
        )
        and (
            query.lifecycle_status is None
            or attestation.lifecycle_status is query.lifecycle_status
        )
        and (
            query.package_reference is None
            or attestation.package_reference == query.package_reference
        )
        and (
            query.evaluation_record_reference is None
            or attestation.evaluation_record_reference
            == query.evaluation_record_reference
        )
        and (
            query.manifest_reference is None
            or attestation.manifest_reference == query.manifest_reference
        )
        and (
            query.signature_reference is None
            or (
                attestation.signature_reference is not None
                and attestation.signature_reference.reference
                == query.signature_reference
            )
        )
    )


class AttestationQueryEngine:
    """Runs :class:`AttestationQuery` filters over a fixed set of attestations.

    The engine takes a **snapshot** of its source at construction - an
    :class:`AttestationRegistry` (which iterates in insertion order) or any iterable
    of :class:`Attestation` - preserving source order. ``run`` returns, in that
    order, the attestations matching a query. It is pure: it mutates nothing, reads
    no clock, and performs no validation, resolution, or verification.

    Ordering: results preserve the source's iteration order (registry/list insertion
    order). No-match returns an empty tuple (not an error). An empty query returns
    every snapshotted attestation.
    """

    def __init__(self, attestations: Iterable[Attestation] = ()) -> None:
        self._attestations: tuple[Attestation, ...] = self._snapshot(attestations)

    def run(self, query: AttestationQuery) -> tuple[Attestation, ...]:
        """Return the snapshotted attestations matching ``query``, in source order.

        Raises:
            TypeError: if ``query`` is not an AttestationQuery.
        """
        if not isinstance(query, AttestationQuery):
            raise TypeError(
                f"query must be an AttestationQuery, got {type(query).__name__}"
            )
        return tuple(
            attestation
            for attestation in self._attestations
            if _attestation_matches(query, attestation)
        )

    def attestations(self) -> tuple[Attestation, ...]:
        """Return the snapshotted attestations, in source order."""
        return self._attestations

    @staticmethod
    def _snapshot(attestations: Iterable[Attestation]) -> tuple[Attestation, ...]:
        if isinstance(attestations, str) or not isinstance(attestations, Iterable):
            raise TypeError(
                "attestations must be an iterable of Attestation, "
                f"got {type(attestations).__name__}"
            )
        snapshot: list[Attestation] = []
        for index, attestation in enumerate(attestations):
            if not isinstance(attestation, Attestation):
                raise TypeError(
                    f"attestations[{index}] must be an Attestation, "
                    f"got {type(attestation).__name__}"
                )
            snapshot.append(attestation)
        return tuple(snapshot)

    def __len__(self) -> int:
        return len(self._attestations)
