# The Evaluation Manifest Signature Object

Sprint 22 adds the **Evaluation Manifest Signature** object: a typed, immutable
container for a (future) cryptographic signature over a canonical
`EvaluationRecordManifest` payload (Sprint 21). It models signature *data*; it
performs **no cryptography**.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as one symbol,
`EvaluationManifestSignature`, carrying:

| Field | Meaning |
|---|---|
| `signature_id` | identifier of this signature record |
| `manifest_id` | identifier of the manifest that was signed |
| `record_id` / `trace_id` | the underlying record's identity |
| `canonicalization` | the canonicalization-policy id of the signed payload |
| `algorithm` | the signature algorithm name |
| `value` | the signature value, an opaque non-empty string |
| `signer` | optional signer identifier (a reference, not key material) |
| `public_key_reference` | optional locator for the public key (a key id/URI, never key bytes) |
| `created_at` | timezone-aware timestamp **of the signature record** (operational) |
| `metadata` | optional descriptive string-to-string metadata |

## What it is not

A signature object is **not a signature operation**. It is not verification, not
attestation, and not proof by itself. It:

- performs **no** cryptographic operation — it neither signs nor verifies;
- does **not** check whether `value` is *cryptographically correct* — only that it
  is structurally present;
- does **not** inspect, hold, or read the canonical manifest bytes the signature
  covers;
- does **not** generate, store, load, or manage keys.

It holds **no secret material**: there is no private-key field and no raw-secret
field. And it carries no verification result, attestation result, verifier result,
decision, aggregate verdict, summary, count, or score.

## Why signature modelling follows canonical manifest serialization

A signature is computed over a specific byte payload. Sprint 21 fixed that payload
(the canonical manifest bytes). Sprint 22 defines the typed object that will *carry*
a signature over that payload — the data model must exist before a signing module
can populate it or a verifier can consume it. Modelling the container now, in
isolation, lets its shape be reviewed and fixed before any cryptography depends on
it.

## Why this sprint does not perform signing or verification

Signing and verification involve key material, algorithm implementations, and
trust decisions — each a substantial, separately-reviewed concern. Conflating the
*data model* with those operations would make the model hard to reason about and
risk smuggling key handling into a value object. So this sprint delivers **only**
the container: a future signing module produces one (computing `value` with a
private key it holds elsewhere), and a future verifier consumes one (recomputing
the canonical bytes and checking `value` against a public key it resolves from
`public_key_reference`).

## Signature field policy

Every core field (`signature_id`, `manifest_id`, `record_id`, `trace_id`,
`canonicalization`, `algorithm`, `value`) is a required, non-empty string. The
object records *which* manifest/record/trace was signed and *how* (canonicalization
policy + algorithm), so a verifier has everything needed to reproduce the payload —
except the payload itself, which it re-derives from the manifest. The `value` is
treated as an **opaque string**: its encoding (base64, hex, …) is the algorithm's
concern, and its *cryptographic* validity is checked by a verifier, not here.

## Signer / public-key-reference policy

`signer` and `public_key_reference` are **optional references only**:

- `signer` identifies *who/what* asserts the signature (e.g. an issuer id or DID).
- `public_key_reference` is a **locator** for the public key used to verify — a key
  id, fingerprint, or URI. It is **never** key bytes, and **never** a private key.

The object stores no key material of any kind — neither public nor private. A
verifier resolves the actual public key from the reference through its own key
infrastructure (out of scope here).

## Timestamp policy

The object carries an operational `created_at` — when the signature record was
assembled — supplied by the caller and required to be timezone-aware. It belongs to
the signature record, not to any CRL verdict. The signed record's pure CRL verdicts
remain timestamp-free. The object embeds no clock.

## Why private keys and secrets are never stored in this object

A signature record is meant to be shareable — attached to a record, logged,
transmitted, indexed. Anything that travels with it must be safe to disclose. A
private key or seed is the one thing that must **never** be disclosed, so it has no
place in this object by construction: there is no field for it, and attempting to
pass one is rejected as an unexpected argument. Only the public, shareable
signature value and *references* live here.

## Why no aggregate/decision surface exists

The object models signature provenance, nothing more. It carries no overall
verdict, summary, counts, score, or allow/deny/authorize field — any of which would
be a constitutional decision, out of scope for a signature container.

## How future signing / verifier modules may consume this object

- a **signing** module could compute `value` over `canonicalize(manifest)` with a
  private key and populate an `EvaluationManifestSignature` (algorithm, value,
  signer, public-key reference) — **out of scope here**;
- a **verifier** module (RFC-0004) could take a signature object, recompute the
  canonical manifest bytes, resolve the public key from `public_key_reference`, and
  check `value` — producing a *verification result* elsewhere, **not** on this
  object — **out of scope here**.

None of those exist yet. Sprint 22 delivers the typed signature container and
nothing more.
