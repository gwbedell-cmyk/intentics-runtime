"""Private definition of the authority record query mechanism.

This module provides **deterministic candidate selection** over RFC-0007 authority
records: a typed :class:`AuthorityRecordQuery` (the explicit filter criteria) and a
:class:`AuthorityRecordQueryEngine` that returns the records matching a query, in
source order. It filters :class:`AuthorityRecord` objects (Sprint 25) held in an
:class:`AuthorityRecordRegistry` (Sprint 26) or any iterable of records.

**Querying candidates is not resolving authority.** The query filters *explicit
record fields* by literal equality/membership and nothing more. It does **not**
resolve authority, select an applicable grant, choose the latest/highest version,
collapse or supersede versions, evaluate delegation chains, check revocation,
compute ``active``/``expired`` from dates, apply the RFC-0007 §20.3 status
precedence (status filtering is *exact-value* only), apply trust policy, validate
attestations, evaluate packages, or make any decision. It infers nothing: a
missing filter is simply not applied, and a missing record field never matches a
present filter.

In particular the purpose/scope/jurisdiction filters are **literal**: a ``purpose``
filter tests membership in the record's ``purposes`` tuple exactly (a record whose
``purposes`` is ``["*"]`` does **not** match a concrete purpose — that would be
RFC-0007 §13 coverage matching, which is resolution, not querying), a ``scope``
filter tests membership of an exact :class:`AuthorityScope` value (no §12 wildcard/
containment), and a ``jurisdiction`` filter tests exact equality (no §15
``jur:global`` expansion). Candidate selection first; resolution later.

A returned ``active`` record is neither *trusted* (a trust-policy concern, RFC-0007
§25 / RFC-0010) nor *authorized* (a decisioning concern, §26). The query returns
records; it makes no judgment about them.

This is a private module. Consumers must import the query mechanism through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from intentics.runtime._internal.authority import (
    AuthorityRecord,
    AuthorityScope,
    AuthorityStatus,
)
from intentics.runtime._internal.validation import _require_non_empty_str

_STR_FILTER_FIELDS = (
    "authority_id",
    "authority_version",
    "issuer_principal_id",
    "subject_principal_id",
    "purpose",
    "jurisdiction",
)


@dataclass(frozen=True, slots=True)
class AuthorityRecordQuery:
    """Typed, immutable filter criteria over explicit authority record fields.

    Every field is optional; a field left as ``None`` is **not** applied. All
    provided filters are combined with **AND** semantics (a record matches only
    if it satisfies every provided filter). A query with no fields set is the
    *empty query* and matches every record.

    Fields:

    * ``authority_id`` / ``authority_version`` — exact-string match on the
      record's identity fields.
    * ``issuer_principal_id`` / ``subject_principal_id`` — exact match on the
      referenced principal's ``principal_id`` (its RFC-0007 §9 identity). Role
      (``principal_kind``) and ``key_reference`` are not identity and are not
      matched.
    * ``status`` — exact :class:`AuthorityStatus` match (no precedence applied).
    * ``purpose`` — literal membership in the record's ``purposes`` (no wildcard
      expansion).
    * ``scope`` — literal membership of an exact :class:`AuthorityScope` value in
      the record's ``scopes`` (no coverage matching).
    * ``jurisdiction`` — exact-string match on the record's ``jurisdiction`` (no
      ``jur:global`` expansion); a record without a jurisdiction never matches a
      jurisdiction filter.

    Filter *values* are validated structurally (malformed values fail clearly);
    an unsupported field is a constructor ``TypeError`` (unexpected keyword).
    """

    authority_id: str | None = None
    authority_version: str | None = None
    issuer_principal_id: str | None = None
    subject_principal_id: str | None = None
    status: AuthorityStatus | None = None
    purpose: str | None = None
    scope: AuthorityScope | None = None
    jurisdiction: str | None = None

    def __post_init__(self) -> None:
        for name in _STR_FILTER_FIELDS:
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _require_non_empty_str(value, name))
        if self.status is not None and not isinstance(self.status, AuthorityStatus):
            raise TypeError(
                f"status must be an AuthorityStatus, got {type(self.status).__name__}"
            )
        if self.scope is not None and not isinstance(self.scope, AuthorityScope):
            raise TypeError(
                f"scope must be an AuthorityScope, got {type(self.scope).__name__}"
            )

    def is_empty(self) -> bool:
        """Return whether no filter is set (the query matches every record)."""
        return all(getattr(self, name) is None for name in self.__slots__)

    def to_dict(self) -> dict[str, Any]:
        return {
            "authority_id": self.authority_id,
            "authority_version": self.authority_version,
            "issuer_principal_id": self.issuer_principal_id,
            "subject_principal_id": self.subject_principal_id,
            "status": None if self.status is None else self.status.value,
            "purpose": self.purpose,
            "scope": None if self.scope is None else self.scope.to_dict(),
            "jurisdiction": self.jurisdiction,
        }


def _record_matches(query: AuthorityRecordQuery, record: AuthorityRecord) -> bool:
    """Return whether ``record`` satisfies every set filter in ``query`` (AND).

    Each clause is "filter not set, or the explicit field matches literally" — so
    an unset filter is skipped and every set filter must hold (AND semantics).
    """
    return (
        (query.authority_id is None or record.authority_id == query.authority_id)
        and (
            query.authority_version is None
            or record.authority_version == query.authority_version
        )
        and (
            query.issuer_principal_id is None
            or record.issuer_reference.principal_id == query.issuer_principal_id
        )
        and (
            query.subject_principal_id is None
            or record.subject_reference.principal_id == query.subject_principal_id
        )
        and (query.status is None or record.status is query.status)
        and (query.purpose is None or query.purpose in record.purposes)
        and (query.scope is None or query.scope in record.scopes)
        and (query.jurisdiction is None or record.jurisdiction == query.jurisdiction)
    )


class AuthorityRecordQueryEngine:
    """Runs :class:`AuthorityRecordQuery` filters over a fixed set of records.

    The engine takes a **snapshot** of its source at construction — an
    :class:`AuthorityRecordRegistry` (which iterates in insertion order) or any
    iterable of :class:`AuthorityRecord` — preserving source order. ``run``
    returns, in that order, the records matching a query. It is pure: it mutates
    nothing, reads no clock, and performs no resolution.

    Ordering: results preserve the source's iteration order (registry/list
    insertion order). No-match returns an empty tuple (not an error). An empty
    query returns every snapshotted record.
    """

    def __init__(self, records: Iterable[AuthorityRecord] = ()) -> None:
        self._records: tuple[AuthorityRecord, ...] = self._snapshot(records)

    def run(self, query: AuthorityRecordQuery) -> tuple[AuthorityRecord, ...]:
        """Return the snapshotted records matching ``query``, in source order.

        Raises:
            TypeError: if ``query`` is not an AuthorityRecordQuery.
        """
        if not isinstance(query, AuthorityRecordQuery):
            raise TypeError(
                f"query must be an AuthorityRecordQuery, got {type(query).__name__}"
            )
        return tuple(
            record for record in self._records if _record_matches(query, record)
        )

    def records(self) -> tuple[AuthorityRecord, ...]:
        """Return the snapshotted records, in source order."""
        return self._records

    @staticmethod
    def _snapshot(records: Iterable[AuthorityRecord]) -> tuple[AuthorityRecord, ...]:
        if isinstance(records, str) or not isinstance(records, Iterable):
            raise TypeError(
                "records must be an iterable of AuthorityRecord, "
                f"got {type(records).__name__}"
            )
        snapshot: list[AuthorityRecord] = []
        for index, record in enumerate(records):
            if not isinstance(record, AuthorityRecord):
                raise TypeError(
                    f"records[{index}] must be an AuthorityRecord, "
                    f"got {type(record).__name__}"
                )
            snapshot.append(record)
        return tuple(snapshot)

    def __len__(self) -> int:
        return len(self._records)
