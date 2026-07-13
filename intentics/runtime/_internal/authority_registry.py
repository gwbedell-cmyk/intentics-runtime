"""Private definition of the authority record registry.

This module provides **infrastructural storage only** for RFC-0007 authority
records. An :class:`AuthorityRecordRegistry` holds :class:`AuthorityRecord`
objects (Sprint 25) and lets callers add, retrieve, list, and test for the
existence of them by **authority identity**. It is the authority-layer analogue
of the constitutional constraint registry (Sprint 5) and the CRL rule set
(Sprint 11).

The registry NEVER resolves authority, evaluates delegation chains, checks
revocation or suspension, selects a superseding version, applies trust policy,
validates attestations, evaluates constitution packages, verifies signatures,
scores, escalates, enforces, allows, denies, authorizes, or decides anything. It
does not understand what an authority record *means* — only that it is a named,
immutable object to be held and looked up. **Storing authority is not resolving
authority.** In particular, holding an ``active`` record does not make it
*trusted* (a trust-policy concern, RFC-0007 §25, RFC-0010) and does not make it
*authorized* (a decisioning concern, RFC-0007 §26); a record's ``status`` is
whatever Sprint 25 stored, never recomputed here.

Authority identity (policy)
---------------------------
Identity is the **pair** ``(authority_id, authority_version)`` (RFC-0007 §22).
``authority_id`` names a grant; ``authority_version`` distinguishes its
revisions, and RFC-0007 defines a newer version as *superseding* an older one —
which means versions are meant to **coexist and be distinguishable**, with
version *selection* left to a later resolution layer. Keying the registry by
``authority_id`` alone would force a supersession/eviction decision (only one
version could be held), which is authority *resolution* — out of scope this
sprint. Keying by the ``(authority_id, authority_version)`` pair is therefore
both the **smallest-assumption** policy and the one consistent with RFC-0007 and
the Sprint 25 model: the registry stores exactly the revisions it is given,
rejects only true identity duplicates, and resolves/selects nothing. Adding a
second record with an already-present ``(authority_id, authority_version)`` — is
a duplicate; adding a *different* version of the same ``authority_id`` is not.

This is a private module. Consumers must import the registry through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from intentics.runtime._internal.authority import AuthorityRecord

_AuthorityIdentity = tuple[str, str]


class AuthorityRecordRegistryError(Exception):
    """Base class for all authority-record-registry errors.

    Consumers may catch this to handle any registry failure, or catch the more
    specific subclasses below.
    """


class DuplicateAuthorityRecordError(AuthorityRecordRegistryError):
    """Raised when adding a record whose identity is already present.

    The offending identity is available as :attr:`authority_id` and
    :attr:`authority_version`.
    """

    def __init__(self, authority_id: str, authority_version: str) -> None:
        self.authority_id = authority_id
        self.authority_version = authority_version
        super().__init__(
            f"an authority record with identity "
            f"(authority_id={authority_id!r}, authority_version="
            f"{authority_version!r}) is already present"
        )


class AuthorityRecordNotFoundError(AuthorityRecordRegistryError):
    """Raised when looking up an identity that is not present.

    The requested identity is available as :attr:`authority_id` and
    :attr:`authority_version`.
    """

    def __init__(self, authority_id: str, authority_version: str) -> None:
        self.authority_id = authority_id
        self.authority_version = authority_version
        super().__init__(
            f"no authority record is present with identity "
            f"(authority_id={authority_id!r}, authority_version="
            f"{authority_version!r})"
        )


class AuthorityRecordRegistry:
    """A typed, in-memory collection of :class:`AuthorityRecord` objects.

    Infrastructural storage only — see the module docstring. The registry
    preserves insertion order, is keyed by the ``(authority_id,
    authority_version)`` identity pair, rejects duplicate identities, and is
    append-only (there is intentionally no removal). It performs no resolution,
    chain evaluation, revocation checking, trust evaluation, or decisioning over
    the records it holds.
    """

    def __init__(self, records: Iterable[AuthorityRecord] = ()) -> None:
        self._records: dict[_AuthorityIdentity, AuthorityRecord] = {}
        self.add_all(records)

    def add(self, record: AuthorityRecord) -> None:
        """Add ``record`` under its own ``(authority_id, authority_version)``.

        Raises:
            TypeError: if ``record`` is not an AuthorityRecord.
            DuplicateAuthorityRecordError: if its identity is already present.
        """
        if not isinstance(record, AuthorityRecord):
            raise TypeError(
                f"record must be an AuthorityRecord, got {type(record).__name__}"
            )
        identity = (record.authority_id, record.authority_version)
        if identity in self._records:
            raise DuplicateAuthorityRecordError(
                record.authority_id, record.authority_version
            )
        self._records[identity] = record

    def add_all(self, records: Iterable[AuthorityRecord]) -> None:
        """Add multiple records, in iteration order.

        This is sequential, not transactional: records preceding an invalid or
        duplicate one have already been added when the error is raised.

        Raises:
            TypeError: if ``records`` is not iterable, or any item is not an
                AuthorityRecord.
            DuplicateAuthorityRecordError: if any item's identity is already
                present.
        """
        for record in records:
            self.add(record)

    def get(self, authority_id: str, authority_version: str) -> AuthorityRecord:
        """Return the record stored under ``(authority_id, authority_version)``.

        Raises:
            TypeError: if ``authority_id`` or ``authority_version`` is not a str.
            AuthorityRecordNotFoundError: if no such record is present.
        """
        self._require_str_identity(authority_id, authority_version)
        try:
            return self._records[(authority_id, authority_version)]
        except KeyError:
            raise AuthorityRecordNotFoundError(
                authority_id, authority_version
            ) from None

    def contains(self, authority_id: str, authority_version: str) -> bool:
        """Return whether a record is present under the given identity.

        Raises:
            TypeError: if ``authority_id`` or ``authority_version`` is not a str.
        """
        self._require_str_identity(authority_id, authority_version)
        return (authority_id, authority_version) in self._records

    def identities(self) -> tuple[_AuthorityIdentity, ...]:
        """Return the present ``(authority_id, authority_version)`` identities.

        In insertion order. A future resolution layer can enumerate versions of
        an ``authority_id`` from these pairs; the registry itself selects none.
        """
        return tuple(self._records)

    def records(self) -> tuple[AuthorityRecord, ...]:
        """Return the present authority records, in insertion order."""
        return tuple(self._records.values())

    @staticmethod
    def _require_str_identity(authority_id: object, authority_version: object) -> None:
        if not isinstance(authority_id, str):
            raise TypeError(
                f"authority_id must be a str, got {type(authority_id).__name__}"
            )
        if not isinstance(authority_version, str):
            raise TypeError(
                "authority_version must be a str, got "
                f"{type(authority_version).__name__}"
            )

    def __contains__(self, identity: object) -> bool:
        return (
            isinstance(identity, tuple)
            and len(identity) == 2
            and all(isinstance(part, str) for part in identity)
            and identity in self._records
        )

    def __iter__(self) -> Iterator[AuthorityRecord]:
        return iter(self._records.values())

    def __len__(self) -> int:
        return len(self._records)
