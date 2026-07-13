# The Evaluation Manifest Signer

Sprint 23 adds the **Evaluation Manifest Signer**: a controlled signing operation
that canonicalizes an `EvaluationRecordManifest` (Sprint 21), asks a
**caller-supplied signing callable** to sign those canonical bytes, and returns an
`EvaluationManifestSignature` (Sprint 22). It produces signature material over a
canonical payload — and nothing more.

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `EvaluationManifestSigner` | `sign(manifest, *, algorithm, signing_function, …) -> EvaluationManifestSignature` |
| `EvaluationManifestSigningError` | structured error for the signing operation |

The flow is: **canonicalize → call the caller's `signing_function(bytes) -> str` →
wrap the returned value in a signature object**.

## What it is not

Signing a manifest is **not verification**, **not attestation**, and **not a
constitutional decision**. The signer:

- does **not** verify or attest the signature it produces;
- does **not** generate, store, load, rotate, or discover keys, and makes **no**
  external key-service call;
- does **not** inspect the constitutional verdicts inside the record;
- emits **no** allow/deny/authorize/compliant/legitimacy/enforce/escalate or
  decision surface.

## Why signing follows canonical manifest serialization

A signature is only meaningful over a fixed byte payload: the signer signs specific
bytes, and a verifier must reproduce exactly those bytes to check the signature. So
the signer signs the **Sprint 21 canonical bytes** — obtained through the
`EvaluationManifestCanonicalizer`, never an ad-hoc encoding — guaranteeing the
signed payload is the one a verifier will later reconstruct.

## Signing interface policy — callable-based

The caller supplies a `signing_function: Callable[[bytes], str]` that receives the
canonical payload and returns the signature value. **This is deliberately
callable-based to keep all key management out of the Runtime.** The private key
lives inside the caller's callable (an in-process key, an HSM/KMS client, a hardware
token — the Runtime neither knows nor cares); the Runtime never generates, holds, or
sees a key. The signer orchestrates; the caller owns the cryptography and the key.

## Signature identifier policy

`signature_id` is **caller-supplied when given, otherwise minted** as a `uuid4`
string — the same operational-construction convention used by the request builder,
recorder, and manifest builder. Supplying it yields a reproducible signature record;
omitting it is a convenience.

## Signature algorithm / value policy

- **Algorithm** — a **required** argument (`algorithm`). The callable knows which
  algorithm it implements; the signer cannot infer it, so the caller names it, and
  it is recorded verbatim on the signature object.
- **Value** — whatever the callable returns, treated as an **opaque non-empty
  string** (its encoding — base64, hex, DER-in-base64, … — is the algorithm's
  concern). The signer checks only that a non-empty string was returned; it does
  **not** check cryptographic correctness (that is a verifier's job). A returned
  value that is empty or not a string fails clearly.

## Signer / public-key-reference policy

`signer` and `public_key_reference` are optional pass-through **references** placed
on the signature object. `signer` identifies who asserts the signature;
`public_key_reference` is a locator (key id/URI) for the public key a verifier will
resolve. Neither is key material, and the signer stores no key of any kind.

## Why this sprint avoids key management

Key generation, storage, rotation, and discovery are large, security-critical
concerns with their own trust model and review needs. Folding them into a signing
operation would bloat its scope and risk smuggling secret material into Runtime
objects. The callable interface cleanly delegates all of that to the caller, so the
Runtime's signing surface stays tiny and secret-free.

## Why signing is not verification

Signing *produces* signature material; verification *checks* it. The signer never
validates that the value it returns is a correct signature, and holds no public key
to check against. Verification (recomputing the canonical bytes and checking the
value against a public key) is a later, separately-reviewed layer.

## Why signing is not attestation

Attestation is a stronger claim — a signer vouching, under a trust framework, for
what a record *means*. This operation makes no such claim; it computes a signature
over bytes. Any attestation semantics belong to a higher layer.

## Why signing is not constitutional decisioning

The signer never reads `record.result.outcomes`; it signs canonical manifest bytes.
It composes nothing, aggregates nothing, and produces no allow/deny/authorize
outcome. Producing a decision is a later, separately-reviewed layer.

## Structured errors

`sign` raises `EvaluationManifestSigningError` (carrying a `RuntimeErrorDetail`)
for:

- `invalid_manifest` — input is not an `EvaluationRecordManifest`;
- `missing_signing_function` — no signing callable was supplied;
- `canonicalization_failed` — the manifest could not be canonicalized (cause
  attached);
- `signing_failed` — the signing callable raised;
- `invalid_signature_value` — the callable returned something other than a
  non-empty string;
- `invalid_signature_fields` — a resulting signature field is invalid (e.g.
  non-string metadata, empty algorithm).

## How future verifier modules may consume signatures

- a **verifier** module (RFC-0004) could take an `EvaluationManifestSignature`,
  recompute the canonical manifest bytes, resolve the public key from
  `public_key_reference`, and check `value` — producing a *verification result*
  elsewhere, not on the signature — **out of scope here**;
- tooling could attach signatures to records for transport or audit.

None of those exist yet. Sprint 23 delivers the signing operation and nothing more.
