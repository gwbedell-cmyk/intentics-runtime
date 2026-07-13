"""Private definition of the attestation registry.

This module provides **infrastructural storage only** for RFC-0009 attestations.
An :class:`AttestationRegistry` holds :class:`Attestation` objects (Sprint 34) and
lets callers add, retrieve, list, and test for the existence of them by
**attestation identity**. It is the attestation-layer analogue of the authority
record registry (Sprint 26), the constitutional constraint registry (Sprint 5),
and the CRL rule set (Sprint 11).

The registry NEVER validates an attestation, canonicalizes or signs it, verifies a
signature, resolves ``attestor_authority_reference`` or any reference, resolves
attestor authority, applies trust policy, evaluates constitution packages, scores,
escalates, enforces, allows, denies, authorizes, or decides anything. It does not
understand what an attestation *means* - only that it is a named, immutable object
to be held and looked up. **Storing an attestation is not validating it.** In
particular: a structurally valid attestation is not thereby *trusted* (a
trust-policy concern, RFC-0009 / RFC-0010) and not *authoritative* (an
attestor-authority concern); a present ``signature_reference`` is not a verified -
or even checked - signature; and an ``authority_revoked`` (or granted/suspended)
claim is a *descriptive claim*, never an actual authority state change. An
attestation's ``lifecycle_status`` is whatever Sprint 34 stored, never recomputed
here.

Attestation identity (policy)
-----------------------------
Identity is the **pair** ``(attestation_id, attestation_version)``.
``attestation_id`` names an attestation; ``attestation_version`` distinguishes its
revisions, and Sprint 34 made ``attestation_version`` first-class (a required,
structurally-validated field) with a newer version *superseding* an older one -
which means versions are meant to **coexist and be distinguishable**, with version
*selection* left to a later layer. Keying by ``attestation_id`` alone would force a
supersession/eviction decision (only one version could be held), which is
interpretation - out of scope this sprint. Keying by the ``(attestation_id,
attestation_version)`` pair is therefore both the **smallest-assumption** policy
and the one consistent with the Sprint 34 model: the registry stores exactly the
revisions it is given, rejects only true identity duplicates, and selects nothing.
Adding a second attestation with an already-present ``(attestation_id,
attestation_version)`` is a duplicate; adding a *different* version of the same
``attestation_id`` is not.

This is a private module. Consumers must import the registry through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from intentics.runtime._internal.attestation import Attestation

_AttestationIdentity = tuple[str, str]


class AttestationRegistryError(Exception):
    """Base class for all attestation-registry errors.

    Consumers may catch this to handle any registry failure, or catch the more
    specific subclasses below.
    """


class DuplicateAttestationError(AttestationRegistryError):
    """Raised when adding an attestation whose identity is already present.

    The offending identity is available as :attr:`attestation_id` and
    :attr:`attestation_version`.
    """

    def __init__(self, attestation_id: str, attestation_version: str) -> None:
        self.attestation_id = attestation_id
        self.attestation_version = attestation_version
        super().__init__(
            f"an attestation with identity "
            f"(attestation_id={attestation_id!r}, attestation_version="
            f"{attestation_version!r}) is already present"
        )


class AttestationNotFoundError(AttestationRegistryError):
    """Raised when looking up an identity that is not present.

    The requested identity is available as :attr:`attestation_id` and
    :attr:`attestation_version`.
    """

    def __init__(self, attestation_id: str, attestation_version: str) -> None:
        self.attestation_id = attestation_id
        self.attestation_version = attestation_version
        super().__init__(
            f"no attestation is present with identity "
            f"(attestation_id={attestation_id!r}, attestation_version="
            f"{attestation_version!r})"
        )


class AttestationRegistry:
    """A typed, in-memory collection of :class:`Attestation` objects.

    Infrastructural storage only - see the module docstring. The registry
    preserves insertion order, is keyed by the ``(attestation_id,
    attestation_version)`` identity pair, rejects duplicate identities, and is
    append-only (there is intentionally no removal). It performs no validation,
    signature verification, authority resolution, trust evaluation, or decisioning
    over the attestations it holds.
    """

    def __init__(self, attestations: Iterable[Attestation] = ()) -> None:
        self._attestations: dict[_AttestationIdentity, Attestation] = {}
        self.add_all(attestations)

    def add(self, attestation: Attestation) -> None:
        """Add ``attestation`` under its ``(attestation_id, attestation_version)``.

        Raises:
            TypeError: if ``attestation`` is not an Attestation.
            DuplicateAttestationError: if its identity is already present.
        """
        if not isinstance(attestation, Attestation):
            raise TypeError(
                f"attestation must be an Attestation, got {type(attestation).__name__}"
            )
        identity = (attestation.attestation_id, attestation.attestation_version)
        if identity in self._attestations:
            raise DuplicateAttestationError(
                attestation.attestation_id, attestation.attestation_version
            )
        self._attestations[identity] = attestation

    def add_all(self, attestations: Iterable[Attestation]) -> None:
        """Add multiple attestations, in iteration order.

        This is sequential, not transactional: attestations preceding an invalid or
        duplicate one have already been added when the error is raised.

        Raises:
            TypeError: if ``attestations`` is not iterable, or any item is not an
                Attestation.
            DuplicateAttestationError: if any item's identity is already present.
        """
        for attestation in attestations:
            self.add(attestation)

    def get(self, attestation_id: str, attestation_version: str) -> Attestation:
        """Return the attestation stored under the given identity.

        Raises:
            TypeError: if ``attestation_id`` or ``attestation_version`` is not a str.
            AttestationNotFoundError: if no such attestation is present.
        """
        self._require_str_identity(attestation_id, attestation_version)
        try:
            return self._attestations[(attestation_id, attestation_version)]
        except KeyError:
            raise AttestationNotFoundError(
                attestation_id, attestation_version
            ) from None

    def contains(self, attestation_id: str, attestation_version: str) -> bool:
        """Return whether an attestation is present under the given identity.

        Raises:
            TypeError: if ``attestation_id`` or ``attestation_version`` is not a str.
        """
        self._require_str_identity(attestation_id, attestation_version)
        return (attestation_id, attestation_version) in self._attestations

    def identities(self) -> tuple[_AttestationIdentity, ...]:
        """Return the present ``(attestation_id, attestation_version)`` identities.

        In insertion order. A future layer can enumerate versions of an
        ``attestation_id`` from these pairs; the registry itself selects none.
        """
        return tuple(self._attestations)

    def attestations(self) -> tuple[Attestation, ...]:
        """Return the present attestations, in insertion order."""
        return tuple(self._attestations.values())

    @staticmethod
    def _require_str_identity(
        attestation_id: object, attestation_version: object
    ) -> None:
        if not isinstance(attestation_id, str):
            raise TypeError(
                f"attestation_id must be a str, got {type(attestation_id).__name__}"
            )
        if not isinstance(attestation_version, str):
            raise TypeError(
                "attestation_version must be a str, got "
                f"{type(attestation_version).__name__}"
            )

    def __contains__(self, identity: object) -> bool:
        return (
            isinstance(identity, tuple)
            and len(identity) == 2
            and all(isinstance(part, str) for part in identity)
            and identity in self._attestations
        )

    def __iter__(self) -> Iterator[Attestation]:
        return iter(self._attestations.values())

    def __len__(self) -> int:
        return len(self._attestations)
