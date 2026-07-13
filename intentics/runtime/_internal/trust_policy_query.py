"""Private definition of the trust policy query mechanism.

This module provides **deterministic candidate selection** over RFC-0010 trust
policies: a typed :class:`TrustPolicyQuery` (the explicit filter criteria) and a
:class:`TrustPolicyQueryEngine` that returns the policies matching a query, in source
order. It filters :class:`TrustPolicy` objects (Sprint 41) held in a
:class:`TrustPolicyRegistry` (Sprint 42) or any iterable of policies.

**Querying candidates is not evaluating trust.** The query filters *explicit policy
fields* by literal equality / literal membership and nothing more. It does **not**
evaluate a trust policy, apply RFC-0010 trust precedence, resolve a trust anchor,
resolve ``trusted_issuers`` / ``trusted_attestors`` / ``trusted_authority_references``
(opaque strings, v1) or any reference, infer policy *applicability*, apply accepted
filters as trust gates, apply required-material rules, compose multiple policies,
evaluate attestations, or make any decision. It infers nothing: a missing filter is
simply not applied, and a missing (``None``) policy collection never matches a present
membership filter (empty-vs-missing is preserved - neither ``None`` nor ``()``
contains a value). It does not unify ``TrustResultStatus`` with the Sprint 39
``AttestationTrustStatus`` placeholder, and it does not touch
``DirectAttestationValidator``.

Field-matching model:

* **Scalar fields** (``policy_id``, ``policy_version``, ``declared_purpose``,
  ``declared_jurisdiction``) match by exact-string equality on the policy's own field.
* **Collection membership** - a *singular* filter matches if the policy's
  corresponding *plural* collection contains that exact value: ``accepted_purpose`` in
  ``accepted_purposes``, ``accepted_jurisdiction`` in ``accepted_jurisdictions``,
  ``accepted_subject_type`` in ``accepted_subject_types``, ``accepted_claim_type`` in
  ``accepted_claim_types``, ``accepted_scope`` in ``accepted_scopes``,
  ``trusted_issuer`` in ``trusted_issuers``, ``trusted_attestor`` in
  ``trusted_attestors``, ``trusted_authority_reference`` in
  ``trusted_authority_references``, and ``trust_anchor`` in ``trust_anchors`` (by the
  Sprint 41 :class:`TrustAnchorReference` structural equality - matching an opaque
  locator is not resolving an anchor).
* **Requirement flags** - ``require_*`` match if the policy has a
  :class:`TrustPolicyRequirementSet` whose corresponding flag equals the queried
  bool. A policy with ``requirements=None`` never matches a present requirement
  filter.

A returned policy is not *trusted*: the query returns candidates; it makes no
judgment about them.

This is a private module. Consumers must import the query mechanism through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from intentics.runtime._internal.attestation import (
    AttestationClaimType,
    AttestationSubjectType,
)
from intentics.runtime._internal.trust_policy import TrustAnchorReference, TrustPolicy
from intentics.runtime._internal.validation import _require_non_empty_str

# Exact-string scalar filters (matched against the policy's own scalar field).
_SCALAR_STR_FIELDS = (
    "policy_id",
    "policy_version",
    "declared_purpose",
    "declared_jurisdiction",
)

# Singular string filters, each matched by membership in the named plural collection.
_MEMBERSHIP_STR_FIELDS = {
    "accepted_purpose": "accepted_purposes",
    "accepted_jurisdiction": "accepted_jurisdictions",
    "accepted_scope": "accepted_scopes",
    "trusted_issuer": "trusted_issuers",
    "trusted_attestor": "trusted_attestors",
    "trusted_authority_reference": "trusted_authority_references",
}

# Requirement flags, each matched against the same-named field of the policy's
# TrustPolicyRequirementSet (when present).
_REQUIREMENT_FLAG_FIELDS = (
    "require_signature_verification",
    "require_attestor_authority",
    "require_active_lifecycle",
    "require_structural_validity",
    "require_declared_purpose",
    "require_declared_jurisdiction",
)


@dataclass(frozen=True, slots=True)
class TrustPolicyQuery:
    """Typed, immutable filter criteria over explicit trust-policy fields.

    Every field is optional; a field left as ``None`` is **not** applied. All
    provided filters are combined with **AND** semantics (a policy matches only if it
    satisfies every provided filter). A query with no fields set is the *empty query*
    and matches every policy.

    Scalar string filters (exact match on the policy's own field): ``policy_id``,
    ``policy_version``, ``declared_purpose``, ``declared_jurisdiction``.

    Collection membership filters (the singular value must be contained in the
    policy's plural collection): ``accepted_purpose``, ``accepted_jurisdiction``,
    ``accepted_subject_type``, ``accepted_claim_type``, ``accepted_scope``,
    ``trusted_issuer``, ``trusted_attestor``, ``trusted_authority_reference``,
    ``trust_anchor`` (a :class:`TrustAnchorReference`, matched by structural
    equality).

    Requirement-flag filters (bool): ``require_signature_verification``,
    ``require_attestor_authority``, ``require_active_lifecycle``,
    ``require_structural_validity``, ``require_declared_purpose``,
    ``require_declared_jurisdiction``.

    A policy whose corresponding collection is absent (``None``) or empty never
    matches a present membership filter; a policy with ``requirements=None`` never
    matches a present requirement filter. Filter *values* are validated structurally
    (malformed values fail clearly); an unsupported field is a constructor
    ``TypeError`` (unexpected keyword).
    """

    policy_id: str | None = None
    policy_version: str | None = None
    declared_purpose: str | None = None
    declared_jurisdiction: str | None = None
    accepted_purpose: str | None = None
    accepted_jurisdiction: str | None = None
    accepted_subject_type: AttestationSubjectType | None = None
    accepted_claim_type: AttestationClaimType | None = None
    accepted_scope: str | None = None
    trusted_issuer: str | None = None
    trusted_attestor: str | None = None
    trusted_authority_reference: str | None = None
    trust_anchor: TrustAnchorReference | None = None
    require_signature_verification: bool | None = None
    require_attestor_authority: bool | None = None
    require_active_lifecycle: bool | None = None
    require_structural_validity: bool | None = None
    require_declared_purpose: bool | None = None
    require_declared_jurisdiction: bool | None = None

    def __post_init__(self) -> None:
        for name in (*_SCALAR_STR_FIELDS, *_MEMBERSHIP_STR_FIELDS):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _require_non_empty_str(value, name))

        if self.accepted_subject_type is not None and not isinstance(
            self.accepted_subject_type, AttestationSubjectType
        ):
            raise TypeError(
                "accepted_subject_type must be an AttestationSubjectType, "
                f"got {type(self.accepted_subject_type).__name__}"
            )
        if self.accepted_claim_type is not None and not isinstance(
            self.accepted_claim_type, AttestationClaimType
        ):
            raise TypeError(
                "accepted_claim_type must be an AttestationClaimType, "
                f"got {type(self.accepted_claim_type).__name__}"
            )
        if self.trust_anchor is not None and not isinstance(
            self.trust_anchor, TrustAnchorReference
        ):
            raise TypeError(
                "trust_anchor must be a TrustAnchorReference, "
                f"got {type(self.trust_anchor).__name__}"
            )
        for name in _REQUIREMENT_FLAG_FIELDS:
            value = getattr(self, name)
            if value is not None and not isinstance(value, bool):
                raise TypeError(f"{name} must be a bool, got {type(value).__name__}")

    def is_empty(self) -> bool:
        """Return whether no filter is set (the query matches every policy)."""
        return all(getattr(self, name) is None for name in self.__slots__)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {name: getattr(self, name) for name in self.__slots__}
        data["accepted_subject_type"] = (
            None
            if self.accepted_subject_type is None
            else self.accepted_subject_type.value
        )
        data["accepted_claim_type"] = (
            None if self.accepted_claim_type is None else self.accepted_claim_type.value
        )
        data["trust_anchor"] = (
            None if self.trust_anchor is None else self.trust_anchor.to_dict()
        )
        return data


def _contains(collection: Sequence[Any] | None, value: object) -> bool:
    """Literal membership: a missing (None) or empty collection contains nothing."""
    return collection is not None and value in collection


def _policy_matches(query: TrustPolicyQuery, policy: TrustPolicy) -> bool:
    """Return whether ``policy`` satisfies every set filter (AND).

    Each clause is "filter not set, or the explicit field matches" - so an unset
    filter is skipped and every set filter must hold. Scalar filters match by exact
    equality; collection filters by literal membership; requirement filters against
    the policy's requirement set (absent requirements never match a set flag).
    """
    if not (
        (query.policy_id is None or policy.policy_id == query.policy_id)
        and (
            query.policy_version is None
            or policy.policy_version == query.policy_version
        )
        and (
            query.declared_purpose is None
            or policy.declared_purpose == query.declared_purpose
        )
        and (
            query.declared_jurisdiction is None
            or policy.declared_jurisdiction == query.declared_jurisdiction
        )
    ):
        return False

    for filter_name, collection_name in _MEMBERSHIP_STR_FIELDS.items():
        filter_value = getattr(query, filter_name)
        if filter_value is not None and not _contains(
            getattr(policy, collection_name), filter_value
        ):
            return False

    if query.accepted_subject_type is not None and not _contains(
        policy.accepted_subject_types, query.accepted_subject_type
    ):
        return False
    if query.accepted_claim_type is not None and not _contains(
        policy.accepted_claim_types, query.accepted_claim_type
    ):
        return False
    if query.trust_anchor is not None and not _contains(
        policy.trust_anchors, query.trust_anchor
    ):
        return False

    for flag_name in _REQUIREMENT_FLAG_FIELDS:
        filter_value = getattr(query, flag_name)
        if filter_value is not None and (
            policy.requirements is None
            or getattr(policy.requirements, flag_name) != filter_value
        ):
            return False

    return True


class TrustPolicyQueryEngine:
    """Runs :class:`TrustPolicyQuery` filters over a fixed set of policies.

    The engine takes a **snapshot** of its source at construction - a
    :class:`TrustPolicyRegistry` (which iterates in insertion order) or any iterable
    of :class:`TrustPolicy` - preserving source order. ``run`` returns, in that order,
    the policies matching a query. It is pure: it mutates nothing, reads no clock, and
    performs no evaluation, resolution, or composition.

    Ordering: results preserve the source's iteration order (registry/list insertion
    order). No-match returns an empty tuple (not an error). An empty query returns
    every snapshotted policy.
    """

    def __init__(self, policies: Iterable[TrustPolicy] = ()) -> None:
        self._policies: tuple[TrustPolicy, ...] = self._snapshot(policies)

    def run(self, query: TrustPolicyQuery) -> tuple[TrustPolicy, ...]:
        """Return the snapshotted policies matching ``query``, in source order.

        Raises:
            TypeError: if ``query`` is not a TrustPolicyQuery.
        """
        if not isinstance(query, TrustPolicyQuery):
            raise TypeError(
                f"query must be a TrustPolicyQuery, got {type(query).__name__}"
            )
        return tuple(
            policy for policy in self._policies if _policy_matches(query, policy)
        )

    def policies(self) -> tuple[TrustPolicy, ...]:
        """Return the snapshotted policies, in source order."""
        return self._policies

    @staticmethod
    def _snapshot(policies: Iterable[TrustPolicy]) -> tuple[TrustPolicy, ...]:
        if isinstance(policies, str) or not isinstance(policies, Iterable):
            raise TypeError(
                "policies must be an iterable of TrustPolicy, "
                f"got {type(policies).__name__}"
            )
        snapshot: list[TrustPolicy] = []
        for index, policy in enumerate(policies):
            if not isinstance(policy, TrustPolicy):
                raise TypeError(
                    f"policies[{index}] must be a TrustPolicy, "
                    f"got {type(policy).__name__}"
                )
            snapshot.append(policy)
        return tuple(snapshot)

    def __len__(self) -> int:
        return len(self._policies)
