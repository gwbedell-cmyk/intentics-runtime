# Constitution Package Manifest Canonicalization

Sprint 59 adds **deterministic canonical serialization** of a
`ConstitutionPackageManifest` (Sprint 58): the same valid manifest always produces
exactly the same UTF-8 bytes. Those bytes are the stable payload a future package
signer/verifier will sign and check — a manifest is signed by signing its canonical
bytes. It is the manifest-canonicalization step of the RFC-0008 integrity chain
(object → canonical serialization → digest → manifest → **manifest canonicalization**
→ signature → verification) and the RFC-0008 analogue of the Sprint 21
[evaluation-manifest canonicalizer](evaluation-manifest-canonicalization.md).

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `ConstitutionPackageManifestCanonicalizer` | `canonicalize(manifest) -> bytes` |
| `ConstitutionPackageManifestCanonicalizationError` | structured error for invalid / unserializable input |

```python
canonicalizer = ConstitutionPackageManifestCanonicalizer()
raw: bytes = canonicalizer.canonicalize(manifest)
```

## Canonical representation

The output is **UTF-8 bytes of canonical JSON**, built from the manifest's own
`to_dict()` under the established Phase 1 `intentics-canonical-json/1` policy — the
exact policy used by the record canonicalizer, the evaluation-manifest canonicalizer,
and the Sprint 56 package canonicalizer:

- **object keys sorted recursively** — insertion order never affects the bytes;
- **compact separators** (`,` / `:`) with **no insignificant whitespace**;
- **UTF-8** (`ensure_ascii=False`) — non-ASCII values are UTF-8 bytes, not `\u`-escaped;
- **no NaN/Infinity** (`allow_nan=False`);
- **array order preserved** (the manifest has no arrays today; the policy is stated
  for consistency).

Because the manifest's six fields are all flat strings, the canonical form is a
single-line JSON object. For a manifest
`(manifest_id="man-1", package_id="cpkg:onboarding", package_version="1.0.0",
digest_algorithm="sha-256", digest_value=<hex>, canonicalization="intentics-canonical-json/1")`
the exact bytes are:

```json
{"canonicalization":"intentics-canonical-json/1","digest_algorithm":"sha-256","digest_value":"<hex>","manifest_id":"man-1","package_id":"cpkg:onboarding","package_version":"1.0.0"}
```

**Field ordering** is the sorted key order: `canonicalization`, `digest_algorithm`,
`digest_value`, `manifest_id`, `package_id`, `package_version`. Every field the
Sprint 58 manifest defines is serialized — the versioned package identity
(`package_id`, `package_version`), the digest metadata (`digest_algorithm`,
`digest_value`), the digest's `canonicalization` policy id, and the manifest's own
`manifest_id` handle. Nothing is added, nothing is omitted, and no value is
normalized after the manifest's own validation.

## Two distinct canonicalization policies, not confused

The manifest carries a `canonicalization` **field** — the policy id the *package
digest* was computed against (Sprint 56/57). That field is preserved **verbatim as
data**; it is never re-derived. It is distinct from the canonical-JSON policy this
module uses to encode the *manifest itself*. They happen to share the identifier
`intentics-canonical-json/1`, but the module reuses the established policy rather
than introducing a second serialization format.

## Structured errors

Following the established canonicalizer family (`EvaluationManifestCanonicalizer`,
`ConstitutionPackageCanonicalizer`), the canonicalizer raises the structured
`ConstitutionPackageManifestCanonicalizationError` (carrying a `RuntimeErrorDetail`):

| Code | Raised when |
|---|---|
| `invalid_manifest` | the input is not a `ConstitutionPackageManifest` |
| `unserializable_manifest` | the manifest's content cannot be canonically serialized |

A raw `json` serializer exception never escapes the public API — it is caught and
re-raised as the structured error. (The `unserializable_manifest` naming matches the
sibling canonicalizers; the `canonicalization_failed` code, by contrast, belongs to
the *digestor* family, which delegates to a canonicalizer and reports its failure.)

## What it is not

Canonicalization is **not** a signature, **not** proof, **not** attestation,
**not** trust, **not** authority, and **not** verification. It is a pure, faithful
re-encoding of what the manifest already holds: it **recomputes no package digest**,
resolves no reference, evaluates/loads no CRL rule set, signs nothing, verifies no
signature, reads no clock/registry/network/filesystem, embeds no package contents,
adds no field, omits no identity/integrity field, normalizes no value, and mutates
nothing. The canonicalizer is a stateless, pure function object.

## How future signing / verifier modules will consume it

- a **package signer** will sign these canonical bytes (once a
  package-canonicalization / signed-payload RFC fixes the authoritative signed form
  — RFC-0008 §22, §29, deferred) — **out of scope here**;
- a **verifier** will recompute the manifest's canonical bytes and check a signature
  over them — **out of scope here**.

None of those exist yet. Sprint 59 delivers the deterministic canonical payload and
nothing more.
