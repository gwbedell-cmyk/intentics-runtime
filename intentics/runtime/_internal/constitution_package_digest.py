"""Private definition of the constitution-package digest.

This module computes a **deterministic cryptographic digest** over the canonical
form of a :class:`ConstitutionPackage` (Sprints 49/51). It digests the Sprint 56
canonical bytes, so the same package content always yields the same digest — a
stable *fingerprint* that future package manifest, signing, and verification
modules can refer to. It is the RFC-0008 §21 digest step of the same integrity
chain Phase 1 established for evaluation records
(object -> canonical serialization -> digest -> manifest -> signature -> verification),
and the RFC-0008 analogue of the Sprint 19 evaluation-record digest.

A digest is **only** a fingerprint. It is **not** proof of truth, **not** a
signature, **not** attestation, **not** trust, **not** authority, and **not**
package validity or verification. It says "this is the canonical content that was
digested"; it makes no claim that the package is authentic, authorized, untampered,
trusted, or legitimate. Establishing those is the job of later package
manifest/signing (integrity) and authority/trust (RFC-0007/RFC-0010) layers, which
will *consume* this digest.

Algorithm and format. The digest uses **SHA-256** over the UTF-8 canonical bytes,
and the digest value is a **lowercase hex** string (64 characters). The algorithm
is fixed (not configurable) but recorded explicitly on the result, so a future
change of algorithm is a deliberate, self-describing act. The digest also records
the **canonicalization policy identifier** it was computed against, so a digest is
never ambiguous about which canonical form produced it.

The digest result adds nothing beyond the fingerprint: no signature, signer,
public key, manifest, attestation, trust, authority, verifier result, decision,
aggregate verdict, summary, count, or score. The digestor resolves no reference,
evaluates no rule set, validates no authority or attestation, evaluates no trust
policy, verifies no signature, reads no clock, and mutates nothing.

This is a private module. Consumers must import the digestor through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from intentics.runtime._internal.constitution_package import ConstitutionPackage
from intentics.runtime._internal.constitution_package_canonicalization import (
    _CANONICALIZATION_ID,
    ConstitutionPackageCanonicalizationError,
    ConstitutionPackageCanonicalizer,
)
from intentics.runtime._internal.result import RuntimeErrorDetail
from intentics.runtime._internal.validation import _require_non_empty_str

# The digest algorithm this module implements (RFC-agnostic default; SHA-256).
_ALGORITHM = "sha-256"

# Error codes carried on a ConstitutionPackageDigestError.detail.
_CODE_INVALID_PACKAGE = "invalid_package"
_CODE_CANONICALIZATION_FAILED = "canonicalization_failed"


class ConstitutionPackageDigestError(Exception):
    """A structured error raised when a package cannot be digested.

    This covers an input that is not a :class:`ConstitutionPackage`, or a failure
    to obtain the canonical form to digest. The ``detail`` is a
    :class:`RuntimeErrorDetail`.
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
class ConstitutionPackageDigest:
    """A deterministic fingerprint of a canonical constitution package.

    It carries the package revision identity (``package_id`` / ``package_version``),
    the digest ``algorithm`` and its lowercase-hex ``value``, and the
    ``canonicalization`` policy identifier the value was computed against. It is a
    fingerprint and nothing more: no signature, signer, public key, manifest,
    attestation, trust, authority, verifier result, or any decision/aggregate
    surface.
    """

    package_id: str
    package_version: str
    algorithm: str
    value: str
    canonicalization: str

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
            self, "algorithm", _require_non_empty_str(self.algorithm, "algorithm")
        )
        object.__setattr__(self, "value", _require_non_empty_str(self.value, "value"))
        object.__setattr__(
            self,
            "canonicalization",
            _require_non_empty_str(self.canonicalization, "canonicalization"),
        )
        # The value is a lowercase hex fingerprint.
        if any(ch not in "0123456789abcdef" for ch in self.value):
            raise ValueError("digest value must be a lowercase hex string")

    def to_dict(self) -> dict[str, Any]:
        return {
            "package_id": self.package_id,
            "package_version": self.package_version,
            "algorithm": self.algorithm,
            "value": self.value,
            "canonicalization": self.canonicalization,
        }


class ConstitutionPackageDigestor:
    """Computes a :class:`ConstitutionPackageDigest` for a constitution package.

    It obtains the Sprint 56 canonical bytes and computes a SHA-256 digest over
    them. It holds no mutable state and is a pure function object; it mutates
    nothing and neither manifests, signs, attests, verifies, resolves, evaluates,
    nor decides.
    """

    def __init__(self) -> None:
        self._canonicalizer = ConstitutionPackageCanonicalizer()

    def digest(self, package: ConstitutionPackage) -> ConstitutionPackageDigest:
        """Return the SHA-256 digest of ``package``'s canonical form.

        The same package content always yields the same digest. The package and
        everything it embeds are left unmodified.

        Raises:
            ConstitutionPackageDigestError: if ``package`` is not a
                :class:`ConstitutionPackage`, or its canonical form cannot be
                produced.
        """
        if not isinstance(package, ConstitutionPackage):
            raise ConstitutionPackageDigestError(
                _CODE_INVALID_PACKAGE,
                "package must be a ConstitutionPackage, "
                f"got {type(package).__name__}",
            )
        try:
            canonical = self._canonicalizer.canonicalize(package)
        except ConstitutionPackageCanonicalizationError as exc:
            raise ConstitutionPackageDigestError(
                _CODE_CANONICALIZATION_FAILED,
                f"could not canonicalize package for digest: {exc}",
                details={"cause": exc.code},
            ) from exc

        value = hashlib.sha256(canonical).hexdigest()
        return ConstitutionPackageDigest(
            package_id=package.package_id,
            package_version=package.package_version,
            algorithm=_ALGORITHM,
            value=value,
            canonicalization=_CANONICALIZATION_ID,
        )
