# The Evaluation Record Manifest

Sprint 20 adds the **Evaluation Record Manifest**: a typed, immutable, portable
description of an evaluation record's *digest provenance* — which record was
digested, under which canonicalization policy, with which algorithm, yielding which
digest value, produced by which Runtime version. It is a description; it does not
sign, attest, verify, persist, interpret, or decide anything.

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `EvaluationRecordManifest` | the immutable manifest value object |
| `EvaluationRecordManifestBuilder` | the controlled path that builds one from a digest |

The `EvaluationRecordManifest` carries:

| Field | Meaning |
|---|---|
| `manifest_id` | identifier of this manifest |
| `record_id` / `trace_id` | the digested record's identity |
| `digest_algorithm` / `digest_value` | the digest (algorithm name + lowercase-hex value) |
| `canonicalization` | the canonicalization-policy id the digest was computed against |
| `runtime_version` | the Runtime version that produced the manifest |
| `created_at` | timezone-aware timestamp **of the manifest** (operational) |
| `metadata` | optional descriptive string-to-string metadata |

## What it is not

A manifest is **not proof**, **not a signature**, **not attestation**, and **not
verification**. It deliberately carries **no** signature, signer, public key,
private key, attestation, verifier result, decision, aggregate verdict, summary,
count, or score. It asserts nothing about whether the record is authentic,
authorized, untampered, or legitimate — only *what* was digested and *how*.

## How it relates to canonicalization and digesting

The manifest sits one layer above the digest (Sprint 19), which itself sits above
canonical serialization (Sprint 18):

- **Sprint 18** — canonical bytes: the one stable byte form of a record.
- **Sprint 19** — digest: a SHA-256 fingerprint over those bytes.
- **Sprint 20** — manifest: a self-contained description tying a digest value to
  the record it fingerprints, the canonicalization policy that produced the bytes,
  the algorithm used, and provenance (Runtime version, timestamp).

The manifest records the **canonicalization-policy identifier** and the
**algorithm**, so a reader knows exactly how to reproduce the digest from the
record — the manifest is the portable "how this fingerprint was made" slip.

## Why a manifest is not a signature

A manifest describes a digest; anyone can produce one from a record. A
**signature** would bind the digest to a signer's private key so others can check
authorship with the corresponding public key. The manifest has no signer, no key,
and no signature. Signing is a later, separately-reviewed layer that would *cover*
a manifest, not something this sprint provides.

## Why a manifest is not verification

Verification (RFC-0004) adjudicates an NAct against a LegitimacyContext and
produces a determination with `μ`/`ξ` scores. A manifest makes no judgement about
the record's outcomes; it does not even read them. It gives a verifier a stable,
self-describing handle on a record's digest — it is not the verification.

## Why a manifest is not constitutional decisioning

The manifest never inspects `record.result.outcomes`; it only carries digest
provenance. It composes nothing, aggregates nothing, and emits no
allow/deny/authorize outcome. Producing a decision is a later, separately-reviewed
layer.

## Manifest field policy

The manifest holds only provenance fields (identity, digest, canonicalization,
Runtime version, timestamp, metadata). It embeds neither the record nor the digest
object — it holds their *identity and values*, so it stays small and portable and
does not risk observing later mutation of a live object. Every string field is
required and non-empty; `digest_value` is validated to be lowercase hex; `metadata`
is validated string-to-string.

## Consistency-check policy

The builder derives `record_id`, `trace_id`, `digest_algorithm`, and `digest_value`
from the digest, so a built manifest is **consistent with its digest by
construction**. If a caller *also* asserts any of those fields (e.g. from a
separately-obtained source), the builder **reconciles** the asserted value against
the digest and **fails clearly** (`ValueError`) on any mismatch — a manifest whose
recorded identity disagreed with its digest would be meaningless. This mirrors the
integrity checks of the Sprint 16 record and Sprint 17 recorder (plain `ValueError`,
no bespoke error type).

## Timestamp policy

The manifest carries an operational `created_at` — when the manifest was assembled.
It belongs to the manifest, not to any CRL verdict, and it is timezone-aware. It is
supplied by the caller, or minted by the builder as `now(UTC)` when omitted (the
same operational-construction convention as the recorder). The digested record's
pure CRL verdicts remain timestamp-free; the manifest does not change that.

## How future signing / verifier / audit modules may consume the manifest

- a **signing** layer could sign a manifest (or its canonical form) with a private
  key, producing a signature/attestation that references the manifest — **out of
  scope here**;
- a **verifier / audit** layer (RFC-0004) could use the manifest as a portable,
  self-describing record fingerprint, recompute the digest from the record and
  compare, or check a signature over the manifest — **out of scope here**;
- tooling could catalogue records by their manifests.

None of those exist yet. Sprint 20 delivers the provenance description and nothing
more.
