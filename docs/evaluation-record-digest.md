# The Evaluation Record Digest

Sprint 19 adds a **deterministic cryptographic digest** over the canonical form of
a `ConstitutionalEvaluationRecord`. It computes a SHA-256 fingerprint of the
Sprint 18 canonical bytes, so the same record content always yields the same
digest — a stable identity that future signing, attestation, and verifier modules
can refer to. It is a fingerprint and nothing more.

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `EvaluationRecordDigestor` | `digest(record) -> EvaluationRecordDigest` |
| `EvaluationRecordDigest` | the fingerprint result (identity + algorithm + value + policy) |
| `EvaluationRecordDigestError` | structured error for invalid input / canonicalization failure |

The `EvaluationRecordDigest` result carries:

| Field | Meaning |
|---|---|
| `record_id` | identity of the record digested |
| `trace_id` | the evaluation's trace id |
| `algorithm` | the digest algorithm — `"sha-256"` |
| `value` | the digest, a lowercase-hex string (64 chars for SHA-256) |
| `canonicalization` | the canonicalization-policy id the value was computed against |

## What it is not

A digest is **not proof of truth**, **not a signature**, **not attestation**, and
**not verification**. The result deliberately carries **no** signature, signer,
public key, attestation, verifier result, decision, aggregate verdict, summary,
count, or score. It says only "this is the SHA-256 of this record's canonical
form."

## Why digesting follows canonical serialization

A digest is only stable if its *input* is stable. Sprint 18 established the one
canonical byte representation of a record; Sprint 19 digests exactly those bytes.
So the digest depends entirely on the canonical form — and the result records the
**canonicalization-policy identifier** (`intentics-canonical-json/1`) it was
computed against, so a digest is never ambiguous about which canonical form
produced it. If the canonical policy ever changes, that identifier changes, and
digests over the old and new forms are distinguishable rather than silently
colliding in meaning.

## Digest algorithm policy

The algorithm is **SHA-256** — a standard, collision-resistant cryptographic hash,
and the natural default absent an RFC saying otherwise. It is **fixed** (not
runtime-configurable) to keep the surface minimal, but it is **recorded explicitly**
on the result (`algorithm="sha-256"`), so introducing another algorithm later is a
deliberate, self-describing change rather than an ambiguous one. (There is
therefore no "unsupported algorithm" error yet, because there is no algorithm
selection yet.)

## Digest value format

The `value` is a **lowercase hexadecimal** string — 64 characters for SHA-256.
Lowercase hex is the conventional, unambiguous textual form of a hash and is
validated on the result (only `0-9a-f`). A future consumer can compare digests as
plain strings.

## Canonicalization dependency

`EvaluationRecordDigestor` holds an `EvaluationRecordCanonicalizer` and digests the
bytes it returns; it adds no serialization logic of its own. This guarantees the
digest tracks the canonical form exactly — a test asserts
`digest.value == sha256(canonicalizer.canonicalize(record)).hexdigest()`. If
canonicalization fails, the digestor raises `EvaluationRecordDigestError`
(`canonicalization_failed`, carrying the underlying cause), rather than a raw or
partial digest.

## Why a digest is not a signature

A digest is computed by *anyone* from the content alone — it proves nothing about
*who* produced the record or whether they vouch for it. A **signature** binds a
digest to a signer's private key so that others can check authorship/authorization
with the corresponding public key. Signing is a later, separately-reviewed layer;
this sprint produces only the unsigned fingerprint a signature would later cover.

## Why a digest is not verification

Verification (RFC-0004) adjudicates an NAct against a LegitimacyContext and
produces a determination with `μ`/`ξ` scores. A digest makes no such judgement: it
neither inspects nor rules on the outcomes it fingerprints. A digest lets a
verifier refer to a record by a stable identity; it is not the verification.

## Why a digest is not constitutional decisioning

The digestor never looks inside `record.result.outcomes`; it hashes canonical
bytes. It composes nothing, aggregates nothing, and emits no allow/deny/authorize
outcome. Producing a decision is a later, separately-reviewed layer.

## How future signing / verifier / audit modules may consume the digest

- a **signing** layer could sign `digest.value` (or the digest object) with a
  private key to produce a signature/attestation — **out of scope here**;
- a **verifier / audit** layer (RFC-0004) could use the digest as a stable record
  identity, or check a signature over it, as part of adjudication — **out of scope
  here**;
- tooling could index or deduplicate records by digest.

None of those exist yet. Sprint 19 delivers the deterministic fingerprint and
nothing more.
