"""Private definition of the RFC-0008 constitution package object model.

This module defines **descriptive, typed structures for constitution packages** - the
portable, versioned, inspectable carrier of constitutional material a *future* package
loader/registry/evaluator will consume. It models package data only: it **evaluates
nothing**. Nothing here evaluates a package, evaluates or loads a CRL rule set,
resolves a package reference, validates package authority, resolves authority, computes
authority status, validates an attestation, evaluates a trust policy, verifies a
signature, canonicalizes a package, generates a package digest/manifest/signature, or
makes any decision.

**RFC-0008 framing.** A constitution package is a *structured carrier* of
constitutional material - nothing more. It bundles a stable identity
(``package_id`` + ``package_version``), a declared purpose and optional jurisdiction, an
opaque issuer reference, a canonicalization policy id, explicit (possibly empty)
boundaries and constraints, opaque references to authority / attestation / trust-policy
material, an embedded CRL rule set and/or an opaque rule-set reference, detached
signature references, and descriptive metadata. **Package existence is not package
validity, trust, authority, or authorization.** A structurally valid package is not
thereby trusted, authoritative, authorized, or evaluated; a referenced signature is not
verification; a declared issuer/authority reference is not authority. The
``canonicalization`` field *names* a policy but produces no canonical bytes;
``boundaries`` are carried but not enforced; ``constraints`` are carried but not
evaluated.

**References are opaque and unresolved.** Every reference here (authority, attestation,
trust-policy, signature, and the ``crl_rule_set_reference`` string) is an **opaque
locator/descriptor**. This module dereferences, resolves, fetches, and validates
**nothing** about any referenced target - no network, filesystem, registry, database,
external-service, or ambient-discovery lookup (RFC-0008 OQ-2/§35). A reference's
presence asserts only that the package *names* that target, never that the target
exists, is valid, is active, is trusted, or was verified.

**Embedded vs. referenced material.** The CRL rule set is the one material the package
may carry **inline** (the embedded :class:`CRLRuleSet`, RFC-0008 §13) - everything else
is references only. Full ``AuthorityRecord`` / ``Attestation`` / ``TrustPolicy`` objects
are **never embedded** (RFC-0008 OQ-3/§24/§25); only references to them are carried.
Package signatures are **detached/referenced, not embedded** (RFC-0008 OQ-4/§22).

**CRL material rule (RFC-0008 §13/PV-3).** A package must carry **at least one** CRL
material source: an embedded ``crl_rule_set`` and/or an opaque
``crl_rule_set_reference``. Both **may** coexist - the embedded ``crl_rule_set`` is
authoritative for (later) evaluation and the ``crl_rule_set_reference`` is
metadata/provenance/external-locator only. Only carrying **neither** is a structural
error.

**Deferred (RFC-0008).** Package evaluation, CRL rule-set evaluation/loading, reference
resolution, package authority validation, attestation validation, trust-policy
evaluation, signature verification, canonicalization, digest/manifest/signature
generation, a package registry/query, and constitutional decisioning are all **not**
modeled here.

This is a private module. Consumers must import these types through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import Any

from intentics.runtime._internal.crl_rule_set import CRLRuleSet
from intentics.runtime._internal.model import (
    ConstitutionalBoundary,
    ConstitutionalConstraint,
)
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _require_non_empty_str,
)


@dataclass(frozen=True, slots=True)
class ConstitutionPackageAuthorityReference:
    """An opaque reference to an RFC-0007 authority record (RFC-0008 §12).

    ``authority_id`` names the authority record the package's issuance/application
    *claims* to rest on; ``authority_version`` optionally pins a revision. This is a
    **reference only**: the full ``AuthorityRecord`` is never embedded (RFC-0008 OQ-3),
    nothing is resolved, and no authority status is computed. Reference presence is not
    authority.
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
class ConstitutionPackageAttestationReference:
    """An opaque reference to an attestation (RFC-0008 §24).

    ``attestation_id`` names the attestation the package references as evidence;
    ``attestation_version`` optionally pins a revision. This is a **reference only**:
    the full ``Attestation`` is never embedded, nothing is resolved, and no attestation
    is validated. Reference presence is not attestation validity.
    """

    attestation_id: str
    attestation_version: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "attestation_id",
            _require_non_empty_str(self.attestation_id, "attestation_id"),
        )
        if self.attestation_version is not None:
            object.__setattr__(
                self,
                "attestation_version",
                _require_non_empty_str(self.attestation_version, "attestation_version"),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "attestation_id": self.attestation_id,
            "attestation_version": self.attestation_version,
        }


@dataclass(frozen=True, slots=True)
class ConstitutionPackageTrustPolicyReference:
    """An opaque reference to an RFC-0010 trust policy (RFC-0008 §25).

    ``policy_id`` names the trust policy the package references; ``policy_version``
    optionally pins a revision. This is a **reference only**: the full ``TrustPolicy``
    is never embedded, nothing is resolved, and no trust policy is evaluated. Reference
    presence is not trust.
    """

    policy_id: str
    policy_version: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "policy_id", _require_non_empty_str(self.policy_id, "policy_id")
        )
        if self.policy_version is not None:
            object.__setattr__(
                self,
                "policy_version",
                _require_non_empty_str(self.policy_version, "policy_version"),
            )

    def to_dict(self) -> dict[str, Any]:
        return {"policy_id": self.policy_id, "policy_version": self.policy_version}


@dataclass(frozen=True, slots=True)
class ConstitutionPackageSignatureReference:
    """A detached, opaque reference to a signature over the package (RFC-0008 §22).

    ``signature_id`` is an opaque locator for a signature artifact; ``signature_type``
    is an optional opaque kind. **Package signatures are detached/referenced, not
    embedded** - no cryptographic payload is carried here. Reference presence is **not**
    signature verification: even a (separately) verified signature establishes
    authenticity, never authority. Nothing is verified here.
    """

    signature_id: str
    signature_type: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "signature_id",
            _require_non_empty_str(self.signature_id, "signature_id"),
        )
        if self.signature_type is not None:
            object.__setattr__(
                self,
                "signature_type",
                _require_non_empty_str(self.signature_type, "signature_type"),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "signature_id": self.signature_id,
            "signature_type": self.signature_type,
        }


@dataclass(frozen=True, slots=True)
class ConstitutionPackageIssuerReference:
    """An opaque reference to the RFC-0007 principal that issued the package (§11).

    ``principal_id`` names the principal *claimed* to have issued/authored the package;
    ``key_reference`` is an optional opaque locator for a public key (a key id/URI/
    fingerprint), never key bytes and never a private key. This is a **reference only**
    and a **claim, not proof**: the full ``AuthorityRecord`` / principal identity is
    never embedded, nothing is resolved, no signature is verified, and no authority
    status is computed. Reference presence is not authority (RFC-0008 §11/§23).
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
        return {"principal_id": self.principal_id, "key_reference": self.key_reference}


@dataclass(frozen=True, slots=True)
class ConstitutionPackage:
    """A descriptive RFC-0008 constitution package - a carrier, not a verdict.

    A package names an identity (``package_id`` + ``package_version``), a required
    ``declared_purpose`` and optional ``declared_jurisdiction``, a required
    ``issuer_reference`` (opaque), a required ``canonicalization`` policy id
    (descriptive), required ``boundaries`` and ``constraints`` (explicit but MAY be
    empty), opaque references to authority / attestation / trust-policy material, **at
    least one** CRL material source (an embedded ``crl_rule_set`` and/or an opaque
    ``crl_rule_set_reference``), detached ``signature_references``, and descriptive
    ``metadata``. It carries package data only and computes nothing.

    Identity is ``(package_id, package_version)`` (see :attr:`identity`), matched
    **exactly** - there is no silent minor-version substitution (RFC-0008 OQ-7). The
    required RFC-0008 §8 fields (``issuer_reference`` / ``canonicalization`` /
    ``boundaries`` / ``constraints``) MUST be supplied explicitly so that absence of
    material is explicit, never implicit (§31/§146) - ``boundaries`` / ``constraints``
    MAY be empty but MUST be given. The reference collections default to an empty tuple
    (supplied but empty); ``metadata`` is an optional descriptive string-to-string map.

    Structural validation (at construction) checks that ``package_id`` /
    ``package_version`` / ``declared_purpose`` / ``canonicalization`` are present
    non-empty strings, that ``issuer_reference`` is a
    :class:`ConstitutionPackageIssuerReference`, that ``boundaries`` /``constraints``
    hold well-formed :class:`ConstitutionalBoundary` / :class:`ConstitutionalConstraint`
    objects, that ``declared_jurisdiction`` (if present) is a non-empty string, that
    each reference collection holds well-formed references of the right type, that an
    embedded ``crl_rule_set`` (if present) is a :class:`CRLRuleSet`, that a
    ``crl_rule_set_reference`` (if present) is a non-empty string, and that **at least
    one** of the two CRL material sources is present (both may coexist). It performs no
    evaluation, resolution, canonicalization, enforcement, or verification of any kind:
    ``canonicalization`` names a policy but produces no canonical bytes, ``boundaries``
    are not enforced, ``constraints`` are not evaluated, and ``issuer_reference`` is not
    resolved.
    """

    package_id: str
    package_version: str
    declared_purpose: str
    issuer_reference: ConstitutionPackageIssuerReference
    canonicalization: str
    boundaries: Sequence[ConstitutionalBoundary]
    constraints: Sequence[ConstitutionalConstraint]
    declared_jurisdiction: str | None = None
    authority_references: Sequence[ConstitutionPackageAuthorityReference] = ()
    crl_rule_set: CRLRuleSet | None = None
    crl_rule_set_reference: str | None = None
    attestation_references: Sequence[ConstitutionPackageAttestationReference] = ()
    trust_policy_references: Sequence[ConstitutionPackageTrustPolicyReference] = ()
    signature_references: Sequence[ConstitutionPackageSignatureReference] = ()
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "package_id", _require_non_empty_str(self.package_id, "package_id")
        )
        object.__setattr__(
            self,
            "package_version",
            _require_non_empty_str(self.package_version, "package_version"),
        )
        object.__setattr__(
            self,
            "declared_purpose",
            _require_non_empty_str(self.declared_purpose, "declared_purpose"),
        )

        # Required RFC-0008 §8 fields (descriptive only; nothing is resolved,
        # canonicalized, enforced, or evaluated here).
        if not isinstance(self.issuer_reference, ConstitutionPackageIssuerReference):
            raise TypeError(
                "issuer_reference must be a ConstitutionPackageIssuerReference, "
                f"got {type(self.issuer_reference).__name__}"
            )
        object.__setattr__(
            self,
            "canonicalization",
            _require_non_empty_str(self.canonicalization, "canonicalization"),
        )
        object.__setattr__(
            self,
            "boundaries",
            _freeze_object_tuple(self.boundaries, ConstitutionalBoundary, "boundaries"),
        )
        object.__setattr__(
            self,
            "constraints",
            _freeze_object_tuple(
                self.constraints, ConstitutionalConstraint, "constraints"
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

        object.__setattr__(
            self,
            "authority_references",
            _freeze_object_tuple(
                self.authority_references,
                ConstitutionPackageAuthorityReference,
                "authority_references",
            ),
        )
        object.__setattr__(
            self,
            "attestation_references",
            _freeze_object_tuple(
                self.attestation_references,
                ConstitutionPackageAttestationReference,
                "attestation_references",
            ),
        )
        object.__setattr__(
            self,
            "trust_policy_references",
            _freeze_object_tuple(
                self.trust_policy_references,
                ConstitutionPackageTrustPolicyReference,
                "trust_policy_references",
            ),
        )
        object.__setattr__(
            self,
            "signature_references",
            _freeze_object_tuple(
                self.signature_references,
                ConstitutionPackageSignatureReference,
                "signature_references",
            ),
        )

        # Embedded CRL rule set: carried inline as data, never evaluated or loaded.
        if self.crl_rule_set is not None and not isinstance(
            self.crl_rule_set, CRLRuleSet
        ):
            raise TypeError(
                "crl_rule_set must be a CRLRuleSet, "
                f"got {type(self.crl_rule_set).__name__}"
            )
        # Opaque rule-set reference: an identifier string, never resolved.
        if self.crl_rule_set_reference is not None:
            object.__setattr__(
                self,
                "crl_rule_set_reference",
                _require_non_empty_str(
                    self.crl_rule_set_reference, "crl_rule_set_reference"
                ),
            )

        # CRL material rule (RFC-0008 §13/PV-3): at least one source must be present.
        # Both MAY coexist - the embedded crl_rule_set is authoritative for evaluation
        # and the crl_rule_set_reference is metadata/provenance only. Only carrying
        # neither is a structural error.
        has_embedded = self.crl_rule_set is not None
        has_reference = self.crl_rule_set_reference is not None
        if not has_embedded and not has_reference:
            raise ValueError(
                "a constitution package must carry at least one CRL material source, "
                "but neither crl_rule_set nor crl_rule_set_reference is present"
            )

        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    @property
    def identity(self) -> tuple[str, str]:
        """The package revision identity ``(package_id, package_version)``."""
        return (self.package_id, self.package_version)

    def to_dict(self) -> dict[str, Any]:
        return {
            "package_id": self.package_id,
            "package_version": self.package_version,
            "declared_purpose": self.declared_purpose,
            "issuer_reference": self.issuer_reference.to_dict(),
            "canonicalization": self.canonicalization,
            "boundaries": [boundary.to_dict() for boundary in self.boundaries],
            "constraints": [constraint.to_dict() for constraint in self.constraints],
            "declared_jurisdiction": self.declared_jurisdiction,
            "authority_references": [
                reference.to_dict() for reference in self.authority_references
            ],
            "crl_rule_set": (
                None
                if self.crl_rule_set is None
                else {"rules": [rule.to_dict() for rule in self.crl_rule_set.rules()]}
            ),
            "crl_rule_set_reference": self.crl_rule_set_reference,
            "attestation_references": [
                reference.to_dict() for reference in self.attestation_references
            ],
            "trust_policy_references": [
                reference.to_dict() for reference in self.trust_policy_references
            ],
            "signature_references": [
                reference.to_dict() for reference in self.signature_references
            ],
            "metadata": dict(self.metadata),
        }
