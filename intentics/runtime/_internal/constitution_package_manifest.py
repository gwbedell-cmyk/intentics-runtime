"""Private definition of the constitution-package manifest.

This module defines a **typed, immutable manifest** describing the integrity
metadata of a specific versioned :class:`ConstitutionPackage` (RFC-0008): which
package revision was digested, which canonicalization policy produced the bytes,
which algorithm was used, and what digest value resulted. It is a portable
*description* — a small, self-contained object a caller can serialize, store, or
transmit alongside a package **without embedding the package itself** (RFC-0008
§20). It is the RFC-0008 §20 manifest step of the same integrity chain Phase 1
established (object -> canonical serialization -> digest -> manifest -> signature
-> verification), and the RFC-0008 analogue of the Sprint 20 evaluation-record
manifest.

Per RFC-0008 OQ-6, package manifests **reuse the Phase 1 manifest *pattern*** but
are **package-specific objects** — not literal ``EvaluationRecordManifest`` reuse.
Three deviations from the Phase 1 record manifest are deliberate and RFC-justified:

* **Package identity, not evaluation identity.** The manifest names a package
  revision ``(package_id, package_version)`` (RFC-0008 §10), never a record/trace
  id — a constitution package is a standalone artifact, not an evaluation event.
* **Clock-free and runtime-version-free.** The manifest carries **no**
  ``created_at`` timestamp and **no** ``runtime_version``. RFC-0008 embeds no clock
  (§35: "this model embeds no clock, so it cannot be tricked by time"; §36 purity
  parity: clock-free, I/O-free, offline-reproducible). This keeps the manifest
  fully deterministic and reconstructable from the digest.
* **Supported-algorithm enforcement.** ``digest_algorithm`` MUST be a supported
  algorithm (the Sprint 57 fixed ``sha-256``); an unsupported algorithm fails
  clearly, rather than merely requiring a non-empty string.

A manifest is **only** a description. It is **not** proof, **not** a signature,
**not** attestation, **not** trust, **not** authority, and **not** verification. It
carries no signature, signer, public key, private key, manifest-over-manifest,
attestation, verifier result, decision, aggregate verdict, package validity,
summary, count, or score. It asserts nothing about whether the package is
authentic, authorized, untampered, trusted, or legitimate — only *which* package
revision was digested and *how*.

Construction. The manifest is a plain frozen value object (so it can be built
directly, e.g. when deserializing). The
:class:`ConstitutionPackageManifestBuilder` is the controlled path that builds one
from a :class:`ConstitutionPackageDigest`: it derives the package identity,
algorithm, digest value, and canonicalization policy from the digest, so a built
manifest is consistent with its digest by construction. If a caller additionally
*asserts* any identity field, the builder **reconciles** it against the digest and
fails clearly on a mismatch. The builder resolves no reference, evaluates no rule
set, verifies no signature, reads no clock, and mutates nothing.

This is a private module. Consumers must import the manifest through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from intentics.runtime._internal.constitution_package_digest import (
    _ALGORITHM,
    ConstitutionPackageDigest,
)
from intentics.runtime._internal.result import RuntimeErrorDetail
from intentics.runtime._internal.validation import _require_non_empty_str

# The digest algorithms a manifest accepts. Tied to the Sprint 57 fixed algorithm,
# so the two never drift; a future algorithm is a deliberate, reviewed extension.
_SUPPORTED_ALGORITHMS = frozenset({_ALGORITHM})

# Error codes carried on a ConstitutionPackageManifestError.detail.
_CODE_INVALID_DIGEST = "invalid_digest"
_CODE_IDENTITY_MISMATCH = "manifest_identity_mismatch"


class ConstitutionPackageManifestError(Exception):
    """A structured error raised when a manifest cannot be built from a digest.

    This covers a builder input that is not a :class:`ConstitutionPackageDigest`,
    or a caller-asserted identity field that disagrees with the digest. The
    ``detail`` is a :class:`RuntimeErrorDetail`. (The value object itself validates
    its own fields with plain ``TypeError`` / ``ValueError`` in ``__post_init__``,
    matching :class:`ConstitutionPackageDigest`.)
    """

    def __init__(
        self, code: str, message: str, details: Mapping[str, str] | None = None
    ) -> None:
        self.detail = RuntimeErrorDetail(
            code=code, message=message, details=details or {}
        )
        super().__init__(message)

    @property
    def code(self) -> str:
        return self.detail.code


@dataclass(frozen=True, slots=True)
class ConstitutionPackageManifest:
    """An immutable description of a constitution package's digest provenance.

    Fields:

    * ``manifest_id`` — identifier of this manifest (its own reference handle;
      RFC-0008 §20 references manifests by an opaque value).
    * ``package_id`` / ``package_version`` — the digested package revision
      identity (RFC-0008 §10).
    * ``digest_algorithm`` / ``digest_value`` — the digest (a supported algorithm
      name and its lowercase-hex value).
    * ``canonicalization`` — the canonicalization-policy identifier the digest was
      computed against.

    It is a description only — no timestamp, runtime version, signature, signer,
    key, attestation, trust, authority, verifier result, or any decision/aggregate
    surface — and is fully deterministic (equal content -> equal manifest ->
    identical serialization).
    """

    manifest_id: str
    package_id: str
    package_version: str
    digest_algorithm: str
    digest_value: str
    canonicalization: str

    def __post_init__(self) -> None:
        for name in (
            "manifest_id",
            "package_id",
            "package_version",
            "digest_algorithm",
            "digest_value",
            "canonicalization",
        ):
            object.__setattr__(
                self, name, _require_non_empty_str(getattr(self, name), name)
            )
        # The algorithm must be one the Runtime supports (Sprint 57 fixes sha-256).
        if self.digest_algorithm not in _SUPPORTED_ALGORITHMS:
            raise ValueError(
                f"unsupported digest_algorithm {self.digest_algorithm!r}; "
                f"supported: {sorted(_SUPPORTED_ALGORITHMS)}"
            )
        # The digest value is a lowercase hex fingerprint.
        if any(ch not in "0123456789abcdef" for ch in self.digest_value):
            raise ValueError("digest_value must be a lowercase hex string")

    def to_dict(self) -> dict[str, Any]:
        return {
            "manifest_id": self.manifest_id,
            "package_id": self.package_id,
            "package_version": self.package_version,
            "digest_algorithm": self.digest_algorithm,
            "digest_value": self.digest_value,
            "canonicalization": self.canonicalization,
        }


class ConstitutionPackageManifestBuilder:
    """Builds a :class:`ConstitutionPackageManifest` from a package digest.

    The controlled construction path: it derives the package identity, algorithm,
    digest value, and canonicalization policy from the digest, so a built manifest
    is consistent with its digest by construction. It describes; it does not sign,
    attest, verify, resolve, canonicalize, persist, or decide.
    """

    def build(
        self,
        digest: ConstitutionPackageDigest,
        *,
        manifest_id: str,
        package_id: str | None = None,
        package_version: str | None = None,
        digest_algorithm: str | None = None,
        digest_value: str | None = None,
    ) -> ConstitutionPackageManifest:
        """Build a manifest describing ``digest``.

        The package identity, algorithm, digest value, and canonicalization policy
        are taken from ``digest``. If any of ``package_id`` / ``package_version`` /
        ``digest_algorithm`` / ``digest_value`` is also supplied, it is reconciled
        against the digest and a mismatch fails clearly.

        Raises:
            ConstitutionPackageManifestError: if ``digest`` is not a
                :class:`ConstitutionPackageDigest`, or a caller-asserted identity
                field disagrees with the digest.
            TypeError / ValueError: from the value object, for a malformed
                ``manifest_id`` or otherwise invalid field.
        """
        if not isinstance(digest, ConstitutionPackageDigest):
            raise ConstitutionPackageManifestError(
                _CODE_INVALID_DIGEST,
                "digest must be a ConstitutionPackageDigest, "
                f"got {type(digest).__name__}",
            )
        return ConstitutionPackageManifest(
            manifest_id=manifest_id,
            package_id=self._reconcile("package_id", package_id, digest.package_id),
            package_version=self._reconcile(
                "package_version", package_version, digest.package_version
            ),
            digest_algorithm=self._reconcile(
                "digest_algorithm", digest_algorithm, digest.algorithm
            ),
            digest_value=self._reconcile("digest_value", digest_value, digest.value),
            canonicalization=digest.canonicalization,
        )

    @staticmethod
    def _reconcile(name: str, provided: str | None, from_digest: str) -> str:
        """Return ``from_digest``, or ``provided`` if it matches; else fail."""
        if provided is None:
            return from_digest
        if provided != from_digest:
            raise ConstitutionPackageManifestError(
                _CODE_IDENTITY_MISMATCH,
                f"manifest {name} {provided!r} does not match digest "
                f"{name} {from_digest!r}",
                details={"field": name},
            )
        return provided
