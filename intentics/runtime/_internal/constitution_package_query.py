"""Private definition of the constitution package query mechanism.

This module provides **deterministic candidate selection** over RFC-0008 constitution
packages: a typed :class:`ConstitutionPackageQuery` (the explicit filter criteria) and a
:class:`ConstitutionPackageQueryEngine` that returns the packages matching a query, in
source order. It filters :class:`ConstitutionPackage` objects (Sprints 49/51) held in a
:class:`ConstitutionPackageRegistry` (Sprint 50) or any iterable of packages.

**Querying candidates is not validating packages.** The query filters *explicit package
fields* by literal equality / literal membership and nothing more. It does **not**
evaluate a package, validate package authority, resolve the ``issuer_reference`` or any
authority / attestation / trust-policy / signature reference, resolve the
``crl_rule_set_reference``, load or evaluate an embedded CRL rule set, canonicalize a
package, generate a digest/manifest/signature, apply trust policy, validate an
attestation, infer package *validity* / *applicability* / *trust* / *authority*, or make
any decision. It infers nothing: a missing filter is simply not applied. A returned
package is a **candidate only** - the query makes no judgment about it, so package
existence in a result is not validity, trust, authority, or authorization.

Field-matching model (all literal; references are matched by their **stable identifier /
locator sub-field**, never resolved and never by whole-object metadata):

* **Scalar fields** - ``package_id``, ``package_version``, ``declared_purpose``,
  ``declared_jurisdiction``, ``canonicalization`` match by exact-string equality on the
  package's own field. ``crl_rule_set_reference`` matches the package's own opaque
  reference string by exact equality (matching a locator is not resolving it).
* **Issuer identity** - ``issuer_reference`` matches the ``principal_id`` of the
  package's ``issuer_reference`` (the stable identifier, not the whole object).
* **Collection membership** - a *singular* filter matches if the package's corresponding
  collection contains a reference whose identity sub-field equals the value:
  ``authority_reference`` vs ``authority_references[].authority_id``,
  ``attestation_reference`` vs ``attestation_references[].attestation_id``,
  ``trust_policy_reference`` vs ``trust_policy_references[].policy_id``,
  ``signature_reference`` vs ``signature_references[].signature_id``, ``boundary`` vs
  ``boundaries[].identifier``, and ``constraint`` vs ``constraints[].identifier``.
* **CRL material presence** - ``has_embedded_crl_rule_set`` matches on whether an
  embedded ``crl_rule_set`` is present; ``has_crl_rule_set_reference`` on whether a
  ``crl_rule_set_reference`` is present. Neither loads nor evaluates CRL material.

This is a private module. Consumers must import the query mechanism through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from intentics.runtime._internal.constitution_package import ConstitutionPackage
from intentics.runtime._internal.validation import _require_non_empty_str

# Exact-string scalar filters (matched against the package's own scalar field).
_SCALAR_STR_FIELDS = (
    "package_id",
    "package_version",
    "declared_purpose",
    "declared_jurisdiction",
    "canonicalization",
    "crl_rule_set_reference",
)

# Singular string filters, each matched by membership in the named collection using the
# collection item's stable identity sub-field: filter -> (collection_attr, id_subfield).
_MEMBERSHIP_FIELDS = {
    "authority_reference": ("authority_references", "authority_id"),
    "attestation_reference": ("attestation_references", "attestation_id"),
    "trust_policy_reference": ("trust_policy_references", "policy_id"),
    "signature_reference": ("signature_references", "signature_id"),
    "boundary": ("boundaries", "identifier"),
    "constraint": ("constraints", "identifier"),
}

# Boolean CRL-material presence filters.
_PRESENCE_FLAG_FIELDS = (
    "has_embedded_crl_rule_set",
    "has_crl_rule_set_reference",
)


@dataclass(frozen=True, slots=True)
class ConstitutionPackageQuery:
    """Typed, immutable filter criteria over explicit constitution-package fields.

    Every field is optional; a field left as ``None`` is **not** applied. All provided
    filters are combined with **AND** semantics (a package matches only if it satisfies
    every provided filter). A query with no fields set is the *empty query* and matches
    every package.

    Scalar string filters (exact match on the package's own field): ``package_id``,
    ``package_version``, ``declared_purpose``, ``declared_jurisdiction``,
    ``canonicalization``, ``crl_rule_set_reference`` (the package's own opaque reference
    string).

    Reference-identity filter: ``issuer_reference`` matches the ``principal_id`` of the
    package's issuer reference (the stable identifier, never the whole object, never
    resolved).

    Collection membership filters (the singular value must equal the identity sub-field
    of some item in the package's collection): ``authority_reference`` (authority_id),
    ``attestation_reference`` (attestation_id), ``trust_policy_reference`` (policy_id),
    ``signature_reference`` (signature_id), ``boundary`` (identifier), ``constraint``
    (identifier).

    CRL-material presence filters (bool): ``has_embedded_crl_rule_set`` (whether an
    embedded ``crl_rule_set`` is present), ``has_crl_rule_set_reference`` (whether a
    ``crl_rule_set_reference`` is present). Neither loads nor evaluates CRL material.

    Filter *values* are validated structurally (malformed values fail clearly); an
    unsupported field is a constructor ``TypeError`` (unexpected keyword). Matching a
    reference is never resolving it, and a returned package is a candidate only - not
    validated, trusted, authoritative, or authorized.
    """

    package_id: str | None = None
    package_version: str | None = None
    declared_purpose: str | None = None
    declared_jurisdiction: str | None = None
    issuer_reference: str | None = None
    canonicalization: str | None = None
    crl_rule_set_reference: str | None = None
    authority_reference: str | None = None
    attestation_reference: str | None = None
    trust_policy_reference: str | None = None
    signature_reference: str | None = None
    boundary: str | None = None
    constraint: str | None = None
    has_embedded_crl_rule_set: bool | None = None
    has_crl_rule_set_reference: bool | None = None

    def __post_init__(self) -> None:
        for name in (
            *_SCALAR_STR_FIELDS,
            "issuer_reference",
            *_MEMBERSHIP_FIELDS,
        ):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _require_non_empty_str(value, name))
        for name in _PRESENCE_FLAG_FIELDS:
            value = getattr(self, name)
            if value is not None and not isinstance(value, bool):
                raise TypeError(f"{name} must be a bool, got {type(value).__name__}")

    def is_empty(self) -> bool:
        """Return whether no filter is set (the query matches every package)."""
        return all(getattr(self, name) is None for name in self.__slots__)

    def to_dict(self) -> dict[str, Any]:
        return {name: getattr(self, name) for name in self.__slots__}


def _collection_has_identity(
    collection: Sequence[Any], id_subfield: str, value: object
) -> bool:
    """Literal membership by identity sub-field over an (always-present) collection."""
    return any(getattr(item, id_subfield) == value for item in collection)


def _package_matches(
    query: ConstitutionPackageQuery, package: ConstitutionPackage
) -> bool:
    """Return whether ``package`` satisfies every set filter (AND).

    Each clause is "filter not set, or the explicit field matches" - so an unset filter
    is skipped and every set filter must hold. Scalar filters match by exact equality;
    the issuer filter by the issuer's stable ``principal_id``; collection filters by
    literal membership on an identity sub-field; presence filters by whether the CRL
    material source is present. Nothing is resolved, loaded, or evaluated.
    """
    for name in _SCALAR_STR_FIELDS:
        filter_value = getattr(query, name)
        if filter_value is not None and getattr(package, name) != filter_value:
            return False

    if (
        query.issuer_reference is not None
        and package.issuer_reference.principal_id != query.issuer_reference
    ):
        return False

    for filter_name, (collection_attr, id_subfield) in _MEMBERSHIP_FIELDS.items():
        filter_value = getattr(query, filter_name)
        if filter_value is not None and not _collection_has_identity(
            getattr(package, collection_attr), id_subfield, filter_value
        ):
            return False

    crl_presence = {
        "has_embedded_crl_rule_set": package.crl_rule_set is not None,
        "has_crl_rule_set_reference": package.crl_rule_set_reference is not None,
    }
    for flag_name, is_present in crl_presence.items():
        filter_value = getattr(query, flag_name)
        if filter_value is not None and filter_value != is_present:
            return False

    return True


class ConstitutionPackageQueryEngine:
    """Runs :class:`ConstitutionPackageQuery` filters over a fixed set of packages.

    The engine takes a **snapshot** of its source at construction - a
    :class:`ConstitutionPackageRegistry` (which iterates in insertion order) or any
    iterable of :class:`ConstitutionPackage` - preserving source order. ``run`` returns,
    in that order, the packages matching a query. It is pure: it mutates nothing, reads
    no clock, and performs no evaluation, resolution, canonicalization, or verification.

    Ordering: results preserve the source's iteration order (registry/list insertion
    order). No-match returns an empty tuple (not an error). An empty query returns every
    snapshotted package.
    """

    def __init__(self, packages: Iterable[ConstitutionPackage] = ()) -> None:
        self._packages: tuple[ConstitutionPackage, ...] = self._snapshot(packages)

    def run(self, query: ConstitutionPackageQuery) -> tuple[ConstitutionPackage, ...]:
        """Return the snapshotted packages matching ``query``, in source order.

        Raises:
            TypeError: if ``query`` is not a ConstitutionPackageQuery.
        """
        if not isinstance(query, ConstitutionPackageQuery):
            raise TypeError(
                f"query must be a ConstitutionPackageQuery, got {type(query).__name__}"
            )
        return tuple(
            package for package in self._packages if _package_matches(query, package)
        )

    def packages(self) -> tuple[ConstitutionPackage, ...]:
        """Return the snapshotted packages, in source order."""
        return self._packages

    @staticmethod
    def _snapshot(
        packages: Iterable[ConstitutionPackage],
    ) -> tuple[ConstitutionPackage, ...]:
        if isinstance(packages, str) or not isinstance(packages, Iterable):
            raise TypeError(
                "packages must be an iterable of ConstitutionPackage, "
                f"got {type(packages).__name__}"
            )
        snapshot: list[ConstitutionPackage] = []
        for index, package in enumerate(packages):
            if not isinstance(package, ConstitutionPackage):
                raise TypeError(
                    f"packages[{index}] must be a ConstitutionPackage, "
                    f"got {type(package).__name__}"
                )
            snapshot.append(package)
        return tuple(snapshot)

    def __len__(self) -> int:
        return len(self._packages)
