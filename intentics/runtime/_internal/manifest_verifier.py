"""Private definition of the evaluation-manifest signature verifier.

This module defines a controlled verification *operation*: it checks that an
:class:`EvaluationManifestSignature` (Sprint 22) verifies against the canonical
form of an :class:`EvaluationRecordManifest` (Sprint 21), using a
**caller-supplied verification callable**. It answers exactly one question — *does
this signature verify against this canonical manifest payload under the supplied
verification function?* — and returns a structured
:class:`EvaluationManifestSignatureVerificationResult`.

Signature verification is **not** attestation, **not** trust, **not**
constitutional legitimacy, and **not** a decision. The verifier does not vouch for
what a record means, assign a signer any trust level, claim any authority of its
own, read the constitutional verdicts inside the record, or evaluate any rule or
constitution. It emits no allow/deny/authorize/decision surface.

Key management is deliberately **out of scope**. The verifier never generates,
stores, loads, rotates, or discovers keys, and never calls an external key
service. All key material stays with the caller: the caller passes a
``verification_function`` — a ``Callable[[bytes, EvaluationManifestSignature],
bool]`` — that resolves whatever public key it needs (e.g. from the signature's
``public_key_reference``) and checks the signature entirely outside the Runtime.

Failure semantics (see the module's documentation page for the rationale):

* **API misuse** — an input that is not an ``EvaluationRecordManifest`` / not an
  ``EvaluationManifestSignature``, or a missing verification callable — raises
  :class:`EvaluationManifestVerificationError` (a structured error). No result is
  produced because no verification attempt is meaningful.
* **Every actual attempt returns a result.** A binding mismatch (identity/policy
  fields disagree) fails **before** the callable is invoked, yielding
  ``verified=False`` with a ``binding_mismatch`` error detail. A canonicalization
  failure yields ``verified=False`` with ``canonicalization_failed`` (callable not
  invoked). A callable that raises yields ``verified=False`` with
  ``verification_failed``; one that returns a non-``bool`` yields ``verified=False``
  with ``invalid_verification_result``. A callable returning ``False`` yields a
  clean ``verified=False`` with **no** error detail; returning ``True`` yields
  ``verified=True``.

The verifier does not filter by algorithm: it is algorithm-agnostic, and the
supplied callable is responsible for whatever algorithm the signature names.

This is a private module. Consumers must import the verifier through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from intentics.runtime._internal.manifest_canonicalization import (
    EvaluationManifestCanonicalizationError,
    EvaluationManifestCanonicalizer,
)
from intentics.runtime._internal.manifest_signature import EvaluationManifestSignature
from intentics.runtime._internal.record_manifest import EvaluationRecordManifest
from intentics.runtime._internal.result import RuntimeErrorDetail
from intentics.runtime._internal.validation import _require_non_empty_str

# Error codes raised as EvaluationManifestVerificationError (API misuse).
_CODE_INVALID_MANIFEST = "invalid_manifest"
_CODE_INVALID_SIGNATURE = "invalid_signature"
_CODE_MISSING_VERIFICATION_FUNCTION = "missing_verification_function"

# Error codes carried on a result's error detail (a verification attempt that
# could not complete cleanly).
_CODE_BINDING_MISMATCH = "binding_mismatch"
_CODE_CANONICALIZATION_FAILED = "canonicalization_failed"
_CODE_VERIFICATION_FAILED = "verification_failed"
_CODE_INVALID_VERIFICATION_RESULT = "invalid_verification_result"


class EvaluationManifestVerificationError(Exception):
    """A structured error raised when verification cannot be *attempted*.

    Covers an invalid manifest input, an invalid signature input, or a missing
    verification callable. Outcomes of an actual verification attempt (binding
    mismatch, canonicalization failure, callable failure, or a false signature)
    are reported on the result, not raised. The ``detail`` is a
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
class EvaluationManifestSignatureVerificationResult:
    """The structured outcome of one signature-verification attempt.

    It binds the signature/manifest/record/trace identity and the signature
    algorithm, reports ``verified`` (true/false), and carries an ``error`` detail
    when the attempt could not complete cleanly (binding mismatch, canonicalization
    failure, callable failure, or a non-``bool`` callable return). A clean
    cryptographic ``False`` has ``verified=False`` and **no** error.

    This is a verification outcome only. It carries no attestation result, trust
    decision, signer trust level, verifier authority claim, constitutional
    decision, aggregate verdict, summary count, score, or
    allow/deny/authorize/compliant/legitimacy/enforce/escalate field.
    """

    signature_id: str
    manifest_id: str
    record_id: str
    trace_id: str
    algorithm: str
    verified: bool
    error: RuntimeErrorDetail | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "signature_id",
            _require_non_empty_str(self.signature_id, "signature_id"),
        )
        object.__setattr__(
            self, "manifest_id", _require_non_empty_str(self.manifest_id, "manifest_id")
        )
        object.__setattr__(
            self, "record_id", _require_non_empty_str(self.record_id, "record_id")
        )
        object.__setattr__(
            self, "trace_id", _require_non_empty_str(self.trace_id, "trace_id")
        )
        object.__setattr__(
            self, "algorithm", _require_non_empty_str(self.algorithm, "algorithm")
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
            "manifest_id": self.manifest_id,
            "record_id": self.record_id,
            "trace_id": self.trace_id,
            "algorithm": self.algorithm,
            "verified": self.verified,
            "error": None if self.error is None else self.error.to_dict(),
        }


class EvaluationManifestSignatureVerifier:
    """Verifies a signature against a canonical manifest via a caller callable.

    See the module docstring for scope and failure semantics. The verifier holds
    no key material and no mutable state; it is a pure orchestration object.
    """

    def __init__(self) -> None:
        self._canonicalizer = EvaluationManifestCanonicalizer()

    def verify(
        self,
        manifest: EvaluationRecordManifest,
        signature: EvaluationManifestSignature,
        *,
        verification_function: (
            Callable[[bytes, EvaluationManifestSignature], bool] | None
        ) = None,
    ) -> EvaluationManifestSignatureVerificationResult:
        """Verify ``signature`` against ``manifest``'s canonical form.

        ``verification_function`` receives the Sprint 21 canonical manifest bytes
        and the signature object (which holds only public material) and must return
        a ``bool``. Any public key it needs is resolved by the caller, outside the
        Runtime.

        Returns:
            EvaluationManifestSignatureVerificationResult: the outcome of the
            attempt (``verified`` true/false, with an ``error`` detail when the
            attempt could not complete cleanly).

        Raises:
            EvaluationManifestVerificationError: for an invalid manifest input, an
                invalid signature input, or a missing verification callable.
        """
        if not isinstance(manifest, EvaluationRecordManifest):
            raise EvaluationManifestVerificationError(
                _CODE_INVALID_MANIFEST,
                "manifest must be an EvaluationRecordManifest, "
                f"got {type(manifest).__name__}",
            )
        if not isinstance(signature, EvaluationManifestSignature):
            raise EvaluationManifestVerificationError(
                _CODE_INVALID_SIGNATURE,
                "signature must be an EvaluationManifestSignature, "
                f"got {type(signature).__name__}",
            )
        if verification_function is None or not callable(verification_function):
            raise EvaluationManifestVerificationError(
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
        except EvaluationManifestCanonicalizationError as exc:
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
                    message=f"verification_function raised: {exc}",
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
        manifest: EvaluationRecordManifest, signature: EvaluationManifestSignature
    ) -> RuntimeErrorDetail | None:
        """Return an error detail if the signature does not bind to the manifest."""
        for field, sig_value, man_value in (
            ("manifest_id", signature.manifest_id, manifest.manifest_id),
            ("record_id", signature.record_id, manifest.record_id),
            ("trace_id", signature.trace_id, manifest.trace_id),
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
        signature: EvaluationManifestSignature,
        *,
        verified: bool,
        error: RuntimeErrorDetail | None,
    ) -> EvaluationManifestSignatureVerificationResult:
        return EvaluationManifestSignatureVerificationResult(
            signature_id=signature.signature_id,
            manifest_id=signature.manifest_id,
            record_id=signature.record_id,
            trace_id=signature.trace_id,
            algorithm=signature.algorithm,
            verified=verified,
            error=error,
        )
