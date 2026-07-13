# The Attestation Validation Input

Sprint 38 adds the **Attestation Validation Input**: the closed, explicit input
structure that a *future* attestation validator will consume. It is the
attestation-layer analogue of the authority resolution input (Sprint 29) — it
defines the validation *question*, not the answer.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as one symbol,
`AttestationValidationInput`, a frozen, structurally-validated object binding the
attestation under review to the expectations it is checked against and the
supporting material admitted for it.

```python
inp = AttestationValidationInput(
    validation_id="val:0001",
    trace_id="trace:0001",
    attestation=attestation,
    declared_purpose="purpose:onboarding",
    expected_subject_type=AttestationSubjectType.AUTHORITY_RECORD,
)
```

## What it is not

The input answers no validation question. It does **not** validate the attestation,
compute lifecycle status, evaluate a validity window, process a withdrawal or
supersession claim, apply lifecycle precedence, canonicalize or verify a signature,
resolve attestor authority, apply trust policy, evaluate a package, or make any
decision. A structurally valid attestation carried here is neither *trusted* nor
*authoritative*.

## How it relates to `Attestation`, `AttestationRegistry`, and `AttestationQuery`

The input carries a Sprint 34 `Attestation` (and optional supporting `Attestation`
objects). A caller typically obtains those by querying an `AttestationRegistry`
(Sprint 35) with an `AttestationQuery` (Sprint 36) — candidate selection — and then
assembles this closed input for the specific attestation to be validated. The
registry and query are *outside* the closed input; the validator sees only what is
placed in the input.

## Why closed validator input is required

Validation must be a pure function of an explicit input. If a validator could read
arbitrary registries, application state, the network, files, a clock, or hidden
context, its result would depend on ambient state and could not be reproduced or
audited. This object is the *only* thing a validator is meant to read: it admits
only what the caller supplies and infers nothing from missing data.

## Required fields

- `validation_id` — stable identifier of this validation question;
- `trace_id` — the request/trace identifier this question belongs to;
- `attestation` — the `Attestation` under review;
- `declared_purpose` — the purpose the attestation is checked for.

## Optional supporting-material fields

- `declared_jurisdiction` — jurisdiction token the check is scoped to;
- `subject_reference` — an expected `AttestationSubjectReference`;
- `expected_subject_type` / `expected_claim_type` — expected RFC-0009 closed-vocab
  values (unsupported values fail structurally);
- `attestor_authority_result` — an already-computed `AuthorityResolutionResult`;
- `signature_verification_result` — an already-computed `RuntimeResult`;
- `reference_time` — an optional as-of instant;
- `supporting_attestations` — optional supporting `Attestation` objects;
- `metadata` — descriptive string-to-string metadata.

### Pre-computed results are data

`attestor_authority_result` and `signature_verification_result` are outcomes
produced by *other* layers and passed in. Carrying an `AuthorityResolutionResult`
does **not** resolve authority here; carrying a `RuntimeResult` does **not** verify
a signature here. The input neither performs nor re-interprets them — a later
validator does. This keeps the closed-input discipline: authority resolution
(Sprints 29–33) and signature verification happen outside, and their results enter
validation only through this object. These use existing Runtime result types rather
than new ones.

## Supporting-attestation policy

Supporting attestations are **preserved verbatim and in order**. The input selects
none of them, deduplicates none, and interprets none — they are admitted material a
validator may later reason over (e.g. a cited withdrawal or supersession
attestation). Ordering is preserved exactly as supplied.

## Duplicate supporting-attestation policy

Duplicates are **preserved**, not rejected. The input is a faithful carrier of what
the caller admitted; deciding whether a duplicate matters is a validator concern,
not the input's. (This mirrors the authority resolution input's
duplicate-candidates policy.)

## `reference_time` policy

`reference_time` is **optional** (RFC-0009 does not require it). If present it must
be timezone-aware. It is **input data only** — the Runtime never calls the clock to
fill it, and this sprint computes no lifecycle status from it. An absent
`reference_time` stays absent; it is never guessed.

## Why this sprint does not validate / verify / resolve / apply trust

Per the doctrine (one module at a time), this sprint delivers the *input shape*
only, so the closed contract a validator consumes can be fixed and reviewed before
any validation logic exists. Attestation **validation** — checking structural
validity against expectations, deriving lifecycle status, verifying signatures,
resolving the attestor's authority, and applying trust — is a distinct, later,
separately reviewed step. Defining the question is not answering it.

## How future attestation validation modules may consume this object

A later validator will take an `AttestationValidationInput` as its closed input and
produce a typed result, adding — as separate, reviewed steps — structural-validity
checks against the expected subject/claim types, lifecycle-status derivation (from
`reference_time`, the validity window, and supporting withdrawal/supersession
attestations, folded via the Sprint 37 lifecycle combiner), consumption of the
carried `attestor_authority_result` and `signature_verification_result`, and trust
evaluation (RFC-0010). This object supplies the closed, auditable question those
layers answer.
