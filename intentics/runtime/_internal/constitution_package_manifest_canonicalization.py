"""Private definition of canonical constitution-package-manifest serialization.

This module produces a **deterministic canonical form** of a
:class:`ConstitutionPackageManifest` (Sprint 58): the same manifest content always
serializes to exactly the same bytes. That canonical form is the stable payload
that future package signing and verifier modules will consume — a manifest is
signed by signing its canonical bytes. It is the RFC-0008 manifest-canonicalization
step of the same integrity chain Phase 1 established
(object -> canonical serialization -> digest -> manifest -> manifest
canonicalization -> signature -> verification), and the RFC-0008 analogue of the
Sprint 21 evaluation-manifest canonicalizer.

It is **only** that payload. Canonicalization is **not** a signature, **not**
proof, **not** attestation, **not** trust, **not** authority, and **not**
verification. It adds nothing to the manifest — no signature, signer, public key,
private key, digest recomputation, attestation, verifier result, decision,
aggregate verdict, package validity, summary, count, or score. It is a pure,
faithful re-encoding of what the manifest already holds, and it mutates nothing.

Canonical form. The output is **UTF-8 bytes of canonical JSON** built from the
manifest's own ``to_dict`` — the exact Phase 1 canonical-JSON policy (see
:class:`ConstitutionPackageCanonicalizer` and
:class:`EvaluationManifestCanonicalizer`, ``intentics-canonical-json/1``):

* **object keys are sorted** (recursively), so key insertion order never affects
  the bytes;
* **stable, compact separators** (``","`` / ``":"``) with no whitespace;
* **UTF-8** output (``ensure_ascii=False``), a faithful text encoding;
* **no NaN/Infinity** (``allow_nan=False``);
* **array order preserved** — the manifest has no arrays today, but the policy is
  stated for consistency, and nothing is silently reordered.

Every value a manifest serializes to is a flat string (``manifest_id`` /
``package_id`` / ``package_version`` / ``digest_algorithm`` / ``digest_value`` /
``canonicalization``), so there are no number-formatting ambiguities and no nested
containers. The manifest's own structural validation (Sprint 58) guarantees
serializable content; the unserializable path here is a defensive backstop that
fails clearly rather than raising a raw ``TypeError``.

Note on ``canonicalization``. The manifest carries a ``canonicalization`` field —
the policy id the *package digest* was computed against. That is preserved verbatim
as data; it is distinct from the canonical-JSON policy this module uses to encode
the *manifest itself* (they happen to share ``intentics-canonical-json/1``, but the
field is never re-derived here).

This is a private module. Consumers must import the canonicalizer through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import json
from collections.abc import Mapping

from intentics.runtime._internal.constitution_package_manifest import (
    ConstitutionPackageManifest,
)
from intentics.runtime._internal.result import RuntimeErrorDetail

# Error codes carried on a ConstitutionPackageManifestCanonicalizationError.detail.
# These match the established canonicalizer family (EvaluationManifestCanonicalizer /
# ConstitutionPackageCanonicalizer): invalid_* for a wrong-type input, unserializable_*
# for content that cannot be canonically serialized.
_CODE_INVALID_MANIFEST = "invalid_manifest"
_CODE_UNSERIALIZABLE = "unserializable_manifest"


class ConstitutionPackageManifestCanonicalizationError(Exception):
    """A structured error raised when a manifest cannot be canonicalized.

    This covers an input that is not a :class:`ConstitutionPackageManifest`, or a
    manifest whose content is not canonically serializable (an unsupported nested
    value). The ``detail`` is a :class:`RuntimeErrorDetail`.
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


class ConstitutionPackageManifestCanonicalizer:
    """Produces the deterministic canonical form of a constitution-package manifest.

    See the module docstring for the canonical-JSON policy. The canonicalizer holds
    no state; it is a pure function object that mutates nothing, reads no clock,
    recomputes no digest, resolves no reference, and consults no registry, network,
    or filesystem.
    """

    def canonicalize(self, manifest: ConstitutionPackageManifest) -> bytes:
        """Return the canonical UTF-8 JSON bytes of ``manifest``.

        The same manifest content always yields identical bytes. The manifest is
        left unmodified.

        Raises:
            ConstitutionPackageManifestCanonicalizationError: if ``manifest`` is not
                a :class:`ConstitutionPackageManifest`, or its content is not
                canonically serializable.
        """
        if not isinstance(manifest, ConstitutionPackageManifest):
            raise ConstitutionPackageManifestCanonicalizationError(
                _CODE_INVALID_MANIFEST,
                "manifest must be a ConstitutionPackageManifest, "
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
            raise ConstitutionPackageManifestCanonicalizationError(
                _CODE_UNSERIALIZABLE,
                f"manifest is not canonically serializable: {exc}",
            ) from None
        return text.encode("utf-8")
