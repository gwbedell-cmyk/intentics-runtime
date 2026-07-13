"""Private definition of the constitution-package integrity verifier.

This module defines a **composite integrity-verification operation**. It checks that
a :class:`ConstitutionPackage` (Sprints 49/51), its
:class:`ConstitutionPackageManifest` (Sprints 58/59), and its detached
:class:`ConstitutionPackageManifestSignature` (Sprint 60) form a single, unbroken
RFC-0008 §21-§22 integrity binding, using a **caller-supplied verification
callable**. It answers exactly one composite question - *do this package, manifest,
and signature form an intact integrity binding under the supplied verification
function?* - and returns a structured
:class:`ConstitutionPackageIntegrityVerificationResult`.

**Orchestration only - no new machinery.** The verifier introduces **no** new
serialization, digest, canonicalization, signing, or cryptographic path of its own.
It composes the existing integrity-chain components:

* the Sprint 57 :class:`ConstitutionPackageDigestor` recomputes the package digest
  (reusing the Sprint 56 canonical bytes it already owns),
* the recomputed digest is compared against the manifest's recorded digest metadata,
* the versioned package identity (``package_id`` / ``package_version``, RFC-0008
  §10) and the canonicalization policy are checked for consistency across the
  package, manifest, and signature, and
* the Sprint 62 :class:`ConstitutionPackageManifestSignatureVerifier` verifies the
  detached signature against the canonical manifest.

Integrity establishes **authenticity of binding**, never **trust** or **authority**.
An intact binding means the package content, its manifest, and its signature agree
and the signature verifies - it says **nothing** about whether the signer is
empowered, trusted, in-scope, or unrevoked. That is the separate job of later
authority (RFC-0007) and trust (RFC-0010) layers. **A fully intact package may still
be completely untrusted.** The verifier determines no signer trust or authority,
resolves no reference, reads no registry, inspects no constitution content, reads no
clock, and emits no allow/deny/authorize/admit surface.

**Three outcomes, never collapsed** (RFC-0008 integrity axis, representation only):

* ``verified`` - every check passed: identity is consistent, the recomputed digest
  matches the manifest, the canonicalization policy agrees, and the signature
  verifies.
* ``not_verified`` - a **determinate** integrity break: the identity disagrees, the
  recomputed digest does not match the manifest, the canonicalization policy
  disagrees, or the signature does not verify. The binding is genuinely broken.
* ``indeterminate`` - the binding **could not be determined**: the digest could not
  be recomputed, or the signature-verification machinery could not complete. This is
  never a statement that the binding is intact or broken.

Failure semantics follow the same two regimes the chain established:

* **API misuse** - an input that is not a ``ConstitutionPackage`` /
  ``ConstitutionPackageManifest`` / ``ConstitutionPackageManifestSignature``, or a
  missing/non-callable verification function - raises
  :class:`ConstitutionPackageIntegrityVerificationError`. No result is produced
  because no verification attempt is meaningful.
* **Every actual attempt returns a result**, reporting ``verified`` /
  ``not_verified`` / ``indeterminate`` with the per-axis ``digest_verified`` and
  ``signature_verified`` outcomes and, for the two non-``verified`` statuses, a
  structured ``error`` detail naming the cause. A failed digest recomputation or a
  failed verification machinery reports only the **exception type**, never a raw
  message, so no serializer or cryptographic detail can leak through the public API.

The verifier is algorithm-agnostic (RFC-0008 §22 defers algorithm semantics; the
caller's callable owns whatever algorithm the signature names) and mutates none of
the package, manifest, or signature. It holds no key material and no mutable state.

This is a private module. Consumers must import the verifier through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Any

from intentics.runtime._internal.constitution_package import ConstitutionPackage
from intentics.runtime._internal.constitution_package_digest import (
    ConstitutionPackageDigest,
    ConstitutionPackageDigestError,
    ConstitutionPackageDigestor,
)
from intentics.runtime._internal.constitution_package_manifest import (
    ConstitutionPackageManifest,
)
from intentics.runtime._internal.constitution_package_manifest_signature import (
    ConstitutionPackageManifestSignature,
)
from intentics.runtime._internal.constitution_package_manifest_verification import (
    ConstitutionPackageManifestSignatureVerifier,
)
from intentics.runtime._internal.result import RuntimeErrorDetail
from intentics.runtime._internal.validation import _require_non_empty_str

# Error codes raised as ConstitutionPackageIntegrityVerificationError (API misuse:
# no verification attempt is meaningful, so the call raises).
_CODE_INVALID_PACKAGE = "invalid_package"
_CODE_INVALID_MANIFEST = "invalid_manifest"
_CODE_INVALID_SIGNATURE = "invalid_signature"
_CODE_INVALID_VERIFIER = "invalid_verifier"

# Error codes carried on a result's error detail for a determinate integrity break
# (status ``not_verified``).
_CODE_IDENTITY_MISMATCH = "identity_mismatch"
_CODE_DIGEST_MISMATCH = "digest_mismatch"
_CODE_CANONICALIZATION_POLICY_MISMATCH = "canonicalization_policy_mismatch"
_CODE_SIGNATURE_NOT_VERIFIED = "signature_not_verified"

# Error codes carried on a result's error detail when the binding could not be
# determined (status ``indeterminate``).
_CODE_DIGEST_CALCULATION_FAILED = "digest_calculation_failed"
_CODE_SIGNATURE_VERIFICATION_FAILED = "signature_verification_failed"
_CODE_INTEGRITY_VERIFICATION_FAILED = "integrity_verification_failed"


class ConstitutionPackageIntegrityVerificationError(Exception):
    """A structured error raised when integrity verification cannot be *attempted*.

    Covers an invalid package input, an invalid manifest input, an invalid signature
    input, or a missing/non-callable verification function. Outcomes of an actual
    verification attempt (identity, digest, canonicalization-policy, or signature
    breaks, and indeterminate machinery failures) are reported on the result, not
    raised. The ``detail`` is a :class:`RuntimeErrorDetail`.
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


class ConstitutionPackageIntegrityStatus(Enum):
    """The three-valued integrity-verification outcome (RFC-0008), representation only.

    ``verified`` / ``not_verified`` are the determinate outcomes; ``indeterminate``
    means the binding could not be determined from the admitted material (never that
    it is intact or broken). This enum only *names* the outcome; nothing here
    performs a check, and the status is not trust, authority, or package validity.
    """

    VERIFIED = "verified"
    NOT_VERIFIED = "not_verified"
    INDETERMINATE = "indeterminate"


@dataclass(frozen=True, slots=True)
class ConstitutionPackageIntegrityVerificationResult:
    """The structured outcome of one integrity-verification attempt.

    It binds the versioned package identity (``package_id`` / ``package_version``,
    the RFC-0008 §10 identity anchored on the manifest), reports the composite
    ``status`` (:class:`ConstitutionPackageIntegrityStatus`), and carries the per-axis
    ``digest_verified`` and ``signature_verified`` outcomes (``True`` / ``False`` when
    determined, ``None`` when that axis was not reached). For a ``not_verified`` or
    ``indeterminate`` status it carries an ``error`` detail naming the cause; a
    ``verified`` status carries no error and requires both axes to be ``True``.

    This is an integrity-binding outcome only. It carries no trust decision, signer
    trust level, verifier authority claim, certificate/CRL result, package-validity
    verdict, decision, aggregate, or score. A ``verified`` status means only that the
    package, manifest, and signature form an intact binding - never that the package
    is trusted or authorized.
    """

    package_id: str
    package_version: str
    status: ConstitutionPackageIntegrityStatus
    digest_verified: bool | None = None
    signature_verified: bool | None = None
    error: RuntimeErrorDetail | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "package_id", _require_non_empty_str(self.package_id, "package_id")
        )
        object.__setattr__(
            self,
            "package_version",
            _require_non_empty_str(self.package_version, "package_version"),
        )
        if not isinstance(self.status, ConstitutionPackageIntegrityStatus):
            raise TypeError(
                "status must be a ConstitutionPackageIntegrityStatus, "
                f"got {type(self.status).__name__}"
            )
        for name in ("digest_verified", "signature_verified"):
            value = getattr(self, name)
            if value is not None and not isinstance(value, bool):
                raise TypeError(
                    f"{name} must be a bool or None, got {type(value).__name__}"
                )
        if self.error is not None and not isinstance(self.error, RuntimeErrorDetail):
            raise TypeError(
                f"error must be a RuntimeErrorDetail, got {type(self.error).__name__}"
            )
        # A verified binding carries no error and requires both axes to hold; every
        # non-verified status carries an honest failure/indeterminacy detail.
        if self.status is ConstitutionPackageIntegrityStatus.VERIFIED:
            if self.error is not None:
                raise ValueError("a verified result must not include an error detail")
            if self.digest_verified is not True or self.signature_verified is not True:
                raise ValueError(
                    "a verified result requires digest_verified and "
                    "signature_verified to both be True"
                )
        elif self.error is None:
            raise ValueError("a non-verified result must include an error detail")

    def to_dict(self) -> dict[str, Any]:
        return {
            "package_id": self.package_id,
            "package_version": self.package_version,
            "status": self.status.value,
            "digest_verified": self.digest_verified,
            "signature_verified": self.signature_verified,
            "error": None if self.error is None else self.error.to_dict(),
        }


class ConstitutionPackageIntegrityVerifier:
    """Verifies the integrity binding of a package, manifest, and signature.

    See the module docstring for scope and failure semantics. The verifier holds no
    key material and no mutable state; it is a pure orchestration object that reuses
    the Sprint 57 :class:`ConstitutionPackageDigestor` and the Sprint 62
    :class:`ConstitutionPackageManifestSignatureVerifier`, introducing no new digest,
    serialization, canonicalization, signing, or cryptographic path of its own.
    """

    def __init__(self) -> None:
        self._digestor = ConstitutionPackageDigestor()
        self._signature_verifier = ConstitutionPackageManifestSignatureVerifier()

    def verify(
        self,
        package: ConstitutionPackage,
        manifest: ConstitutionPackageManifest,
        signature: ConstitutionPackageManifestSignature,
        *,
        verification_function: (
            Callable[[bytes, ConstitutionPackageManifestSignature], bool] | None
        ) = None,
    ) -> ConstitutionPackageIntegrityVerificationResult:
        """Verify the integrity binding of ``package``, ``manifest``, ``signature``.

        The check succeeds only when the versioned package identity is consistent
        across all three objects, the digest recomputed from ``package`` matches the
        digest metadata recorded in ``manifest``, the canonicalization policy agrees,
        and ``signature`` verifies against the canonical manifest under
        ``verification_function``. The callable receives the Sprint 59 canonical
        manifest bytes and the signature object (public material only) and must
        return a ``bool``; any key it needs is resolved by the caller, outside the
        Runtime. None of the three inputs is modified.

        Returns:
            ConstitutionPackageIntegrityVerificationResult: the composite outcome
            (``verified`` / ``not_verified`` / ``indeterminate``) with per-axis
            digest and signature outcomes and, when not ``verified``, an error detail.

        Raises:
            ConstitutionPackageIntegrityVerificationError: for an invalid package,
                manifest, or signature input, or a missing verification callable.
        """
        if not isinstance(package, ConstitutionPackage):
            raise ConstitutionPackageIntegrityVerificationError(
                _CODE_INVALID_PACKAGE,
                f"package must be a ConstitutionPackage, got {type(package).__name__}",
            )
        if not isinstance(manifest, ConstitutionPackageManifest):
            raise ConstitutionPackageIntegrityVerificationError(
                _CODE_INVALID_MANIFEST,
                "manifest must be a ConstitutionPackageManifest, "
                f"got {type(manifest).__name__}",
            )
        if not isinstance(signature, ConstitutionPackageManifestSignature):
            raise ConstitutionPackageIntegrityVerificationError(
                _CODE_INVALID_SIGNATURE,
                "signature must be a ConstitutionPackageManifestSignature, "
                f"got {type(signature).__name__}",
            )
        if verification_function is None or not callable(verification_function):
            raise ConstitutionPackageIntegrityVerificationError(
                _CODE_INVALID_VERIFIER,
                "a verification_function callable (bytes, signature -> bool) "
                "is required",
            )

        # Versioned-identity consistency across package, manifest, and signature.
        identity_error = self._identity_mismatch(package, manifest, signature)
        if identity_error is not None:
            return self._result(
                manifest,
                ConstitutionPackageIntegrityStatus.NOT_VERIFIED,
                error=identity_error,
            )

        # Recompute the package digest from its canonical bytes (Sprint 57).
        try:
            recomputed = self._digestor.digest(package)
        except ConstitutionPackageDigestError as exc:
            return self._result(
                manifest,
                ConstitutionPackageIntegrityStatus.INDETERMINATE,
                error=RuntimeErrorDetail(
                    code=_CODE_DIGEST_CALCULATION_FAILED,
                    message="could not recompute the package digest: "
                    f"{type(exc).__name__}",
                    details={"cause": exc.code},
                ),
            )
        except Exception as exc:
            return self._result(
                manifest,
                ConstitutionPackageIntegrityStatus.INDETERMINATE,
                error=RuntimeErrorDetail(
                    code=_CODE_INTEGRITY_VERIFICATION_FAILED,
                    message=f"digest recomputation raised: {type(exc).__name__}",
                ),
            )

        # Canonicalization-policy consistency (recomputed digest, manifest, signature).
        policy_error = self._canonicalization_policy_mismatch(
            recomputed, manifest, signature
        )
        if policy_error is not None:
            return self._result(
                manifest,
                ConstitutionPackageIntegrityStatus.NOT_VERIFIED,
                error=policy_error,
            )

        # Compare the recomputed digest with the manifest's recorded digest metadata.
        digest_error = self._digest_mismatch(recomputed, manifest)
        if digest_error is not None:
            return self._result(
                manifest,
                ConstitutionPackageIntegrityStatus.NOT_VERIFIED,
                digest_verified=False,
                error=digest_error,
            )

        # Verify the detached manifest signature via the Sprint 62 verifier.
        try:
            signature_result = self._signature_verifier.verify(
                manifest,
                signature,
                verification_function=verification_function,
            )
        except Exception as exc:
            return self._result(
                manifest,
                ConstitutionPackageIntegrityStatus.INDETERMINATE,
                digest_verified=True,
                error=RuntimeErrorDetail(
                    code=_CODE_INTEGRITY_VERIFICATION_FAILED,
                    message=f"signature verification raised: {type(exc).__name__}",
                ),
            )

        if signature_result.error is not None:
            # The signature machinery could not complete cleanly: indeterminate.
            return self._result(
                manifest,
                ConstitutionPackageIntegrityStatus.INDETERMINATE,
                digest_verified=True,
                error=RuntimeErrorDetail(
                    code=_CODE_SIGNATURE_VERIFICATION_FAILED,
                    message="the manifest signature could not be verified",
                    details={"cause": signature_result.error.code},
                ),
            )
        if not signature_result.verified:
            # A clean cryptographic non-match: a determinate integrity break.
            return self._result(
                manifest,
                ConstitutionPackageIntegrityStatus.NOT_VERIFIED,
                digest_verified=True,
                signature_verified=False,
                error=RuntimeErrorDetail(
                    code=_CODE_SIGNATURE_NOT_VERIFIED,
                    message="the manifest signature did not verify",
                ),
            )

        # Every axis held: the integrity binding is intact.
        return self._result(
            manifest,
            ConstitutionPackageIntegrityStatus.VERIFIED,
            digest_verified=True,
            signature_verified=True,
        )

    @staticmethod
    def _identity_mismatch(
        package: ConstitutionPackage,
        manifest: ConstitutionPackageManifest,
        signature: ConstitutionPackageManifestSignature,
    ) -> RuntimeErrorDetail | None:
        """Return an error detail if the versioned identity is not consistent."""
        for field, values in (
            (
                "package_id",
                (package.package_id, manifest.package_id, signature.package_id),
            ),
            (
                "package_version",
                (
                    package.package_version,
                    manifest.package_version,
                    signature.package_version,
                ),
            ),
        ):
            reference = values[0]
            if any(value != reference for value in values[1:]):
                return RuntimeErrorDetail(
                    code=_CODE_IDENTITY_MISMATCH,
                    message=f"{field} is not consistent across the package, "
                    "manifest, and signature",
                    details={"field": field},
                )
        if manifest.manifest_id != signature.manifest_id:
            return RuntimeErrorDetail(
                code=_CODE_IDENTITY_MISMATCH,
                message="manifest_id does not match between the manifest and "
                "signature",
                details={"field": "manifest_id"},
            )
        return None

    @staticmethod
    def _canonicalization_policy_mismatch(
        recomputed: ConstitutionPackageDigest,
        manifest: ConstitutionPackageManifest,
        signature: ConstitutionPackageManifestSignature,
    ) -> RuntimeErrorDetail | None:
        """Return an error detail if the canonicalization policy is not consistent."""
        reference = recomputed.canonicalization
        for source, policy in (
            ("manifest", manifest.canonicalization),
            ("signature", signature.canonicalization),
        ):
            if policy != reference:
                return RuntimeErrorDetail(
                    code=_CODE_CANONICALIZATION_POLICY_MISMATCH,
                    message="canonicalization policy is not consistent across the "
                    "recomputed digest, manifest, and signature",
                    details={"source": source},
                )
        return None

    @staticmethod
    def _digest_mismatch(
        recomputed: ConstitutionPackageDigest,
        manifest: ConstitutionPackageManifest,
    ) -> RuntimeErrorDetail | None:
        """Return an error detail if the recomputed digest disagrees with the manifest.

        The digest object exposes ``algorithm`` / ``value`` while the manifest records
        them as ``digest_algorithm`` / ``digest_value``; the comparison maps across
        those names.
        """
        if recomputed.algorithm != manifest.digest_algorithm:
            return RuntimeErrorDetail(
                code=_CODE_DIGEST_MISMATCH,
                message="the recomputed digest algorithm does not match the manifest",
                details={"field": "digest_algorithm"},
            )
        if recomputed.value != manifest.digest_value:
            return RuntimeErrorDetail(
                code=_CODE_DIGEST_MISMATCH,
                message="the recomputed digest value does not match the manifest",
                details={"field": "digest_value"},
            )
        return None

    @staticmethod
    def _result(
        manifest: ConstitutionPackageManifest,
        status: ConstitutionPackageIntegrityStatus,
        *,
        digest_verified: bool | None = None,
        signature_verified: bool | None = None,
        error: RuntimeErrorDetail | None = None,
    ) -> ConstitutionPackageIntegrityVerificationResult:
        return ConstitutionPackageIntegrityVerificationResult(
            package_id=manifest.package_id,
            package_version=manifest.package_version,
            status=status,
            digest_verified=digest_verified,
            signature_verified=signature_verified,
            error=error,
        )
