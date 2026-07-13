# The Evaluation Manifest Signature Verifier

Sprint 24 adds the **Evaluation Manifest Signature Verifier**: a controlled
verification operation that checks whether an `EvaluationManifestSignature`
(Sprint 22) verifies against the canonical form of an `EvaluationRecordManifest`
(Sprint 21), using a **caller-supplied verification callable**. It answers exactly
one question — *does this signature verify against this canonical manifest payload
under the supplied verification function?* — and returns a structured result.

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `EvaluationManifestSignatureVerifier` | `verify(manifest, signature, *, verification_function) -> …VerificationResult` |
| `EvaluationManifestSignatureVerificationResult` | the structured outcome (identity, algorithm, `verified`, optional `error`) |
| `EvaluationManifestVerificationError` | structured error raised when verification cannot be *attempted* |

The flow is: **validate inputs → binding precheck → canonicalize → call the
caller's `verification_function(bytes, signature) -> bool` → report the outcome**.

## What it is not

Signature verification is **not attestation**, **not trust**, **not constitutional
legitimacy**, and **not a decision**. The verifier:

- does **not** vouch for what a record *means* (that is attestation);
- does **not** assign a signer a trust level, nor claim any authority of its own;
- does **not** generate, store, load, rotate, or discover keys, and makes **no**
  external key-service call;
- does **not** read the constitutional verdicts inside the record, and evaluates
  no rule or constitution;
- emits **no** allow/deny/authorize/compliant/legitimacy/enforce/escalate,
  aggregate-verdict, summary-count, or score surface.

It answers only whether a signature verifies against a canonical payload. What that
*means* — whether the signer is trusted, whether the record is legitimate — is a
separate, higher, later concern.

## Why verification follows signing

Verification is the counterpart of signing: Sprint 23 *produced* signature material
over the canonical manifest bytes; Sprint 24 *checks* it. Only once a signature
object and the canonical payload both exist is there something to verify. Building
verification last also keeps the producing and checking sides cleanly separated.

## Why verification uses canonical manifest serialization

A signature is only meaningful over a fixed byte payload. To check it, the verifier
must reconstruct **exactly** the bytes that were signed — so it re-derives them
through the Sprint 21 `EvaluationManifestCanonicalizer`, never an ad-hoc encoding.
This guarantees the verifier checks the signature against the same payload the
signer signed.

## Verification callable policy

The caller supplies a `verification_function: Callable[[bytes, EvaluationManifestSignature], bool]`.
It receives the canonical payload and the signature object — which holds only public
material (value, algorithm, and optional signer/public-key *references*, never key
bytes; guaranteed by Sprint 22) — and returns a `bool`. **This is deliberately
callable-based to keep all key management out of the Runtime.** The callable resolves
whatever public key it needs (e.g. from the signature's `public_key_reference`)
through the caller's own key infrastructure and performs the cryptographic check
entirely outside the Runtime. The verifier never generates, holds, or sees a key.

## Binding precheck policy

**Before** any cryptographic verification, the verifier checks that the signature
actually binds to the manifest — that all four identity/policy fields agree:

- signature `manifest_id` == manifest `manifest_id`;
- signature `record_id` == manifest `record_id`;
- signature `trace_id` == manifest `trace_id`;
- signature `canonicalization` == manifest `canonicalization`.

If any differ, the verifier returns `verified=False` with a `binding_mismatch`
error detail (naming the offending field) and **never invokes the callable**. A
signature for a different manifest/record/policy is not "cryptographically false"
— it simply does not apply here — so failing fast, before crypto, is both correct
and cheaper.

## Failure semantics — what raises vs. what is reported on the result

The verifier draws a deliberate line:

- **API misuse raises** `EvaluationManifestVerificationError` (a structured error
  carrying a `RuntimeErrorDetail`): an input that is not an
  `EvaluationRecordManifest` (`invalid_manifest`), one that is not an
  `EvaluationManifestSignature` (`invalid_signature`), or a missing verification
  callable (`missing_verification_function`). No verification attempt is meaningful,
  so no result is produced.
- **Every actual attempt returns a result.** The result's `error` field is present
  when the attempt could not complete cleanly, and absent on a clean outcome.

This keeps "you called it wrong" (exception) distinct from "here is what
verification found" (result).

### False-signature policy

A callable that returns `False` yields a **clean** `verified=False` result with
**no** error detail — the signature was checked and is invalid. This is an outcome,
not an error, and is never raised.

### Callable-error policy

A callable that **raises** yields `verified=False` with a `verification_failed`
error detail (the exception message is attached); a callable that returns a
non-`bool` yields `verified=False` with `invalid_verification_result`. A
canonicalization failure similarly yields `verified=False` with
`canonicalization_failed` (the callable is not invoked). In all three the outcome is
reported on the result, not raised — verification was attempted but could not
complete, which the `error` detail records.

### Algorithm policy

The verifier is **algorithm-agnostic**: it does not filter or interpret the
signature's `algorithm`. The supplied callable is responsible for whatever algorithm
the signature names, so there is no `unsupported_algorithm` path here.

## The verification result

`EvaluationManifestSignatureVerificationResult` binds `signature_id`,
`manifest_id`, `record_id`, `trace_id`, and `algorithm`, reports `verified`
(true/false), and carries an optional `error` (`RuntimeErrorDetail | None`). A
structural invariant holds: a `verified=True` result must not carry an error. It
contains **no** attestation result, trust decision, signer trust level, verifier
authority claim, constitutional decision, aggregate verdict, summary count, score,
or allow/deny/authorize/compliant/legitimacy/enforce/escalate field.

## Why this sprint avoids key management

Key generation, storage, rotation, and discovery are large, security-critical
concerns with their own trust model. Folding them into a verification operation
would bloat its scope and risk drawing secret material into Runtime objects. The
callable interface delegates all of that to the caller, so the Runtime's
verification surface stays tiny and key-free.

## Why signature verification is not attestation

Attestation is a stronger claim — an authority vouching, under a trust framework,
for what a record *means*. Verifying a signature only confirms that some holder of a
key produced it over these exact bytes. The verifier makes no meaning claim.

## Why signature verification is not trust

A valid signature says *who* signed (by key), not *whether that signer should be
believed*. Trust — deciding a signer is authoritative — is policy the verifier does
not hold. It reports `verified=True/False`; it never assigns a trust level.

## Why signature verification is not constitutional decisioning

The verifier never reads `record.result.outcomes`; it checks a signature over
canonical manifest bytes. It composes nothing, aggregates nothing, and produces no
allow/deny/authorize outcome. Producing a decision is a later, separately-reviewed
layer.

## How future attestation / trust / verifier modules may consume this result

- an **attestation/trust** layer could take a `verified=True` result plus a trust
  policy (which signers/keys are authoritative) and derive a *trust* conclusion —
  **out of scope here**;
- a higher **verifier** (RFC-0004) could combine signature verification with
  integrity/replay/revocation checks into a `VerificationResult` — **out of scope
  here**;
- audit tooling could log verification results alongside records.

None of those exist yet. Sprint 24 delivers the signature-verification operation and
nothing more.
