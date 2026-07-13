# The Constitution Package Digest

Sprint 57 adds a **deterministic cryptographic digest** over the canonical form of
a `ConstitutionPackage` (RFC-0008). It computes a SHA-256 fingerprint of the
Sprint 56 canonical bytes, so the same package content always yields the same
digest — a stable identity that future package manifest, signing, and verification
modules can refer to. It is a fingerprint and nothing more, and the RFC-0008
analogue of the Sprint 19 [evaluation record digest](evaluation-record-digest.md).

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `ConstitutionPackageDigestor` | `digest(package) -> ConstitutionPackageDigest` |
| `ConstitutionPackageDigest` | the fingerprint result (identity + algorithm + value + policy) |
| `ConstitutionPackageDigestError` | structured error for invalid input / canonicalization failure |

The `ConstitutionPackageDigest` result carries:

| Field | Meaning |
|---|---|
| `package_id` | identity of the package digested |
| `package_version` | the package revision digested |
| `algorithm` | the digest algorithm — `"sha-256"` |
| `value` | the digest, a lowercase-hex string (64 chars for SHA-256) |
| `canonicalization` | the canonicalization-policy id the value was computed against |

The identity fields are `(package_id, package_version)` — the RFC-0008 §10 revision
pair, which that section names as "the unit of identity for pinning, referencing,
**digesting**, and signing." There is no `trace_id`: a package is a standalone
artifact, not an evaluation event.

## What it is not

A digest is **not proof of truth**, **not a signature**, **not a manifest**, **not
attestation**, **not trust**, **not authority**, **not package validity**, and
**not verification**. The result deliberately carries **no** signature, signer,
public key, manifest, attestation, verifier result, decision, aggregate verdict,
`package_valid` boolean, summary, count, or score. It says only "this is the
SHA-256 of this package's canonical form."

In particular, a digest establishes nothing about the package's authority
(RFC-0007), trust (RFC-0010), or structural validity (RFC-0008 §7) — those are
separate, later determinations. A digest over a well-formed *or* malformed-content
package is computed identically; digesting is not validating.

## Why digesting follows canonical serialization

A digest is only stable if its *input* is stable. Sprint 56 established the one
canonical byte representation of a package
([canonical package serialization](canonical-constitution-package-serialization.md));
Sprint 57 digests exactly those bytes. So the digest depends entirely on the
canonical form — and the result records the **canonicalization-policy identifier**
(`intentics-canonical-json/1`) it was computed against, so a digest is never
ambiguous about which canonical form produced it. If the canonical policy ever
changes, that identifier changes, and digests over the old and new forms are
distinguishable rather than silently colliding in meaning.

This is the RFC-0008 §21 digest step of the same integrity chain Phase 1
established for evaluation records: **object → canonical serialization → digest →
manifest → signature → verification.** Sprint 56 was the canonical-serialization
step; the manifest, signature, and verification steps remain future, individually
reviewed sprints.

## Digest algorithm policy

The algorithm is **SHA-256** — a standard, collision-resistant cryptographic hash,
and the natural default absent an RFC saying otherwise. It is **fixed** (not
runtime-configurable) to keep the surface minimal, but it is **recorded explicitly**
on the result (`algorithm="sha-256"`), so introducing another algorithm later is a
deliberate, self-describing change rather than an ambiguous one. (There is
therefore no "unsupported algorithm" error yet, because there is no algorithm
selection yet.) This mirrors the Sprint 19 record digest exactly.

## Digest value format

The `value` is a **lowercase hexadecimal** string — 64 characters for SHA-256.
Lowercase hex is the conventional, unambiguous textual form of a hash and is
validated on the result (only `0-9a-f`). A future consumer can compare digests as
plain strings.

## Canonicalization dependency

`ConstitutionPackageDigestor` holds a `ConstitutionPackageCanonicalizer` and
digests the bytes it returns; it adds no serialization logic of its own. This
guarantees the digest tracks the canonical form exactly — a test asserts
`digest.value == sha256(canonicalizer.canonicalize(package)).hexdigest()`. If
canonicalization fails, the digestor raises `ConstitutionPackageDigestError`
(`canonicalization_failed`, carrying the underlying cause), rather than a raw or
partial digest. An input that is not a `ConstitutionPackage` fails clearly with
`invalid_package`.

## Why a digest is not a signature

A digest is computed by *anyone* from the content alone — it proves nothing about
*who* produced the package or whether they vouch for it. A **signature** binds a
digest to a signer's private key so that others can check authorship with the
corresponding public key. Even then, RFC-0008 §22–§23 are emphatic: a verified
signature is *authenticity*, never *authority*. Signing is a later,
separately-reviewed layer; this sprint produces only the unsigned fingerprint a
signature would later cover.

## Why a digest is not validation, authority, or trust

The digestor never inspects the package's boundaries, constraints, references, or
CRL material for meaning; it hashes canonical bytes. It resolves no reference
(RFC-0008 §6 — no network, filesystem, registry, database, external service, or
ambient discovery), evaluates no rule set, validates no authority or attestation,
evaluates no trust policy, and reaches no allow/deny/authorize outcome. A digest
lets a later layer refer to a package by a stable identity; it is not the
validation, the authority resolution, or the trust decision.

## How future package manifest / signing / verifier modules may consume the digest

- a **package-manifest** builder could describe this digest's provenance (which
  package revision, under which canonicalization policy, with which algorithm) —
  reusing the Phase 1 manifest *pattern* as a package-specific object (RFC-0008
  §20, OQ-6) — **out of scope here**;
- a **signing** layer could sign the digest (or a manifest over it) with a private
  key — **out of scope here**;
- a **verifier / audit** layer could use the digest as a stable package identity,
  or check a signature over it — **out of scope here**;
- tooling could index or deduplicate packages by digest.

None of those exist yet. Sprint 57 delivers the deterministic fingerprint and
nothing more.
