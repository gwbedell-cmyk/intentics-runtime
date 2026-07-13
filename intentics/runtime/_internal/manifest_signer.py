"""Private definition of the evaluation-manifest signer.

This module defines a controlled signing *operation*: it canonicalizes an
:class:`EvaluationRecordManifest` (Sprint 21), asks a **caller-supplied signing
callable** to sign those canonical bytes, and returns an
:class:`EvaluationManifestSignature` (Sprint 22) binding the resulting signature
value to the manifest/record/trace identity.

Key management is deliberately **out of scope**. The signer never generates,
stores, loads, rotates, or discovers keys, and never calls an external key
service. All key material stays with the caller: the caller passes a
``signing_function`` — a ``Callable[[bytes], str]`` that takes the canonical
payload and returns a signature value — that holds and uses the private key
entirely outside the Runtime. The Runtime orchestrates; it never sees a key.

Signing is **not** verification, **not** attestation, and **not** a constitutional
decision. The signer does not verify or attest the signature it produces, never
inspects the constitutional verdicts inside the record, and emits no
allow/deny/authorize/decision surface. It produces signature material over a
canonical payload and nothing more.

Policies:

* **Signature identifier** — caller-supplied when given, otherwise a ``uuid4``
  string is minted (the Runtime's operational-construction convention: the request
  builder, recorder, and manifest builder all mint identifiers/timestamps when
  omitted).
* **Signing interface** — callable-based, precisely to avoid taking on any
  key-management responsibility.
* **Signature value** — whatever the callable returns, treated as an opaque
  non-empty string (its encoding is the algorithm's concern). Its cryptographic
  correctness is not checked here.
* **Timestamp** — the signature record's operational ``created_at`` is
  caller-supplied, else ``now(UTC)``; it is not a CRL verdict time.

This is a private module. Consumers must import the signer through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Mapping
from datetime import datetime, timezone

from intentics.runtime._internal.manifest_canonicalization import (
    EvaluationManifestCanonicalizationError,
    EvaluationManifestCanonicalizer,
)
from intentics.runtime._internal.manifest_signature import EvaluationManifestSignature
from intentics.runtime._internal.record_manifest import EvaluationRecordManifest
from intentics.runtime._internal.result import RuntimeErrorDetail
from intentics.runtime._internal.validation import _EMPTY_STR_MAP

# Error codes carried on an EvaluationManifestSigningError.detail.
_CODE_INVALID_MANIFEST = "invalid_manifest"
_CODE_CANONICALIZATION_FAILED = "canonicalization_failed"
_CODE_MISSING_SIGNING_FUNCTION = "missing_signing_function"
_CODE_SIGNING_FAILED = "signing_failed"
_CODE_INVALID_SIGNATURE_VALUE = "invalid_signature_value"
_CODE_INVALID_SIGNATURE_FIELDS = "invalid_signature_fields"


class EvaluationManifestSigningError(Exception):
    """A structured error raised when a manifest cannot be signed.

    Covers an invalid manifest, a canonicalization failure, a missing signing
    callable, a signing-callable failure, an invalid returned signature value, or
    invalid signature fields (e.g. metadata). The ``detail`` is a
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


class EvaluationManifestSigner:
    """Signs a canonical manifest payload with a caller-supplied callable.

    See the module docstring for scope and policies. The signer holds no key
    material and no mutable state; it is a pure orchestration object.
    """

    def __init__(self) -> None:
        self._canonicalizer = EvaluationManifestCanonicalizer()

    def sign(
        self,
        manifest: EvaluationRecordManifest,
        *,
        algorithm: str,
        signing_function: Callable[[bytes], str] | None = None,
        signature_id: str | None = None,
        signer: str | None = None,
        public_key_reference: str | None = None,
        created_at: datetime | None = None,
        metadata: Mapping[str, str] | None = None,
    ) -> EvaluationManifestSignature:
        """Sign ``manifest``'s canonical form and return the signature object.

        ``signing_function`` receives the Sprint 21 canonical manifest bytes and
        must return the signature value as a non-empty string. The private key it
        uses stays entirely with the caller. ``signature_id`` and ``created_at``
        are minted here when omitted.

        Raises:
            EvaluationManifestSigningError: for an invalid manifest, a
                canonicalization failure, a missing/failing signing callable, an
                invalid returned value, or invalid signature fields.
        """
        if not isinstance(manifest, EvaluationRecordManifest):
            raise EvaluationManifestSigningError(
                _CODE_INVALID_MANIFEST,
                "manifest must be an EvaluationRecordManifest, "
                f"got {type(manifest).__name__}",
            )
        if signing_function is None or not callable(signing_function):
            raise EvaluationManifestSigningError(
                _CODE_MISSING_SIGNING_FUNCTION,
                "a signing_function callable (bytes -> str) is required",
            )

        try:
            canonical = self._canonicalizer.canonicalize(manifest)
        except EvaluationManifestCanonicalizationError as exc:
            raise EvaluationManifestSigningError(
                _CODE_CANONICALIZATION_FAILED,
                f"could not canonicalize manifest for signing: {exc}",
                details={"cause": exc.code},
            ) from exc

        try:
            value = signing_function(canonical)
        except Exception as exc:
            raise EvaluationManifestSigningError(
                _CODE_SIGNING_FAILED,
                f"signing_function raised: {exc}",
            ) from exc

        if not isinstance(value, str) or not value:
            raise EvaluationManifestSigningError(
                _CODE_INVALID_SIGNATURE_VALUE,
                "signing_function must return a non-empty str signature value",
            )

        resolved_id = signature_id if signature_id is not None else str(uuid.uuid4())
        resolved_created = (
            created_at if created_at is not None else datetime.now(timezone.utc)
        )
        try:
            return EvaluationManifestSignature(
                signature_id=resolved_id,
                manifest_id=manifest.manifest_id,
                record_id=manifest.record_id,
                trace_id=manifest.trace_id,
                canonicalization=manifest.canonicalization,
                algorithm=algorithm,
                value=value,
                created_at=resolved_created,
                signer=signer,
                public_key_reference=public_key_reference,
                metadata=metadata if metadata is not None else _EMPTY_STR_MAP,
            )
        except (ValueError, TypeError) as exc:
            raise EvaluationManifestSigningError(
                _CODE_INVALID_SIGNATURE_FIELDS,
                f"invalid signature fields: {exc}",
            ) from exc
