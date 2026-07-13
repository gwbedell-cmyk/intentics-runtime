# Constitution Package Manifest Signature Verification

Sprint 62 adds a controlled **verification operation** that checks a detached
`ConstitutionPackageManifestSignature` (Sprint 60) against the canonical form of a
`ConstitutionPackageManifest` (Sprints 58/59), using a **caller-supplied
verification callable**. It **completes the RFC-0008 §22 integrity chain** (object →
canonical serialization → digest → manifest → manifest canonicalization → signature →
**verification**) and is the RFC-0008 analogue of the Sprint 24
[evaluation-manifest verifier](evaluation-manifest-signature-verifier.md).

Verification establishes **exactly one fact**:

> The supplied signature correctly matches the canonical manifest bytes, under the
> caller's verification function.

**Nothing more.** A correctly signed package may still be completely untrusted.

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `ConstitutionPackageManifestSignatureVerifier` | `verify(manifest, signature, *, verification_function) -> …VerificationResult` |
| `ConstitutionPackageManifestSignatureVerificationResult` | the structured outcome (`verified` + optional `error`) |
| `ConstitutionPackageManifestVerificationError` | raised only for API misuse (no attempt possible) |

```python
verifier = ConstitutionPackageManifestSignatureVerifier()
result = verifier.verify(
    manifest,
    signature,
    verification_function=my_public_key_checker,  # Callable[[bytes, sig], bool]
)
if result.verified:
    ...  # the bytes match — still says nothing about trust
```

## The verifier abstraction: a caller-supplied callable

Verification capability is injected as a
`verification_function: Callable[[bytes, ConstitutionPackageManifestSignature], bool]`
— the **same abstraction the Phase 1 `EvaluationManifestSignatureVerifier`
established**. The callable receives the canonical manifest bytes and the signature
object (which holds only public material), resolves whatever public key it needs (e.g.
from the signature's `public_key_reference`), and returns a `bool`. The Runtime
**never holds, loads, resolves, or manages any key**, calls no external service, and
adds no cryptographic dependency — it stays **cryptographically
implementation-agnostic**.

## Two failure regimes: raise vs. return

- **API misuse → raises `ConstitutionPackageManifestVerificationError`.** A non-manifest
  input (`invalid_manifest`), a non-signature input (`invalid_signature`), or a
  missing/non-callable verification function (`missing_verification_function`) means no
  verification attempt is meaningful, so the call raises.
- **Every actual attempt → returns a result.** The outcome is reported on the result
  object, never raised:

| Situation | `verified` | `error.code` |
|---|---|---|
| Signature matches (callable returns `True`) | `True` | *(none)* |
| Clean cryptographic non-match (callable returns `False`) | `False` | *(none)* |
| Binding precheck fails (identity/policy disagree) | `False` | `binding_mismatch` |
| Manifest cannot be canonicalized | `False` | `canonicalization_failed` |
| Callable raises | `False` | `verification_failed` |
| Callable returns a non-`bool` | `False` | `invalid_verification_result` |

A `verified=True` result **never** carries an error (enforced as an invariant on the
result object).

## Binding precheck before cryptography

Before invoking the callable, the verifier runs a **structural binding precheck**: the
signature's `package_id`, `package_version`, `manifest_id`, and `canonicalization`
must equal the manifest's. On any mismatch it returns `verified=False` with
`binding_mismatch` (the offending field in `error.details["field"]`) and **does not
invoke the callable** — a signature cannot be transferred to a different package or
manifest. (The manifest's `digest_algorithm` and the signature's `algorithm` are
different axes and are not compared.)

## No leaked cryptographic detail

The verifier is algorithm-agnostic (RFC-0008 §22 defers algorithm semantics; the
callable owns the algorithm the signature names). When the callable raises, the result
reports only the **exception type** in `verification_failed`, never the raw message —
so a key path or crypto internal cannot leak through the public API. Canonicalization
reuses the Sprint 59 `ConstitutionPackageManifestCanonicalizer` (never re-serialized
here) and is deterministic across calls.

## What it is not

Verification is **not** trust, **not** authority, **not** issuer legitimacy, **not**
certificate/CRL validation, **not** package validity, and **not** a decision. The
result carries only the signature/package/manifest identity, the algorithm,
`verified`, and an optional `error` — deliberately **no** `trusted` / `authorized` /
`admit` / `decision` / certificate-chain / score field. The verifier resolves no
reference, loads no package, reads no registry, evaluates no issuer authority or trust,
and **mutates neither the manifest nor the signature**.

> **The core distinction (RFC-0008 §22–§23):** a verified signature establishes
> *authenticity* (some key produced these bytes), never *authority* or *trust*.
> Whether the signer is empowered, trusted, in-scope, and unrevoked is an entirely
> separate question for later authority (RFC-0007) and trust (RFC-0010) layers.

## How later layers will consume the result

A later decisioning/trust layer could combine a `verified=True` result with authority
resolution (RFC-0007) and trust-policy evaluation (RFC-0010) to reach an
allow/deny/admit outcome — **out of scope here**. Sprint 62 delivers the byte-match
verification and nothing more, completing the RFC-0008 package integrity chain.
