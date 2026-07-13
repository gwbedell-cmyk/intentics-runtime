# The Constitution Package Manifest

Sprint 58 adds a **typed, immutable manifest** describing the integrity metadata of
one versioned `ConstitutionPackage` (RFC-0008 §20): *which* package revision was
digested, with *which* algorithm and digest value, under *which* canonicalization
policy — **without embedding the package itself**. It is the manifest step of the
RFC-0008 integrity chain (object → canonical serialization → digest → **manifest** →
signature → verification) and the RFC-0008 analogue of the Sprint 20
[evaluation-record manifest](evaluation-record-manifest.md).

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `ConstitutionPackageManifest` | the immutable manifest value object |
| `ConstitutionPackageManifestBuilder` | builds a manifest consistently from a `ConstitutionPackageDigest` |
| `ConstitutionPackageManifestError` | structured error for a bad builder input / identity mismatch |

The `ConstitutionPackageManifest` carries exactly:

| Field | Meaning |
|---|---|
| `manifest_id` | this manifest's own reference handle (RFC-0008 §20 references manifests by an opaque value) |
| `package_id` | the digested package's id (RFC-0008 §10) |
| `package_version` | the digested package's revision (RFC-0008 §10) |
| `digest_algorithm` | a **supported** algorithm name — `"sha-256"` |
| `digest_value` | the digest, a lowercase-hex string |
| `canonicalization` | the canonicalization-policy id the digest was computed against |

## Reusing the Phase 1 *pattern*, not the object

Per RFC-0008 **OQ-6**, package manifests "reuse the Phase 1 manifest *pattern*" but
are **package-specific objects — not literal `EvaluationRecordManifest` reuse.**
Three deviations from the Sprint 20 record manifest are deliberate and RFC-justified:

1. **Package identity, not evaluation identity.** The manifest names a package
   revision `(package_id, package_version)` (RFC-0008 §10), never a `record_id` /
   `trace_id`. A constitution package is a standalone artifact, not an evaluation
   event — the same reason Sprint 57's digest carries no `trace_id`.
2. **Clock-free and runtime-version-free.** The manifest carries **no `created_at`
   and no `runtime_version`** (the Sprint 20 record manifest has both). RFC-0008
   embeds no clock — §35: "this model embeds no clock, so it cannot be tricked by
   time"; §36 purity parity: "clock-free, I/O-free … offline-reproducible." This
   keeps the manifest fully **deterministic** and reconstructable from the digest,
   so equal content yields an equal manifest and byte-identical serialization.
3. **Supported-algorithm enforcement.** `digest_algorithm` must be a supported
   algorithm (the Sprint 57 fixed `sha-256`); an unsupported algorithm fails
   clearly, rather than merely requiring a non-empty string. The supported set is
   tied to the Sprint 57 digest algorithm so the two never drift.

## Construction and consistency

The manifest is a plain frozen value object, so it can be built directly (e.g. when
deserializing). `ConstitutionPackageManifestBuilder` is the controlled path: it
derives `package_id`, `package_version`, `digest_algorithm`, `digest_value`, and
`canonicalization` from a `ConstitutionPackageDigest`, so **a built manifest is
consistent with its digest by construction**. The caller supplies only the
`manifest_id` (the manifest's own handle, not derivable from the digest).

If a caller additionally *asserts* an identity field, the builder **reconciles** it
against the digest and fails clearly on a mismatch:

```python
digest = ConstitutionPackageDigestor().digest(package)
manifest = ConstitutionPackageManifestBuilder().build(digest, manifest_id="man-1")
# manifest.package_id == package.package_id, manifest.digest_value == digest.value
```

## Structured errors and validation

Following the package layer's convention (Sprints 55–57), the **builder** raises the
structured `ConstitutionPackageManifestError` (carrying a `RuntimeErrorDetail`):

| Code | Raised when |
|---|---|
| `invalid_digest` | the builder input is not a `ConstitutionPackageDigest` |
| `manifest_identity_mismatch` | a caller-asserted `package_id` / `package_version` / `digest_algorithm` / `digest_value` disagrees with the digest (the offending field is named in `detail.details["field"]`) |

The **value object** validates its own fields in `__post_init__` with plain
`TypeError` / `ValueError` — exactly as `ConstitutionPackageDigest` does. It rejects
empty/non-string fields, an unsupported `digest_algorithm`, and a `digest_value`
that is not lowercase hex (uppercase or non-hex characters fail). Nothing is
silently normalized.

## What it is not

A manifest is **not** proof, **not** a signature, **not** attestation, **not**
trust, **not** authority, **not** package validity, and **not** verification. It
carries no signature, signer, key, timestamp, runtime version, verifier result,
decision, aggregate verdict, `package_valid` boolean, summary, count, or score. It
asserts nothing about whether the package is authentic, authorized, untampered,
trusted, or legitimate — only *which* package revision was digested and *how*.

The builder resolves no reference (RFC-0008 §6 — no network, filesystem, registry,
database, external service, or ambient discovery), canonicalizes nothing,
evaluates/loads no CRL rule set, validates no authority or attestation, evaluates no
trust policy, signs nothing, verifies no signature, reads no clock, and mutates
nothing.

## How future signing / verifier modules may consume the manifest

- a **signing** layer could sign the manifest (once a package-canonicalization /
  signed-payload RFC fixes the exact signed bytes — RFC-0008 §22, §29, deferred) —
  **out of scope here**;
- a **verifier / audit** layer could recompute the package's canonical bytes and
  digest, compare them to the manifest, and check a signature over it — **out of
  scope here**;
- tooling could index or pin packages by `(package_id, package_version)` plus the
  manifest's digest value.

None of those exist yet. Sprint 58 delivers the deterministic manifest description
and nothing more.
