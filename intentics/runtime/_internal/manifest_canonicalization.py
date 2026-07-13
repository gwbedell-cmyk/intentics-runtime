"""Private definition of canonical evaluation-manifest serialization.

This module produces a **deterministic canonical form** of an
:class:`EvaluationRecordManifest` (Sprint 20): the same manifest content always
serializes to exactly the same bytes. That canonical form is the stable payload
that future signing and verifier modules will consume — a manifest is signed by
signing its canonical bytes.

It is **only** that payload. Canonicalization is **not** a signature, **not**
proof, **not** attestation, and **not** verification. It adds nothing to the
manifest — no signature, signer, public key, private key, attestation, verifier
result, decision, aggregate verdict, summary, count, or score. It is a pure,
faithful re-encoding of what the manifest already holds.

Canonical form. The output is **UTF-8 bytes of canonical JSON** built from the
manifest's own ``to_dict``, with the same policy as record canonicalization
(Sprint 18):

* **object keys are sorted** (recursively) — key insertion order never affects the
  bytes;
* **stable, compact separators** (``","`` / ``":"``) with no whitespace;
* **UTF-8** output (``ensure_ascii=False``);
* **no NaN/Infinity** (``allow_nan=False``);
* **array order preserved** — the manifest has no arrays today, but the policy is
  stated for consistency.

Every value a manifest serializes to is a string or a nested object of strings
(there are no floats or integers), so there are no number-formatting ambiguities.
The manifest's own structural validation (Sprint 20) guarantees serializable
content; the unserializable path here is a defensive backstop that fails clearly
rather than raising a raw ``TypeError``.

Timestamp / provenance discipline (unchanged). The manifest's operational
``created_at`` is preserved in the canonical form; nothing is added or removed.

This is a private module. Consumers must import the canonicalizer through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import json
from collections.abc import Mapping

from intentics.runtime._internal.record_manifest import EvaluationRecordManifest
from intentics.runtime._internal.result import RuntimeErrorDetail

# Error codes carried on an EvaluationManifestCanonicalizationError.detail.
_CODE_INVALID_MANIFEST = "invalid_manifest"
_CODE_UNSERIALIZABLE = "unserializable_manifest"


class EvaluationManifestCanonicalizationError(Exception):
    """A structured error raised when a manifest cannot be canonicalized.

    This covers an input that is not an :class:`EvaluationRecordManifest`, or a
    manifest whose content is not canonically serializable (an unserializable
    metadata value or unsupported nested value). The ``detail`` is a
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


class EvaluationManifestCanonicalizer:
    """Produces the deterministic canonical form of an evaluation manifest.

    See the module docstring for the canonical-JSON policy. The canonicalizer
    holds no state; it is a pure function object that mutates nothing.
    """

    def canonicalize(self, manifest: EvaluationRecordManifest) -> bytes:
        """Return the canonical UTF-8 JSON bytes of ``manifest``.

        The same manifest content always yields identical bytes. The manifest is
        left unmodified.

        Raises:
            EvaluationManifestCanonicalizationError: if ``manifest`` is not an
                :class:`EvaluationRecordManifest`, or its content is not
                canonically serializable.
        """
        if not isinstance(manifest, EvaluationRecordManifest):
            raise EvaluationManifestCanonicalizationError(
                _CODE_INVALID_MANIFEST,
                "manifest must be an EvaluationRecordManifest, "
                f"got {type(manifest).__name__}",
            )
        data = manifest.to_dict()
        try:
            text = json.dumps(
                data,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            )
        except (TypeError, ValueError) as exc:
            raise EvaluationManifestCanonicalizationError(
                _CODE_UNSERIALIZABLE,
                f"manifest is not canonically serializable: {exc}",
            ) from None
        return text.encode("utf-8")
