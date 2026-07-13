"""Private definition of the constitution package registry.

This module provides **infrastructural storage only** for RFC-0008 constitution
packages. A :class:`ConstitutionPackageRegistry` holds :class:`ConstitutionPackage`
objects (Sprint 49) and lets callers add, retrieve, list, and test for the existence of
them by **package identity**. It is the package-layer analogue of the trust policy
registry (Sprint 42), the attestation registry (Sprint 35), the authority record
registry (Sprint 26), the constitutional constraint registry (Sprint 5), and the CRL
rule set (Sprint 11).

The registry NEVER evaluates a package, evaluates or loads its embedded CRL rule set,
resolves a ``crl_rule_set_reference`` or any authority / attestation / trust-policy /
signature reference, validates package authority, resolves authority, validates an
attestation, evaluates a trust policy, verifies a signature, canonicalizes a package,
generates a package digest/manifest/signature, scores, escalates, enforces, allows,
denies, authorizes, or decides anything. It does not understand what a package *means* -
only that it is a named, immutable object to be held and looked up. **Storing a package
is not evaluating it.** In particular, package existence is not package validity: a
structurally valid, stored package is not thereby *trusted*, *authoritative*, or
*authorized*, a referenced signature is not verification, and a declared authority
reference is not authority. References remain opaque and unresolved (RFC-0008
OQ-2/§35); the registry dereferences nothing.

Constitution package identity
-----------------------------
Identity is the **pair** ``(package_id, package_version)`` - the same composite identity
the :class:`ConstitutionPackage` exposes as ``identity``. ``package_id`` names a package
across all its revisions; ``package_version`` distinguishes a specific revision, and
different revisions are meant to **coexist and be distinguishable** (version *selection*
is a later concern, and RFC-0008 OQ-7 forbids silent minor-version substitution).
Keying by ``package_id`` alone would force an eviction/supersession decision - out of
scope this sprint - so the registry keys by the full pair: it stores exactly the
revisions it is
given, rejects only true identity duplicates (exact-match, no silent substitution), and
selects nothing. Adding a second package with an already-present ``(package_id,
package_version)`` is a duplicate; adding a *different* version of the same
``package_id`` is not.

This is a private module. Consumers must import the registry through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from intentics.runtime._internal.constitution_package import ConstitutionPackage

_ConstitutionPackageIdentity = tuple[str, str]


class ConstitutionPackageRegistryError(Exception):
    """Base class for all constitution-package-registry errors.

    Consumers may catch this to handle any registry failure, or catch the more
    specific subclasses below.
    """


class DuplicateConstitutionPackageError(ConstitutionPackageRegistryError):
    """Raised when adding a package whose identity is already present.

    The offending identity is available as :attr:`package_id` and
    :attr:`package_version`.
    """

    def __init__(self, package_id: str, package_version: str) -> None:
        self.package_id = package_id
        self.package_version = package_version
        super().__init__(
            f"a constitution package with identity "
            f"(package_id={package_id!r}, package_version={package_version!r}) "
            f"is already present"
        )


class ConstitutionPackageNotFoundError(ConstitutionPackageRegistryError):
    """Raised when looking up an identity that is not present.

    The requested identity is available as :attr:`package_id` and
    :attr:`package_version`.
    """

    def __init__(self, package_id: str, package_version: str) -> None:
        self.package_id = package_id
        self.package_version = package_version
        super().__init__(
            f"no constitution package is present with identity "
            f"(package_id={package_id!r}, package_version={package_version!r})"
        )


class ConstitutionPackageRegistry:
    """A typed, in-memory collection of :class:`ConstitutionPackage` objects.

    Infrastructural storage only - see the module docstring. The registry preserves
    insertion order, is keyed by the ``(package_id, package_version)`` identity pair,
    rejects duplicate identities, and is append-only (there is intentionally no
    removal). It performs no package evaluation, CRL rule-set evaluation/loading,
    reference resolution, authority validation, attestation validation, trust
    evaluation, signature verification, canonicalization, or decisioning over the
    packages it holds.
    """

    def __init__(self, packages: Iterable[ConstitutionPackage] = ()) -> None:
        self._packages: dict[_ConstitutionPackageIdentity, ConstitutionPackage] = {}
        self.add_all(packages)

    def add(self, package: ConstitutionPackage) -> None:
        """Add ``package`` under its ``(package_id, package_version)`` identity.

        Raises:
            TypeError: if ``package`` is not a ConstitutionPackage.
            DuplicateConstitutionPackageError: if its identity is already present.
        """
        if not isinstance(package, ConstitutionPackage):
            raise TypeError(
                f"package must be a ConstitutionPackage, got {type(package).__name__}"
            )
        identity = (package.package_id, package.package_version)
        if identity in self._packages:
            raise DuplicateConstitutionPackageError(
                package.package_id, package.package_version
            )
        self._packages[identity] = package

    def add_all(self, packages: Iterable[ConstitutionPackage]) -> None:
        """Add multiple packages, in iteration order.

        This is sequential, not transactional: packages preceding an invalid or
        duplicate one have already been added when the error is raised.

        Raises:
            TypeError: if ``packages`` is not iterable, or any item is not a
                ConstitutionPackage.
            DuplicateConstitutionPackageError: if any item's identity is already
                present.
        """
        for package in packages:
            self.add(package)

    def get(self, package_id: str, package_version: str) -> ConstitutionPackage:
        """Return the package stored under the given identity.

        Raises:
            TypeError: if ``package_id`` or ``package_version`` is not a str.
            ConstitutionPackageNotFoundError: if no such package is present.
        """
        self._require_str_identity(package_id, package_version)
        try:
            return self._packages[(package_id, package_version)]
        except KeyError:
            raise ConstitutionPackageNotFoundError(
                package_id, package_version
            ) from None

    def contains(self, package_id: str, package_version: str) -> bool:
        """Return whether a package is present under the given identity.

        Raises:
            TypeError: if ``package_id`` or ``package_version`` is not a str.
        """
        self._require_str_identity(package_id, package_version)
        return (package_id, package_version) in self._packages

    def identities(self) -> tuple[_ConstitutionPackageIdentity, ...]:
        """Return the present ``(package_id, package_version)`` identities.

        In insertion order. A future layer can enumerate versions of a ``package_id``
        from these pairs; the registry itself selects none.
        """
        return tuple(self._packages)

    def packages(self) -> tuple[ConstitutionPackage, ...]:
        """Return the present packages, in insertion order."""
        return tuple(self._packages.values())

    @staticmethod
    def _require_str_identity(package_id: object, package_version: object) -> None:
        if not isinstance(package_id, str):
            raise TypeError(
                f"package_id must be a str, got {type(package_id).__name__}"
            )
        if not isinstance(package_version, str):
            raise TypeError(
                f"package_version must be a str, got {type(package_version).__name__}"
            )

    def __contains__(self, identity: object) -> bool:
        return (
            isinstance(identity, tuple)
            and len(identity) == 2
            and all(isinstance(part, str) for part in identity)
            and identity in self._packages
        )

    def __iter__(self) -> Iterator[ConstitutionPackage]:
        return iter(self._packages.values())

    def __len__(self) -> int:
        return len(self._packages)
