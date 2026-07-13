"""Private definition of the constitution-package-manifest signature object.

This module defines a **typed, immutable container** for a (future) cryptographic
signature over a canonical :class:`ConstitutionPackageManifest` payload (Sprints
58/59). It models signature *data* — which package revision's manifest was signed,
under which canonicalization policy, with which algorithm, and the resulting
signature value, plus optional signer / public-key **references**. It performs **no
cryptography**. It is the RFC-0008 §22 signature-object step of the same integrity
chain Phase 1 established (object -> canonical serialization -> digest -> manifest ->
manifest canonicalization -> signature -> verification), and the RFC-0008 analogue of
the Sprint 22 evaluation-manifest signature object.

This is a data object, not an operation. It does **not**:

* generate a signature, verify a signature, or perform any cryptographic operation;
* validate whether ``value`` is a *cryptographically correct* signature — it only
  checks that a value is structurally present (non-empty);
* inspect, hold, or read the canonical manifest bytes the signature covers;
* generate, store, load, resolve, or manage keys.

It also holds **no** secret material: there is no private-key field and no raw secret
field. ``signer`` and ``public_key_reference`` are *references/identifiers* only (a
key id or locator), never key bytes and never a private key. And it carries no
verification result, trust result, authority status, certificate/trust chain,
decision, aggregate verdict, summary, count, or score. A structurally well-formed
signature object is **not** a claim that the signature is valid.

Algorithm and value are opaque (RFC-0008 §22). RFC-0008 §22 explicitly **defers** the
signed payload, the binding canonicalization policy, and the signature algorithm to a
later package-manifest / package-canonicalization RFC. Accordingly — and consistent
with the existing :class:`EvaluationManifestSignature` and
:class:`AttestationSignatureReference` — ``algorithm`` is a **required non-empty
opaque label** (no closed vocabulary; an unknown algorithm is *not* rejected) and
``value`` is a **required non-empty opaque string** (no encoding is enforced; a later
verifier interprets it). This module introduces no supported-algorithm vocabulary and
no cryptographic policy the RFC has deferred.

Package-specific shape. Following the RFC-0008 pattern used since Sprint 57, this
object names a package revision ``(package_id, package_version)`` (RFC-0008 §10) — not
a record/trace id — and is **clock-free** (no ``created_at``; RFC-0008 §35/§36 embed no
clock), keeping it deterministic. It carries no free-form metadata map.

A future package-signing module will *produce* one of these (computing ``value`` over
the canonical manifest bytes with a private key it holds elsewhere), and a future
verifier will *consume* one (recomputing the canonical bytes and checking ``value``
against a public key it resolves from ``public_key_reference``). Neither operation
lives here.

This is a private module. Consumers must import the signature object through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from intentics.runtime._internal.validation import _require_non_empty_str


@dataclass(frozen=True, slots=True)
class ConstitutionPackageManifestSignature:
    """An immutable container for signature material over a canonical package manifest.

    Fields:

    * ``signature_id`` — identifier of this signature record.
    * ``package_id`` / ``package_version`` — the signed package revision identity
      (RFC-0008 §10).
    * ``manifest_id`` — identifier of the manifest that was signed.
    * ``canonicalization`` — the canonicalization-policy identifier of the payload
      that was signed, so a verifier reproduces the right bytes.
    * ``algorithm`` — the signature algorithm name, an opaque non-empty label (no
      closed vocabulary; RFC-0008 §22 defers algorithm semantics).
    * ``value`` — the signature value, an opaque non-empty string. Its
      *cryptographic* correctness and encoding are **not** checked here.
    * ``signer`` — optional signer identifier (a reference, not key material).
    * ``public_key_reference`` — optional reference/locator for the public key (a key
      id or URI, **never** key bytes and **never** a private key).

    It models signature data only: no private key, no secret material, no timestamp,
    no verification/trust/authority result, and no decision/aggregate surface. A
    well-formed object is not a claim that the signature is valid.
    """

    signature_id: str
    package_id: str
    package_version: str
    manifest_id: str
    canonicalization: str
    algorithm: str
    value: str
    signer: str | None = None
    public_key_reference: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "signature_id",
            "package_id",
            "package_version",
            "manifest_id",
            "canonicalization",
            "algorithm",
            "value",
        ):
            object.__setattr__(
                self, name, _require_non_empty_str(getattr(self, name), name)
            )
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

    def to_dict(self) -> dict[str, Any]:
        return {
            "signature_id": self.signature_id,
            "package_id": self.package_id,
            "package_version": self.package_version,
            "manifest_id": self.manifest_id,
            "canonicalization": self.canonicalization,
            "algorithm": self.algorithm,
            "value": self.value,
            "signer": self.signer,
            "public_key_reference": self.public_key_reference,
        }
