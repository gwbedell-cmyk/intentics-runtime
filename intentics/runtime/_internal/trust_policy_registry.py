"""Private definition of the trust policy registry.

This module provides **infrastructural storage only** for RFC-0010 trust policies.
A :class:`TrustPolicyRegistry` holds :class:`TrustPolicy` objects (Sprint 41) and
lets callers add, retrieve, list, and test for the existence of them by **policy
identity**. It is the trust-layer analogue of the attestation registry (Sprint 35),
the authority record registry (Sprint 26), the constitutional constraint registry
(Sprint 5), and the CRL rule set (Sprint 11).

The registry NEVER evaluates a trust policy, applies RFC-0010 trust precedence,
resolves a trust anchor, resolves ``trusted_issuers`` / ``trusted_attestors`` /
``trusted_authority_references`` (opaque strings, v1) or any reference, validates an
attestation, resolves authority, verifies a signature, evaluates constitution
packages, scores, escalates, enforces, allows, denies, authorizes, or decides
anything. It does not understand what a policy *means* - only that it is a named,
immutable object to be held and looked up. **Storing a policy is not evaluating
it.** In particular, nothing here produces trust: policy existence, grant presence,
a trusted-issuer/attestor/authority-reference, or a trust-anchor presence is not a
computed trust result, and a structurally valid policy is not thereby *trusted*.
This sprint does not unify ``TrustResultStatus`` (the canonical RFC-0010 vocabulary)
with the Sprint 39 ``AttestationTrustStatus`` placeholder.

Trust policy identity (policy)
------------------------------
Identity is the **pair** ``(policy_id, policy_version)`` - the same composite
identity the :class:`TrustPolicy` exposes as ``identity``. ``policy_id`` names a
policy; ``policy_version`` distinguishes its revisions, which are meant to
**coexist and be distinguishable** (version *selection* is a later concern). Keying
by ``policy_id`` alone would force an eviction/supersession decision - interpretation
out of scope this sprint - so the registry keys by the full pair: it stores exactly
the revisions it is given, rejects only true identity duplicates, and selects
nothing. Adding a second policy with an already-present ``(policy_id,
policy_version)`` is a duplicate; adding a *different* version of the same
``policy_id`` is not.

This is a private module. Consumers must import the registry through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from intentics.runtime._internal.trust_policy import TrustPolicy

_TrustPolicyIdentity = tuple[str, str]


class TrustPolicyRegistryError(Exception):
    """Base class for all trust-policy-registry errors.

    Consumers may catch this to handle any registry failure, or catch the more
    specific subclasses below.
    """


class DuplicateTrustPolicyError(TrustPolicyRegistryError):
    """Raised when adding a policy whose identity is already present.

    The offending identity is available as :attr:`policy_id` and
    :attr:`policy_version`.
    """

    def __init__(self, policy_id: str, policy_version: str) -> None:
        self.policy_id = policy_id
        self.policy_version = policy_version
        super().__init__(
            f"a trust policy with identity "
            f"(policy_id={policy_id!r}, policy_version={policy_version!r}) "
            f"is already present"
        )


class TrustPolicyNotFoundError(TrustPolicyRegistryError):
    """Raised when looking up an identity that is not present.

    The requested identity is available as :attr:`policy_id` and
    :attr:`policy_version`.
    """

    def __init__(self, policy_id: str, policy_version: str) -> None:
        self.policy_id = policy_id
        self.policy_version = policy_version
        super().__init__(
            f"no trust policy is present with identity "
            f"(policy_id={policy_id!r}, policy_version={policy_version!r})"
        )


class TrustPolicyRegistry:
    """A typed, in-memory collection of :class:`TrustPolicy` objects.

    Infrastructural storage only - see the module docstring. The registry preserves
    insertion order, is keyed by the ``(policy_id, policy_version)`` identity pair,
    rejects duplicate identities, and is append-only (there is intentionally no
    removal). It performs no trust evaluation, precedence, anchor/grant resolution,
    attestation validation, authority resolution, or decisioning over the policies
    it holds.
    """

    def __init__(self, policies: Iterable[TrustPolicy] = ()) -> None:
        self._policies: dict[_TrustPolicyIdentity, TrustPolicy] = {}
        self.add_all(policies)

    def add(self, policy: TrustPolicy) -> None:
        """Add ``policy`` under its ``(policy_id, policy_version)`` identity.

        Raises:
            TypeError: if ``policy`` is not a TrustPolicy.
            DuplicateTrustPolicyError: if its identity is already present.
        """
        if not isinstance(policy, TrustPolicy):
            raise TypeError(
                f"policy must be a TrustPolicy, got {type(policy).__name__}"
            )
        identity = (policy.policy_id, policy.policy_version)
        if identity in self._policies:
            raise DuplicateTrustPolicyError(policy.policy_id, policy.policy_version)
        self._policies[identity] = policy

    def add_all(self, policies: Iterable[TrustPolicy]) -> None:
        """Add multiple policies, in iteration order.

        This is sequential, not transactional: policies preceding an invalid or
        duplicate one have already been added when the error is raised.

        Raises:
            TypeError: if ``policies`` is not iterable, or any item is not a
                TrustPolicy.
            DuplicateTrustPolicyError: if any item's identity is already present.
        """
        for policy in policies:
            self.add(policy)

    def get(self, policy_id: str, policy_version: str) -> TrustPolicy:
        """Return the policy stored under the given identity.

        Raises:
            TypeError: if ``policy_id`` or ``policy_version`` is not a str.
            TrustPolicyNotFoundError: if no such policy is present.
        """
        self._require_str_identity(policy_id, policy_version)
        try:
            return self._policies[(policy_id, policy_version)]
        except KeyError:
            raise TrustPolicyNotFoundError(policy_id, policy_version) from None

    def contains(self, policy_id: str, policy_version: str) -> bool:
        """Return whether a policy is present under the given identity.

        Raises:
            TypeError: if ``policy_id`` or ``policy_version`` is not a str.
        """
        self._require_str_identity(policy_id, policy_version)
        return (policy_id, policy_version) in self._policies

    def identities(self) -> tuple[_TrustPolicyIdentity, ...]:
        """Return the present ``(policy_id, policy_version)`` identities.

        In insertion order. A future layer can enumerate versions of a ``policy_id``
        from these pairs; the registry itself selects none.
        """
        return tuple(self._policies)

    def policies(self) -> tuple[TrustPolicy, ...]:
        """Return the present policies, in insertion order."""
        return tuple(self._policies.values())

    @staticmethod
    def _require_str_identity(policy_id: object, policy_version: object) -> None:
        if not isinstance(policy_id, str):
            raise TypeError(f"policy_id must be a str, got {type(policy_id).__name__}")
        if not isinstance(policy_version, str):
            raise TypeError(
                f"policy_version must be a str, got {type(policy_version).__name__}"
            )

    def __contains__(self, identity: object) -> bool:
        return (
            isinstance(identity, tuple)
            and len(identity) == 2
            and all(isinstance(part, str) for part in identity)
            and identity in self._policies
        )

    def __iter__(self) -> Iterator[TrustPolicy]:
        return iter(self._policies.values())

    def __len__(self) -> int:
        return len(self._policies)
