"""Private definition of the constitution-package-manifest signer.

This module defines a controlled signing *operation*: it canonicalizes a
:class:`ConstitutionPackageManifest` (Sprints 58/59) via the **Sprint 59
canonicalizer** (reused, never re-implemented), asks a **caller-supplied signing
callable** to sign those canonical bytes, and returns a
:class:`ConstitutionPackageManifestSignature` (Sprint 60) binding the resulting
signature value to the manifest's package/manifest identity. It is the RFC-0008 §22
signing step of the same integrity chain Phase 1 established
(object -> canonical serialization -> digest -> manifest -> manifest canonicalization
-> signature -> verification), and the RFC-0008 analogue of the Sprint 23
evaluation-manifest signer.

Key management is deliberately **out of scope**. The signer never generates, stores,
loads, rotates, selects, or discovers keys, and never calls an external key service.
All key material stays with the caller: the caller passes a ``signing_function`` — a
``Callable[[bytes], str]`` that takes the canonical payload and returns a signature
value — that holds and uses the private key entirely outside the Runtime. The Runtime
orchestrates; it never sees, holds, or persists a key, and no Runtime domain model
carries key material.

Signing is **not** verification, **not** trust, **not** authority, and **not** a
constitutional decision. The signer does not verify the signature it produces, does
not check whether the signer is trusted or authoritative, never resolves a signer
identity/certificate from any external system, never inspects package contents, and
emits no allow/deny/authorize/decision surface. It produces signature material over a
canonical payload and nothing more; a produced signature is not a claim of validity.

Determinism and identity. Consistent with the RFC-0008 package layer (Sprints 57-60),
this signer is **deterministic and clock-free**: it mints no ``uuid`` and reads no
clock. ``signature_id`` is **caller-supplied** (as the Sprint 58 manifest builder
requires ``manifest_id``), so signing the same manifest with the same
``signature_id`` and a deterministic ``signing_function`` yields an identical
signature object. The signed package identity ``(package_id, package_version)``, the
``manifest_id``, and the ``canonicalization`` policy are taken from the manifest, so
the signature is bound to the manifest by construction.

Algorithm is opaque (RFC-0008 §22, Sprint 60 CTO ruling). The signed payload and
signature algorithm are deferred by RFC-0008 §22, so ``algorithm`` is a required
non-empty **opaque** label — there is **no** supported-algorithm vocabulary and no
``unsupported_algorithm`` path. A missing/empty algorithm (or signer / key reference)
is rejected structurally when the signature object is constructed.

Signature value. Whatever the callable returns is treated as an opaque non-empty
string (its encoding is the algorithm's concern); its cryptographic correctness is
**not** checked here. Malformed signer output is **not** silently repaired: an empty
or non-``str`` return fails clearly.

This is a private module. Consumers must import the signer through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping

from intentics.runtime._internal.constitution_package_manifest import (
    ConstitutionPackageManifest,
)
from intentics.runtime._internal.constitution_package_manifest_canonicalization import (
    ConstitutionPackageManifestCanonicalizationError,
    ConstitutionPackageManifestCanonicalizer,
)
from intentics.runtime._internal.constitution_package_manifest_signature import (
    ConstitutionPackageManifestSignature,
)
from intentics.runtime._internal.result import RuntimeErrorDetail

# Error codes carried on a ConstitutionPackageManifestSigningError.detail. These match
# the established signer vocabulary (EvaluationManifestSigner).
_CODE_INVALID_MANIFEST = "invalid_manifest"
_CODE_CANONICALIZATION_FAILED = "canonicalization_failed"
_CODE_MISSING_SIGNING_FUNCTION = "missing_signing_function"
_CODE_SIGNING_FAILED = "signing_failed"
_CODE_INVALID_SIGNATURE_VALUE = "invalid_signature_value"
_CODE_INVALID_SIGNATURE_FIELDS = "invalid_signature_fields"


class ConstitutionPackageManifestSigningError(Exception):
    """A structured error raised when a package manifest cannot be signed.

    Covers an invalid manifest, a canonicalization failure, a missing signing
    callable, a signing-callable failure, an invalid returned signature value, or
    invalid signature fields (e.g. an empty algorithm / signer / key reference). The
    ``detail`` is a :class:`RuntimeErrorDetail`.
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


class ConstitutionPackageManifestSigner:
    """Signs a canonical package-manifest payload with a caller-supplied callable.

    See the module docstring for scope and policies. The signer holds no key material
    and no mutable state; it is a pure orchestration object that reuses the Sprint 59
    :class:`ConstitutionPackageManifestCanonicalizer` for the canonical bytes.
    """

    def __init__(self) -> None:
        self._canonicalizer = ConstitutionPackageManifestCanonicalizer()

    def sign(
        self,
        manifest: ConstitutionPackageManifest,
        *,
        signature_id: str,
        algorithm: str,
        signing_function: Callable[[bytes], str] | None = None,
        signer: str | None = None,
        public_key_reference: str | None = None,
    ) -> ConstitutionPackageManifestSignature:
        """Sign ``manifest``'s canonical form and return the signature object.

        ``signing_function`` receives the Sprint 59 canonical manifest bytes and must
        return the signature value as a non-empty string. The private key it uses
        stays entirely with the caller. ``signature_id`` and ``algorithm`` are
        caller-supplied; the package identity (``package_id`` / ``package_version``),
        ``manifest_id``, and ``canonicalization`` policy are taken from ``manifest``.
        The manifest is not modified.

        Raises:
            ConstitutionPackageManifestSigningError: for an invalid manifest, a
                canonicalization failure, a missing/failing signing callable, an
                invalid returned value, or invalid signature fields.
        """
        if not isinstance(manifest, ConstitutionPackageManifest):
            raise ConstitutionPackageManifestSigningError(
                _CODE_INVALID_MANIFEST,
                "manifest must be a ConstitutionPackageManifest, "
                f"got {type(manifest).__name__}",
            )
        if signing_function is None or not callable(signing_function):
            raise ConstitutionPackageManifestSigningError(
                _CODE_MISSING_SIGNING_FUNCTION,
                "a signing_function callable (bytes -> str) is required",
            )

        try:
            canonical = self._canonicalizer.canonicalize(manifest)
        except ConstitutionPackageManifestCanonicalizationError as exc:
            raise ConstitutionPackageManifestSigningError(
                _CODE_CANONICALIZATION_FAILED,
                f"could not canonicalize manifest for signing: {exc}",
                details={"cause": exc.code},
            ) from exc

        try:
            value = signing_function(canonical)
        except Exception as exc:
            raise ConstitutionPackageManifestSigningError(
                _CODE_SIGNING_FAILED,
                f"signing_function raised: {type(exc).__name__}",
            ) from exc

        if not isinstance(value, str) or not value:
            raise ConstitutionPackageManifestSigningError(
                _CODE_INVALID_SIGNATURE_VALUE,
                "signing_function must return a non-empty str signature value",
            )

        try:
            return ConstitutionPackageManifestSignature(
                signature_id=signature_id,
                package_id=manifest.package_id,
                package_version=manifest.package_version,
                manifest_id=manifest.manifest_id,
                canonicalization=manifest.canonicalization,
                algorithm=algorithm,
                value=value,
                signer=signer,
                public_key_reference=public_key_reference,
            )
        except (ValueError, TypeError) as exc:
            raise ConstitutionPackageManifestSigningError(
                _CODE_INVALID_SIGNATURE_FIELDS,
                f"invalid signature fields: {exc}",
            ) from exc
