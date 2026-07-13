# The Constitution Package Manifest Signature Object

Sprint 60 adds a **typed, immutable container** for a (future) detached
cryptographic signature over a canonical `ConstitutionPackageManifest` (Sprints
58/59). It models signature **data** — which package revision's manifest was signed,
under which canonicalization policy, with which algorithm, and the resulting
signature value, plus optional signer / public-key **references**. It performs **no
cryptography**. It is the RFC-0008 §22 signature-object step of the integrity chain
(object → canonical serialization → digest → manifest → manifest canonicalization →
**signature** → verification) and the RFC-0008 analogue of the Sprint 22
[evaluation-manifest signature object](evaluation-manifest-signature.md).

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `ConstitutionPackageManifestSignature` | immutable container for detached signature material over a canonical package manifest |

The object carries exactly:

| Field | Meaning |
|---|---|
| `signature_id` | this signature record's identifier |
| `package_id` | the signed package's id (RFC-0008 §10) |
| `package_version` | the signed package's revision (RFC-0008 §10) |
| `manifest_id` | the manifest that was signed |
| `canonicalization` | the canonicalization-policy id of the signed payload, so a verifier reproduces the right bytes |
| `algorithm` | the signature algorithm — an **opaque non-empty label** |
| `value` | the signature value — an **opaque non-empty string** |
| `signer` | *(optional)* signer identifier — a reference, never key material |
| `public_key_reference` | *(optional)* public-key locator — a key id/URI, never key bytes |

`to_dict()` serializes all nine fields (absent optionals as `null`).

## Opaque algorithm and value (RFC-0008 §22 deferral)

**RFC-0008 §22 explicitly defers** the signed payload, the binding canonicalization
policy, and the signature algorithm to "a later package-manifest /
package-canonicalization RFC," and treats package signatures as detached and opaque
("a signature reference is authenticity metadata, not authority"). Accordingly — and
consistent with the existing `EvaluationManifestSignature` and
`AttestationSignatureReference`, which already treat `algorithm` as an opaque label —
this object:

- requires a **non-empty** `algorithm`, but imposes **no closed vocabulary**; an
  unknown algorithm label is **not** rejected;
- requires a **non-empty** `value`, but enforces **no encoding** (no base64/hex
  check) and performs **no** cryptographic validation.

This sprint therefore introduces **no** `_SUPPORTED_SIGNATURE_ALGORITHMS` set and
**no** signature-value encoding — those remain deferred to a later RFC and sprint, by
CTO ruling. Rejecting an unknown-but-well-formed algorithm, or validating the
cryptographic shape of the value, would invent policy the RFC has deliberately
deferred.

## Package-specific shape

Following the RFC-0008 pattern established since Sprint 57, and unlike the Phase 1
`EvaluationManifestSignature`, this object:

- names a package revision `(package_id, package_version)` (RFC-0008 §10) — **no**
  `record_id` / `trace_id`;
- is **clock-free** — **no** `created_at` (RFC-0008 §35/§36 embed no clock), keeping
  equality and any future serialization deterministic;
- carries **no** free-form metadata map.

## Validation

The object is a frozen dataclass and validates its own fields in `__post_init__`
with plain `TypeError` / `ValueError` — the established value-object convention
(matching `ConstitutionPackageDigest`, `ConstitutionPackageManifest`,
`EvaluationManifestSignature`), reusing the shared `_require_non_empty_str` helper.
It rejects a missing/empty `signature_id`, `package_id`, `package_version`,
`manifest_id`, `canonicalization`, `algorithm`, or `value`, and an empty `signer` /
`public_key_reference` when present. An unknown constructor field is a `TypeError`
(closed schema). No invalid value is silently normalized.

## Detached, no keys, no verification

The signature object is **detached** from the `ConstitutionPackage`, the canonical
manifest bytes, private/public keys, certificate/trust-chain objects, and
verification results. It is a **data object, not an operation**:

- it never generates or verifies a signature, or performs any cryptographic
  operation;
- it never checks whether `value` is *cryptographically correct* — only that it is
  present;
- it holds **no** key material — `signer` and `public_key_reference` are opaque
  references, never key bytes and never a private key;
- a **structurally well-formed object is not a claim that the signature is valid**;
- it carries no verification result, trust result, authority status,
  certificate/trust chain, decision, or aggregate surface.

## How future signing / verifier modules will consume it

- a **package signer** (later sprint) will *produce* one of these — computing `value`
  over the canonical manifest bytes with a private key it holds elsewhere — **out of
  scope here**;
- a **package verifier** (later sprint) will *consume* one — recomputing the
  canonical bytes and checking `value` against a public key it resolves from
  `public_key_reference` — **out of scope here**.

Neither operation lives here. Sprint 60 delivers the signature *data model* and
nothing more.
