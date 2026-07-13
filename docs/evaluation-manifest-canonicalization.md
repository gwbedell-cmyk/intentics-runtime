# Evaluation Manifest Canonicalization

Sprint 21 adds **deterministic canonical serialization** for an
`EvaluationRecordManifest` (Sprint 20): the same manifest content always serializes
to exactly the same bytes. That canonical form is the stable payload future signing
and verifier modules will consume — a manifest is signed by signing its canonical
bytes.

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `EvaluationManifestCanonicalizer` | `canonicalize(manifest) -> bytes` |
| `EvaluationManifestCanonicalizationError` | structured error for invalid/unserializable input |

`canonicalize` returns the **UTF-8 bytes of canonical JSON** for the manifest —
bytes because that is what a future signature is computed over. A caller who wants
text can `.decode("utf-8")`.

## What it is not

Canonical manifest serialization is **not a signature**, **not proof**, **not
attestation**, and **not verification**. It **adds nothing** to the manifest: no
signature, signer, public key, private key, attestation, verifier result, decision,
aggregate verdict, summary, count, or score. It is a pure, faithful re-encoding of
what the manifest already holds.

## Why manifest canonicalization follows manifest construction

The manifest (Sprint 20) binds a record's identity, its digest, the
canonicalization policy, and provenance. Before that manifest can be *signed*, it
needs one agreed, deterministic byte representation — otherwise two byte-different
encodings of the *same* manifest would produce different signatures and could not
be compared. Sprint 20 built the manifest object; Sprint 21 fixes its canonical
bytes.

## Why canonicalization precedes signing and verifier work

A signature is only meaningful over a stable payload: the signer signs specific
bytes, and a verifier must reproduce exactly those bytes to check the signature. So
the deterministic canonical form must exist — and be reviewed and fixed in place —
*before* any signing or verification depends on it. This sprint builds that payload
and deliberately stops there: no keys, no signing, no verification.

## Canonical JSON policy

The canonical form is JSON produced from the manifest's own `to_dict`, with the
same policy as record canonicalization (Sprint 18):

- **sorted object keys** (recursively) — key insertion order never affects the
  bytes;
- **stable, compact separators** (`","` and `":"`) — no whitespace;
- **UTF-8** output (`ensure_ascii=False`);
- **no `NaN` / `Infinity`** (`allow_nan=False`);
- **array order preserved** — the manifest has no arrays today, but the policy is
  stated for consistency.

Every value a manifest serializes to is a string or a nested object of strings —
there are no floats or integers — so there are no number-formatting ambiguities to
resolve. (Two canonicalizers now share this policy — the record's and the
manifest's. They are intentionally identical; if the policy ever changes it must
change in lockstep, and its identifier — `intentics-canonical-json/1` — bumped.)

## Timestamp handling

The manifest's operational `created_at` (Sprint 20) is preserved verbatim in the
canonical form, as an ISO-8601 string. The manifest describes a digest of a record
whose pure CRL verdicts remain timestamp-free; canonicalizing the manifest changes
none of that.

## Metadata handling

Metadata is serialized as a JSON object with **sorted keys**, so two manifests that
differ only in the *insertion order* of their metadata produce byte-identical
canonical output. The manifest's own validation (Sprint 20) guarantees metadata is
string-to-string, so it is always serializable; a manifest whose content is somehow
not serializable fails clearly (see below) rather than producing a raw `TypeError`.

## Structured errors

`canonicalize` raises `EvaluationManifestCanonicalizationError` (carrying a
`RuntimeErrorDetail`) for:

- **invalid manifest input** — anything that is not an `EvaluationRecordManifest`
  (code `invalid_manifest`);
- **unserializable content** — an unserializable metadata value or unsupported
  nested value (code `unserializable_manifest`). This is a defensive backstop: a
  well-formed manifest is always serializable, so this path only triggers if a
  manifest's invariants have been bypassed.

## Why canonical serialization is not proof, signing, attestation, or verification

Determinism is a *precondition* for signing, not signing itself. Canonical bytes
say "this is exactly what the manifest contains, encoded stably" — they make **no**
claim that the manifest (or the record it describes) is authentic, authored,
untampered, or legitimate. A **signature** would bind these bytes to a signer's
key; **verification** (RFC-0004) would adjudicate legitimacy. Those are later,
separately-reviewed layers that will *consume* this payload. Keeping
canonicalization free of any such claim is what lets those layers be built on a
trustworthy, reviewable substrate.

## Why no aggregate/decision surface exists

The canonical form is a faithful re-encoding of the manifest, and the manifest
itself carries no aggregate verdict, summary, counts, score, or decision field. The
canonicalizer adds none either. Any aggregation or decision would be out of scope
for a serialization payload.

## How future signing / verifier modules may consume the canonical form

- a **signing** layer could sign `canonicalize(manifest)` with a private key to
  produce a detached signature or attestation over the manifest — **out of scope
  here**;
- a **verifier** layer (RFC-0004) could reproduce the canonical bytes and verify a
  signature over them as part of adjudication — **out of scope here**.

None of those exist yet. Sprint 21 delivers the deterministic signature-ready
payload and nothing more.
