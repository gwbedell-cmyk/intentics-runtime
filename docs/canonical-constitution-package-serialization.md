# Canonical Constitution Package Serialization

Sprint 56 adds **canonical serialization** for `ConstitutionPackage` objects: a
deterministic, stable byte representation suitable for future package digest, manifest,
signing, and verification work. It begins the RFC-0008 integrity chain, reusing the Phase 1
canonicalization discipline verbatim.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as two symbols:

- **`ConstitutionPackageCanonicalizer`** — `canonicalize(package) -> bytes`, stateless and
  pure.
- **`ConstitutionPackageCanonicalizationError`** — a structured error (with a
  `RuntimeErrorDetail`) raised for a non-package input or non-serializable content.

## What it is not

Canonicalization is **not** proof and **not** validation. It computes no digest, creates no
manifest, signs nothing, verifies no signature, evaluates no package, evaluates or loads no
CRL rule set, resolves no reference, validates no authority, evaluates no trust, validates
no attestation, evaluates no boundary or constraint, and makes no decision. It adds nothing
to the package (no digest, signature, manifest, verifier result, verdict, or
allow/deny/authorize field) and mutates nothing.

## How it aligns with RFC-0008

RFC-0008 defers digest/manifest/signature/verification to later steps; this serializer is
the deterministic substrate those steps require. It serializes exactly what a
`ConstitutionPackage` holds — identity, declared purpose/jurisdiction, the required
descriptive fields, all reference collections, both CRL material forms, and metadata —
honoring every Sprint 49–55 ruling: references stay opaque and unresolved, signature
references stay detached, and both CRL sources are serialized when both are present.

## How it follows the Phase 1 integrity-chain pattern

Phase 1 established `object -> canonical serialization -> digest -> manifest -> signature ->
verification` for evaluation records (`EvaluationRecordCanonicalizer`). Sprint 56 starts the
identical chain for RFC-0008 packages, reusing the same `intentics-canonical-json/1` policy
rather than inventing a new format — so a future package digestor/manifest/signer/verifier
consumes the same shape of canonical bytes the record chain does.

## Canonical output format

**UTF-8 bytes of canonical JSON** built from the package's own `to_dict`, under the Phase 1
`intentics-canonical-json/1` policy:

- object keys **recursively sorted** (key insertion order never affects the bytes);
- **compact separators** (`,` / `:`) with no whitespace;
- **UTF-8** output (`ensure_ascii=False`) — a faithful text encoding, not ASCII-escaped;
- **no NaN/Infinity** (`allow_nan=False`);
- **array order preserved** — only object-key order is normalized.

## Included fields

Every field of the package representation: `package_id`, `package_version`,
`declared_purpose`, `declared_jurisdiction`, `issuer_reference`, `canonicalization`,
`boundaries`, `constraints`, `authority_references`, `crl_rule_set`,
`crl_rule_set_reference`, `attestation_references`, `trust_policy_references`,
`signature_references`, and `metadata`.

## Optional / missing field policy

Follows Phase 1: the package's `to_dict` emits **every** field, with an **explicit `null`**
for an absent optional (`declared_jurisdiction`, `crl_rule_set`, `crl_rule_set_reference`).
Fields are never omitted — they are present with `null`.

## Empty collection policy

Empty reference/boundary/constraint collections serialize as `[]`; empty metadata as `{}`.
Deterministic in all cases.

## Collection ordering policy

Declared order is **preserved**, never sorted. The package's collections (`boundaries`,
`constraints`, `authority_references`, `attestation_references`, `trust_policy_references`,
`signature_references`) carry meaningful insertion order that is already deterministic, so
the serializer keeps it. Only *object-key* order is normalized (sorted). Nothing is silently
reordered.

## Metadata canonicalization policy

Metadata is a string-to-string map; its keys are **recursively sorted** like all object
keys, so the same metadata content in any insertion order yields identical bytes. Changing a
metadata value changes the bytes.

## CRL material canonicalization policy

The embedded `crl_rule_set` is serialized through the package's existing stable
object-to-dict path (`{"rules": [...]}`) — there is no separate CRL rule-set canonical
serializer, so the package's own representation is reused and the rules are carried as data
(never evaluated). The `crl_rule_set_reference` is serialized as an opaque string.

## Both-present CRL material behavior

When both `crl_rule_set` and `crl_rule_set_reference` are present, **both** appear in the
canonical output. When only one is present, the other is an explicit `null`. (Per the
Sprint 49 ruling the embedded set is future-evaluation authoritative and the reference is
metadata/provenance — but canonicalization makes no such distinction; it faithfully encodes
both.)

## Opaque reference serialization policy

All references (issuer, authority, attestation, trust-policy, signature, and the
`crl_rule_set_reference` string) are serialized as the **opaque locator material already on
the package** — never resolved, fetched, or dereferenced. No registry, filesystem, or
network lookup occurs.

## Detached signature-reference policy

Signature references are serialized as their existing detached reference objects. No
cryptographic signature is embedded beyond that reference, and no signature is verified.

## Why canonical serialization is not package validation / evaluation

Serialization re-encodes what the package already holds. It renders no verdict, checks no
expectation, and runs no rule — validation (Sprint 55) and evaluation are separate concerns.
A serializer may require a structurally constructible `ConstitutionPackage`, but it validates
no authority, trust, signatures, CRL semantics, boundaries, constraints, or applicability.

## Why it does not resolve references / verify signatures / compute digest / create manifests-signatures-verifiers

Each is a distinct downstream step in the integrity chain. Reference resolution is a
different subsystem; digest/manifest/signature/verification consume canonical bytes but are
not folded into their production. This sprint delivers only the bytes.

## How future package digest / manifest / signature modules may consume canonical bytes

A future package digestor will hash these canonical bytes; a manifest builder will bind the
digest to package identity; a signer will sign the manifest; a verifier will recompute the
canonical bytes and check the digest/signature. Because the bytes are deterministic and
policy-versioned (`intentics-canonical-json/1`), those steps are reproducible and
independently checkable — exactly as in the Phase 1 evaluation-record chain.
