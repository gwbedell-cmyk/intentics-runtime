"""Private definition of the evaluation-manifest signature object.

This module defines a **typed, immutable container** for a (future) cryptographic
signature over a canonical :class:`EvaluationRecordManifest` payload (Sprint 21).
It models signature *data* — which manifest was signed, under which
canonicalization policy, with which algorithm, and the resulting signature value,
plus optional signer/public-key **references** and provenance. It performs **no
cryptography**.

This is a data object, not an operation. It does **not**:

* generate a signature, verify a signature, or perform any cryptographic
  operation;
* validate whether the ``value`` is a *cryptographically correct* signature — it
  only checks that a value is structurally present;
* inspect, hold, or read the canonical manifest bytes the signature covers;
* generate, store, load, or manage keys.

It also holds **no** secret material: there is no private-key field and no raw
secret field. ``signer`` and ``public_key_reference`` are *references/identifiers*
only (e.g. a key id or locator), never key bytes and never a private key. And it
carries no verification result, attestation result, verifier result, decision,
aggregate verdict, summary, count, or score.

Timestamp. The object carries an operational ``created_at`` — when this signature
record was assembled — supplied by the caller and required to be timezone-aware.
It belongs to the signature record, not to any CRL verdict; the digested/described
record's pure CRL verdicts remain timestamp-free. The object embeds no clock.

A future signing module will *produce* one of these (computing ``value`` over the
canonical manifest bytes with a private key it holds elsewhere), and a future
verifier will *consume* one (recomputing the canonical bytes and checking ``value``
against a public key it resolves from ``public_key_reference``). Neither operation
lives here.

This is a private module. Consumers must import the signature object through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import datetime
from typing import Any

from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_str_mapping,
    _require_aware_datetime,
    _require_non_empty_str,
)


@dataclass(frozen=True, slots=True)
class EvaluationManifestSignature:
    """An immutable container for signature material over a canonical manifest.

    Fields:

    * ``signature_id`` — identifier of this signature record.
    * ``manifest_id`` — identifier of the manifest that was signed.
    * ``record_id`` / ``trace_id`` — the underlying record's identity.
    * ``canonicalization`` — the canonicalization-policy identifier of the payload
      that was signed (so a verifier reproduces the right bytes).
    * ``algorithm`` — the signature algorithm name (e.g. a JWS/COSE alg label).
    * ``value`` — the signature value, as an opaque non-empty string. Its
      *cryptographic* correctness is **not** checked here.
    * ``signer`` — optional signer identifier (a reference, not key material).
    * ``public_key_reference`` — optional reference/locator for the public key
      (a key id or URI, **never** key bytes and **never** a private key).
    * ``created_at`` — a timezone-aware timestamp for *the signature record*
      (operational metadata, not a CRL verdict time).
    * ``metadata`` — optional descriptive string-to-string metadata.

    It models signature data only: no private key, no secret material, no
    verification/attestation result, and no decision/aggregate surface.
    """

    signature_id: str
    manifest_id: str
    record_id: str
    trace_id: str
    canonicalization: str
    algorithm: str
    value: str
    created_at: datetime
    signer: str | None = None
    public_key_reference: str | None = None
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        for name in (
            "signature_id",
            "manifest_id",
            "record_id",
            "trace_id",
            "canonicalization",
            "algorithm",
            "value",
        ):
            object.__setattr__(
                self, name, _require_non_empty_str(getattr(self, name), name)
            )
        _require_aware_datetime(self.created_at, "created_at")
        if self.signer is not None:
            object.__setattr__(
                self, "signer", _require_non_empty_str(self.signer, "signer")
            )
        if self.public_key_reference is not None:
            object.__setattr__(
                self,
                "public_key_reference",
                _require_non_empty_str(
                    self.public_key_reference, "public_key_reference"
                ),
            )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "signature_id": self.signature_id,
            "manifest_id": self.manifest_id,
            "record_id": self.record_id,
            "trace_id": self.trace_id,
            "canonicalization": self.canonicalization,
            "algorithm": self.algorithm,
            "value": self.value,
            "signer": self.signer,
            "public_key_reference": self.public_key_reference,
            "created_at": self.created_at.isoformat(),
            "metadata": dict(self.metadata),
        }
