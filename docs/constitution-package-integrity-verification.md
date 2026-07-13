# Constitution Package Integrity Verification

Sprint 63 adds a **composite integrity-verification operation** that checks whether a
`ConstitutionPackage` (Sprints 49/51), its `ConstitutionPackageManifest` (Sprints
58/59), and its detached `ConstitutionPackageManifestSignature` (Sprint 60) form a
single, unbroken RFC-0008 §21–§22 integrity binding, using a **caller-supplied
verification callable**. It is pure **orchestration**: it introduces **no** new
serialization, digest, canonicalization, signing, or cryptographic path and instead
composes the components the earlier sprints already established.

Integrity verification establishes **exactly one fact**:

> The package content, its manifest, and its detached signature agree, and the
> signature verifies against the canonical manifest under the caller's function.

**Nothing more.** A fully intact binding may still be completely untrusted.

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `ConstitutionPackageIntegrityVerifier` | `verify(package, manifest, signature, *, verification_function) -> …VerificationResult` |
| `ConstitutionPackageIntegrityVerificationResult` | the structured outcome (three-valued `status` + per-axis outcomes + optional `error`) |
| `ConstitutionPackageIntegrityStatus` | the three-valued status vocabulary (`verified` / `not_verified` / `indeterminate`) |
| `ConstitutionPackageIntegrityVerificationError` | raised only for API misuse (no attempt possible) |

```python
verifier = ConstitutionPackageIntegrityVerifier()
result = verifier.verify(
    package,
    manifest,
    signature,
    verification_function=my_public_key_checker,  # Callable[[bytes, sig], bool]
)
if result.status is ConstitutionPackageIntegrityStatus.VERIFIED:
    ...  # package, manifest, and signature form an intact binding — still says
         # nothing about trust
```

## What it orchestrates

The verifier owns a Sprint 57 `ConstitutionPackageDigestor` and a Sprint 62
`ConstitutionPackageManifestSignatureVerifier` and runs, in order:

1. **Versioned-identity consistency** — `package_id` and `package_version` must agree
   across the package, manifest, and signature, and `manifest_id` must agree between
   the manifest and signature (RFC-0008 §10 identity, anchored on the manifest).
2. **Digest recomputation** — the digestor recomputes the package digest from the
   Sprint 56 canonical bytes it already owns.
3. **Canonicalization-policy consistency** — the recomputed digest, the manifest, and
   the signature must all name the same canonicalization policy.
4. **Digest comparison** — the recomputed digest must match the manifest's recorded
   metadata. The digest object exposes `algorithm` / `value` while the manifest
   records them as `digest_algorithm` / `digest_value`; the comparison maps across
   those names.
5. **Signature verification** — the Sprint 62 verifier verifies the detached signature
   against the canonical manifest under the caller's `verification_function`.

No new machinery is added: every canonical byte, digest, and signature check comes
from a component fixed and reviewed in an earlier sprint.

## The verifier abstraction: a caller-supplied callable

Verification capability is injected as the same
`verification_function: Callable[[bytes, ConstitutionPackageManifestSignature], bool]`
that the Sprint 62 verifier established. The callable receives the canonical manifest
bytes and the signature object (which holds only public material), resolves whatever
public key it needs, and returns a `bool`. The Runtime **never holds, loads, resolves,
or manages any key**, calls no external service, and adds no cryptographic dependency.

## Three outcomes, never collapsed

The result reports a three-valued `status` — the same shape the repository already
establishes for validation (`ConstitutionPackageValidationStatus`) and trust
(`TrustResultStatus`) — because "the binding is broken" and "the binding could not be
determined" are security-meaningfully different and must not be conflated:

| `status` | Meaning | Example causes |
|---|---|---|
| `verified` | every check passed; the binding is intact | — |
| `not_verified` | a **determinate** break; the binding is genuinely broken | `identity_mismatch`, `digest_mismatch`, `canonicalization_policy_mismatch`, `signature_not_verified` |
| `indeterminate` | the binding **could not be determined** | `digest_calculation_failed`, `signature_verification_failed`, `integrity_verification_failed` |

The result also carries the versioned identity (`package_id` / `package_version`) and
the per-axis outcomes `digest_verified` and `signature_verified` (`True` / `False`
when determined, `None` when that axis was not reached). A `verified` status carries
no error and requires both axes to be `True`; every non-`verified` status carries an
`error` detail naming the cause.

## Two failure regimes: raise vs. return

- **API misuse → raises `ConstitutionPackageIntegrityVerificationError`.** A
  non-package input (`invalid_package`), a non-manifest input (`invalid_manifest`), a
  non-signature input (`invalid_signature`), or a missing/non-callable verification
  function (`invalid_verifier`) means no verification attempt is meaningful, so the
  call raises.
- **Every actual attempt → returns a result.** The determinate breaks and
  indeterminate machinery failures above are reported on the result object, never
  raised.

## No leaked cryptographic or serializer detail

A failed digest recomputation and a failed verification machinery report only the
**exception type**, never the raw message — so a key path, serializer internal, or
crypto detail cannot leak through the public API. When the Sprint 62 verifier reports
that its callable could not complete (it raised, or returned a non-`bool`), the
integrity result is `indeterminate` with `signature_verification_failed` and the
Sprint 62 error code carried forward in `error.details["cause"]`. Verification is
deterministic across calls, and the package, manifest, and signature are all left
unmodified.

## What it is not

Integrity is authenticity of **binding**, never trust or authority. The result is
**not** trust, **not** authority, **not** issuer legitimacy, **not** certificate/CRL
validation, **not** package validity, and **not** a decision. It carries only the
package identity, the status, the two per-axis outcomes, and an optional error —
deliberately **no** `trusted` / `authorized` / `admit` / `decision` /
certificate-chain / score field. The verifier resolves no reference, reads no registry
or clock, holds no key, inspects no constitution content, and mutates nothing.

> **The core distinction (RFC-0008 §22–§23):** an intact integrity binding establishes
> *authenticity* (this content, manifest, and signature belong together and the
> signature verifies), never *authority* or *trust*. Whether the signer is empowered,
> trusted, in-scope, and unrevoked is an entirely separate question for later
> authority (RFC-0007) and trust (RFC-0010) layers.

## How later layers will consume the result

A later decisioning/trust layer could combine a `verified` integrity result with
authority resolution (RFC-0007) and trust-policy evaluation (RFC-0010) to reach an
allow/deny/admit outcome — **out of scope here**. Sprint 63 delivers the composite
binding check and nothing more.
