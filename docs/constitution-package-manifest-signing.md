# Constitution Package Manifest Signing

Sprint 61 adds a controlled **signing operation** that produces a detached
`ConstitutionPackageManifestSignature` (Sprint 60) over a canonical
`ConstitutionPackageManifest` (Sprints 58/59). It canonicalizes the manifest with
the **reused Sprint 59 canonicalizer**, hands the canonical bytes to a
**caller-supplied signing callable** (the private key stays entirely with the
caller), and binds the returned signature value to the manifest's identity. It is
the RFC-0008 §22 signing step of the integrity chain (object → canonical
serialization → digest → manifest → manifest canonicalization → signature object →
**signing** → verification) and the RFC-0008 analogue of the Sprint 23
[evaluation-manifest signer](evaluation-manifest-signer.md).

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `ConstitutionPackageManifestSigner` | `sign(manifest, *, signature_id, algorithm, signing_function, signer?, public_key_reference?) -> ConstitutionPackageManifestSignature` |
| `ConstitutionPackageManifestSigningError` | structured error for every failure mode |

```python
signer = ConstitutionPackageManifestSigner()
signature = signer.sign(
    manifest,
    signature_id="sig-1",
    algorithm="ed25519",
    signing_function=my_private_key_signer,   # Callable[[bytes], str]
    signer="prn:issuer:root",                 # optional reference
    public_key_reference="key:root:2026-01",  # optional locator
)
```

## Flow

1. Validate that `manifest` is a `ConstitutionPackageManifest` (`invalid_manifest`).
2. Validate that `signing_function` is callable (`missing_signing_function`).
3. **Canonicalize** the manifest with `ConstitutionPackageManifestCanonicalizer`
   (Sprint 59) — never re-serialized here (`canonicalization_failed` on failure).
4. Pass the **exact canonical bytes** to `signing_function`, catching any raised
   exception as `signing_failed`.
5. Validate the returned value is a **non-empty `str`** (`invalid_signature_value`).
6. Construct and return a `ConstitutionPackageManifestSignature`, deriving
   `package_id` / `package_version` / `manifest_id` / `canonicalization` from the
   manifest (`invalid_signature_fields` if a field is rejected).

## The signer abstraction: a caller-supplied callable

Signing capability is injected as a `signing_function: Callable[[bytes], str]` — the
**same abstraction the Phase 1 `EvaluationManifestSigner` established**. The callable
receives the canonical manifest bytes and returns the signature value. The Runtime
**never sees, holds, generates, stores, loads, rotates, selects, or discovers a key**,
and calls no external service — all key material lives inside the caller's callable.
No Runtime domain model carries key material. The Runtime orchestrates canonicalization
and signature-object construction; the cryptography is entirely the caller's.

This keeps the Runtime **cryptographically implementation-agnostic**: no dependency on
any specific crypto library is added.

## Deterministic and clock-free

Consistent with the RFC-0008 package layer (Sprints 57–60) and unlike the Phase 1
signer, this signer is **deterministic and clock-free**:

- it **mints no `uuid`** and **reads no clock** — `signature_id` is **caller-supplied**
  (required), exactly as the Sprint 58 manifest builder requires `manifest_id`;
- signing the same manifest with the same `signature_id` and a deterministic
  `signing_function` yields an **identical** signature object.

## Opaque algorithm (RFC-0008 §22 / Sprint 60 ruling)

Per RFC-0008 §22 — which defers the signed payload and signature algorithm to a later
RFC — and the Sprint 60 CTO ruling, `algorithm` is a required **non-empty opaque
label**. There is **no** supported-algorithm vocabulary and **no**
`unsupported_algorithm` path: an unknown algorithm signs fine; only a missing/empty
algorithm is rejected (as `invalid_signature_fields`, when the signature object
rejects it).

## Structured errors

The signer raises `ConstitutionPackageManifestSigningError` (carrying a
`RuntimeErrorDetail`), reusing the established `EvaluationManifestSigner` code
vocabulary:

| Code | Raised when |
|---|---|
| `invalid_manifest` | input is not a `ConstitutionPackageManifest` |
| `missing_signing_function` | `signing_function` is absent or not callable |
| `canonicalization_failed` | the Sprint 59 canonicalizer fails (cause carried in `detail.details["cause"]`) |
| `signing_failed` | the callable raised — **only the exception *type* is reported**, never its raw message, so a key path or crypto detail cannot leak |
| `invalid_signature_value` | the callable returned an empty value or a non-`str` |
| `invalid_signature_fields` | the signature object rejected a field (e.g. empty `signature_id` / `algorithm` / `signer` / `public_key_reference`) |

Malformed signer output is **never silently repaired**. A raised callable's raw
message is deliberately not surfaced (only its type name), so cryptographic or
implementation details cannot leak through the public API.

## What it is not

Signing is **not** verification, **not** trust, **not** authority, and **not** a
constitutional decision. The signer:

- never verifies the signature it produces;
- never resolves a public key, certificate, or signer identity from any external
  system;
- never evaluates whether the signer is trusted or has issuer authority;
- never validates, loads, resolves, or inspects the package or its contents;
- mutates nothing (the input manifest is untouched).

A produced signature is **not** a claim of validity — it is signature material bound
to a canonical payload, nothing more.

## How the future verifier will consume it

A later **package verifier** (Sprint 62) will recompute the manifest's canonical bytes
and check a signature's `value` against a public key it resolves from
`public_key_reference` — **out of scope here**. Sprint 61 delivers the signing
operation and nothing more.
