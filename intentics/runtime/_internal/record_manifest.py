"""Private definition of the evaluation-record manifest.

This module defines a **typed, immutable manifest** describing the digest
provenance of a :class:`ConstitutionalEvaluationRecord`: which record was
digested, which canonicalization policy produced the bytes, which algorithm was
used, and what digest value resulted. It is a portable *description* — a small
self-contained object a caller can serialize, store, or transmit alongside a
record.

A manifest is **only** a description. It is **not** proof, **not** a signature,
**not** attestation, and **not** verification. It carries no signature, signer,
public key, private key, attestation, verifier result, decision, aggregate
verdict, summary, count, or score. It asserts nothing about whether the record is
authentic, authorized, untampered, or legitimate — only *what* was digested and
*how*.

Construction. The manifest is a plain frozen value object (so it can be built
directly, e.g. when deserializing). The :class:`EvaluationRecordManifestBuilder`
is the controlled path that builds one from an :class:`EvaluationRecordDigest`:
it derives the record identity, algorithm, digest value, and canonicalization
policy from the digest, so a built manifest is consistent with its digest by
construction. If a caller additionally *asserts* any of those identity fields, the
builder **reconciles** them against the digest and fails clearly on a mismatch.

Timestamp. The manifest carries an operational ``created_at`` — when this manifest
was assembled — supplied by the caller (or minted by the builder). It belongs to
the manifest, not to any CRL verdict; the digested record's pure CRL verdicts
remain timestamp-free.

This is a private module. Consumers must import the manifest through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import datetime, timezone
from typing import Any

from intentics import __version__
from intentics.runtime._internal.record_digest import EvaluationRecordDigest
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_str_mapping,
    _require_aware_datetime,
    _require_non_empty_str,
)


@dataclass(frozen=True, slots=True)
class EvaluationRecordManifest:
    """An immutable description of an evaluation record's digest provenance.

    Fields:

    * ``manifest_id`` — identifier of this manifest.
    * ``record_id`` / ``trace_id`` — the digested record's identity.
    * ``digest_algorithm`` / ``digest_value`` — the digest (algorithm name and its
      lowercase-hex value).
    * ``canonicalization`` — the canonicalization-policy identifier the digest was
      computed against.
    * ``runtime_version`` — the Runtime version that produced the manifest.
    * ``created_at`` — a timezone-aware timestamp for *the manifest* (operational
      metadata, not a CRL verdict time).
    * ``metadata`` — optional descriptive string-to-string metadata.

    It is a description only: no signature, signer, key, attestation, verifier
    result, or any decision/aggregate surface.
    """

    manifest_id: str
    record_id: str
    trace_id: str
    digest_algorithm: str
    digest_value: str
    canonicalization: str
    runtime_version: str
    created_at: datetime
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        for name in (
            "manifest_id",
            "record_id",
            "trace_id",
            "digest_algorithm",
            "digest_value",
            "canonicalization",
            "runtime_version",
        ):
            object.__setattr__(
                self, name, _require_non_empty_str(getattr(self, name), name)
            )
        # The digest value is a lowercase hex fingerprint.
        if any(ch not in "0123456789abcdef" for ch in self.digest_value):
            raise ValueError("digest_value must be a lowercase hex string")
        _require_aware_datetime(self.created_at, "created_at")
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "manifest_id": self.manifest_id,
            "record_id": self.record_id,
            "trace_id": self.trace_id,
            "digest_algorithm": self.digest_algorithm,
            "digest_value": self.digest_value,
            "canonicalization": self.canonicalization,
            "runtime_version": self.runtime_version,
            "created_at": self.created_at.isoformat(),
            "metadata": dict(self.metadata),
        }


class EvaluationRecordManifestBuilder:
    """Builds an :class:`EvaluationRecordManifest` from a digest.

    The controlled construction path: it derives the record identity, algorithm,
    digest value, and canonicalization policy from the digest, so a built manifest
    is consistent with its digest by construction. It describes; it does not sign,
    attest, verify, persist, or decide.
    """

    def build(
        self,
        digest: EvaluationRecordDigest,
        *,
        manifest_id: str,
        record_id: str | None = None,
        trace_id: str | None = None,
        digest_algorithm: str | None = None,
        digest_value: str | None = None,
        created_at: datetime | None = None,
        runtime_version: str | None = None,
        metadata: Mapping[str, str] | None = None,
    ) -> EvaluationRecordManifest:
        """Build a manifest describing ``digest``.

        The record identity, algorithm, digest value, and canonicalization policy
        are taken from ``digest``. If any of ``record_id`` / ``trace_id`` /
        ``digest_algorithm`` / ``digest_value`` is also supplied, it is reconciled
        against the digest and a mismatch fails clearly.

        Raises:
            TypeError: if ``digest`` is not an :class:`EvaluationRecordDigest`.
            ValueError: on a digest/manifest consistency mismatch, or an invalid
                field.
        """
        if not isinstance(digest, EvaluationRecordDigest):
            raise TypeError(
                f"digest must be an EvaluationRecordDigest, got {type(digest).__name__}"
            )
        return EvaluationRecordManifest(
            manifest_id=manifest_id,
            record_id=self._reconcile("record_id", record_id, digest.record_id),
            trace_id=self._reconcile("trace_id", trace_id, digest.trace_id),
            digest_algorithm=self._reconcile(
                "digest_algorithm", digest_algorithm, digest.algorithm
            ),
            digest_value=self._reconcile("digest_value", digest_value, digest.value),
            canonicalization=digest.canonicalization,
            runtime_version=(
                runtime_version if runtime_version is not None else __version__
            ),
            created_at=(
                created_at if created_at is not None else datetime.now(timezone.utc)
            ),
            metadata=metadata if metadata is not None else _EMPTY_STR_MAP,
        )

    @staticmethod
    def _reconcile(name: str, provided: str | None, from_digest: str) -> str:
        """Return ``from_digest``, or ``provided`` if it matches; else fail."""
        if provided is None:
            return from_digest
        if provided != from_digest:
            raise ValueError(
                f"manifest {name} {provided!r} does not match digest "
                f"{name} {from_digest!r}"
            )
        return provided
