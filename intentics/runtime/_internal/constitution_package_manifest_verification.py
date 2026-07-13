"""Private definition of the constitution-package-manifest signature verifier.

This module defines a controlled verification *operation*: it checks that a
:class:`ConstitutionPackageManifestSignature` (Sprint 60) verifies against the
canonical form of a :class:`ConstitutionPackageManifest` (Sprints 58/59), using a
**caller-supplied verification callable**. It answers exactly one question — *does
this signature verify against this canonical manifest payload under the supplied
verification function?* — and returns a structured
:class:`ConstitutionPackageManifestSignatureVerificationResult`. It is the RFC-0008
§22 verification step of the same integrity chain Phase 1 established
(object -> canonical serialization -> digest -> manifest -> manifest canonicalization
-> signature -> verification), completing it, and the RFC-0008 analogue of the
Sprint 24 evaluation-manifest signature verifier.

Signature verification establishes **exactly one** fact: *the supplied signature
correctly matches the canonical manifest bytes under the caller's verification
function.* It is **not** trust, **not** authority, **not** issuer legitimacy, **not**
certificate/CRL validation, **not** package validity, and **not** a decision. The
verifier assigns the signer no trust level, claims no authority of its own, resolves
no reference, inspects no package contents, evaluates no constitution, and emits no
allow/deny/authorize/admit surface. **A correctly signed package may still be
completely untrusted.**

Key management is deliberately **out of scope**. The verifier never generates,
stores, loads, rotates, or discovers keys, and never calls an external key service.
All key material stays with the caller: the caller passes a ``verification_function``
— a ``Callable[[bytes, ConstitutionPackageManifestSignature], bool]`` — that resolves
whatever public key it needs (e.g. from the signature's ``public_key_reference``) and
checks the signature entirely outside the Runtime. The Runtime is cryptographically
implementation-agnostic and adds no cryptographic dependency.

Failure semantics:

* **API misuse** — an input that is not a ``ConstitutionPackageManifest`` / not a
  ``ConstitutionPackageManifestSignature``, or a missing verification callable —
  raises :class:`ConstitutionPackageManifestVerificationError` (a structured error).
  No result is produced because no verification attempt is meaningful.
* **Every actual attempt returns a result.** A binding mismatch (the signature's
  package/manifest identity or canonicalization policy disagrees with the manifest's)
  fails **before** the callable is invoked, yielding ``verified=False`` with a
  ``binding_mismatch`` error detail. A canonicalization failure yields
  ``verified=False`` with ``canonicalization_failed`` (callable not invoked). A
  callable that raises yields ``verified=False`` with ``verification_failed``
  (reporting only the exception type, never a raw message, so cryptographic detail
  cannot leak); one that returns a non-``bool`` yields ``verified=False`` with
  ``invalid_verification_result``. A callable returning ``False`` yields a clean
  ``verified=False`` with **no** error detail; returning ``True`` yields
  ``verified=True``.

The verifier does not filter by algorithm: it is algorithm-agnostic, and the supplied
callable is responsible for whatever algorithm the signature names (RFC-0008 §22
defers algorithm semantics). It mutates neither the manifest nor the signature.

This is a private module. Consumers must import the verifier through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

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
from intentics.runtime._internal.validation import _require_non_empty_str

# Error codes raised as ConstitutionPackageManifestVerificationError (API misuse).
_CODE_INVALID_MANIFEST = "invalid_manifest"
_CODE_INVALID_SIGNATURE = "invalid_signature"
_CODE_MISSING_VERIFICATION_FUNCTION = "missing_verification_function"

# Error codes carried on a result's error detail (a verification attempt that could
# not complete cleanly).
_CODE_BINDING_MISMATCH = "binding_mismatch"
_CODE_CANONICALIZATION_FAILED = "canonicalization_failed"
_CODE_VERIFICATION_FAILED = "verification_failed"
_CODE_INVALID_VERIFICATION_RESULT = "invalid_verification_result"


class ConstitutionPackageManifestVerificationError(Exception):
    """A structured error raised when verification cannot be *attempted*.

    Covers an invalid manifest input, an invalid signature input, or a missing
    verification callable. Outcomes of an actual verification attempt (binding
    mismatch, canonicalization failure, callable failure, or a false signature) are
    reported on the result, not raised. The ``detail`` is a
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
class ConstitutionPackageManifestSignatureVerificationResult:
    """The structured outcome of one signature-verification attempt.

    It binds the signature/package/manifest identity and the signature algorithm,
    reports ``verified`` (true/false), and carries an ``error`` detail when the
    attempt could not complete cleanly (binding mismatch, canonicalization failure,
    callable failure, or a non-``bool`` callable return). A clean cryptographic
    ``False`` has ``verified=False`` and **no** error.

    This is a verification outcome only. It carries no trust decision, signer trust
    level, verifier authority claim, certificate/CRL result, package-validity
    verdict, decision, aggregate, score, or allow/deny/authorize/admit field. A
    ``verified=True`` result means only that the signature matched the canonical
    bytes — never that the package is trusted or authorized.
    """

    signature_id: str
    package_id: str
    package_version: str
    manifest_id: str
    algorithm: str
    verified: bool
    error: RuntimeErrorDetail | None = None

    def __post_init__(self) -> None:
        for name in (
            "signature_id",
            "package_id",
            "package_version",
            "manifest_id",
            "algorithm",
        ):
            object.__setattr__(
                self, name, _require_non_empty_str(getattr(self, name), name)
            )
        if not isinstance(self.verified, bool):
            raise TypeError(
                f"verified must be a bool, got {type(self.verified).__name__}"
            )
        if self.error is not None and not isinstance(self.error, RuntimeErrorDetail):
            raise TypeError(
                f"error must be a RuntimeErrorDetail, got {type(self.error).__name__}"
            )
        # A verified signature cannot also carry a failure detail.
        if self.verified and self.error is not None:
            raise ValueError("a verified result must not include an error detail")

    def to_dict(self) -> dict[str, Any]:
        return {
            "signature_id": self.signature_id,
            "package_id": self.package_id,
            "package_version": self.package_version,
            "manifest_id": self.manifest_id,
            "algorithm": self.algorithm,
            "verified": self.verified,
            "error": None if self.error is None else self.error.to_dict(),
        }


class ConstitutionPackageManifestSignatureVerifier:
    """Verifies a package signature against a canonical manifest via a callable.

    See the module docstring for scope and failure semantics. The verifier holds no
    key material and no mutable state; it is a pure orchestration object that reuses
    the Sprint 59 :class:`ConstitutionPackageManifestCanonicalizer` for the canonical
    bytes.
    """

    def __init__(self) -> None:
        self._canonicalizer = ConstitutionPackageManifestCanonicalizer()

    def verify(
        self,
        manifest: ConstitutionPackageManifest,
        signature: ConstitutionPackageManifestSignature,
        *,
        verification_function: (
            Callable[[bytes, ConstitutionPackageManifestSignature], bool] | None
        ) = None,
    ) -> ConstitutionPackageManifestSignatureVerificationResult:
        """Verify ``signature`` against ``manifest``'s canonical form.

        ``verification_function`` receives the Sprint 59 canonical manifest bytes and
        the signature object (which holds only public material) and must return a
        ``bool``. Any public key it needs is resolved by the caller, outside the
        Runtime. Neither the manifest nor the signature is modified.

        Returns:
            ConstitutionPackageManifestSignatureVerificationResult: the outcome of
            the attempt (``verified`` true/false, with an ``error`` detail when the
            attempt could not complete cleanly).

        Raises:
            ConstitutionPackageManifestVerificationError: for an invalid manifest
                input, an invalid signature input, or a missing verification callable.
        """
        if not isinstance(manifest, ConstitutionPackageManifest):
            raise ConstitutionPackageManifestVerificationError(
                _CODE_INVALID_MANIFEST,
                "manifest must be a ConstitutionPackageManifest, "
                f"got {type(manifest).__name__}",
            )
        if not isinstance(signature, ConstitutionPackageManifestSignature):
            raise ConstitutionPackageManifestVerificationError(
                _CODE_INVALID_SIGNATURE,
                "signature must be a ConstitutionPackageManifestSignature, "
                f"got {type(signature).__name__}",
            )
        if verification_function is None or not callable(verification_function):
            raise ConstitutionPackageManifestVerificationError(
                _CODE_MISSING_VERIFICATION_FUNCTION,
                "a verification_function callable (bytes, signature -> bool) "
                "is required",
            )

        # Structural binding precheck — before any cryptographic verification.
        mismatch = self._binding_mismatch(manifest, signature)
        if mismatch is not None:
            return self._result(signature, verified=False, error=mismatch)

        try:
            canonical = self._canonicalizer.canonicalize(manifest)
        except ConstitutionPackageManifestCanonicalizationError as exc:
            return self._result(
                signature,
                verified=False,
                error=RuntimeErrorDetail(
                    code=_CODE_CANONICALIZATION_FAILED,
                    message=f"could not canonicalize manifest for verification: {exc}",
                    details={"cause": exc.code},
                ),
            )

        try:
            outcome = verification_function(canonical, signature)
        except Exception as exc:
            return self._result(
                signature,
                verified=False,
                error=RuntimeErrorDetail(
                    code=_CODE_VERIFICATION_FAILED,
                    message=f"verification_function raised: {type(exc).__name__}",
                ),
            )

        if not isinstance(outcome, bool):
            return self._result(
                signature,
                verified=False,
                error=RuntimeErrorDetail(
                    code=_CODE_INVALID_VERIFICATION_RESULT,
                    message="verification_function must return a bool, "
                    f"got {type(outcome).__name__}",
                ),
            )

        return self._result(signature, verified=outcome, error=None)

    @staticmethod
    def _binding_mismatch(
        manifest: ConstitutionPackageManifest,
        signature: ConstitutionPackageManifestSignature,
    ) -> RuntimeErrorDetail | None:
        """Return an error detail if the signature does not bind to the manifest."""
        for field, sig_value, man_value in (
            ("package_id", signature.package_id, manifest.package_id),
            ("package_version", signature.package_version, manifest.package_version),
            ("manifest_id", signature.manifest_id, manifest.manifest_id),
            ("canonicalization", signature.canonicalization, manifest.canonicalization),
        ):
            if sig_value != man_value:
                return RuntimeErrorDetail(
                    code=_CODE_BINDING_MISMATCH,
                    message=(
                        f"signature {field} does not match manifest {field}: "
                        f"{sig_value!r} != {man_value!r}"
                    ),
                    details={"field": field},
                )
        return None

    @staticmethod
    def _result(
        signature: ConstitutionPackageManifestSignature,
        *,
        verified: bool,
        error: RuntimeErrorDetail | None,
    ) -> ConstitutionPackageManifestSignatureVerificationResult:
        return ConstitutionPackageManifestSignatureVerificationResult(
            signature_id=signature.signature_id,
            package_id=signature.package_id,
            package_version=signature.package_version,
            manifest_id=signature.manifest_id,
            algorithm=signature.algorithm,
            verified=verified,
            error=error,
        )
