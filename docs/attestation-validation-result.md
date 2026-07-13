# The Attestation Validation Result

Sprint 39 adds the **Attestation Validation Result**: the typed output shape a
*future* attestation validator will return. It carries the RFC-0009 judgment across
its four separate axes **without performing any of the underlying evaluation**. It
is the attestation-layer analogue of the authority resolution result (Sprint 30).

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as
`AttestationValidationResult`, its reason type `AttestationValidationReason`, and the
axis enum `AttestationStructuralStatus`. The trust axis uses the canonical
`TrustResultStatus` (since Sprint 48; see
[Trust Status Vocabulary Unification](trust-status-unification.md)).
`AttestationTrustStatus` remains importable as a compatibility alias to
`TrustResultStatus`.

```python
result = AttestationValidationResult(
    validation_id="val:0001",
    trace_id="trace:0001",
    attestation_id="att:0001",
    attestation_version="1",
    structural_status=AttestationStructuralStatus.VALID,
    lifecycle_status=AttestationLifecycleStatus.ACTIVE,
    attestor_authority_status=AuthorityStatus.INDETERMINATE,
    trust_status=AttestationTrustStatus.INDETERMINATE,
)
```

## What it is not

Representation, not computation. The result records outcomes some other component
produced; it computes none of them. It does **not** validate an attestation,
compute lifecycle status, evaluate a validity window, process a withdrawal or
supersession claim, verify a signature, resolve attestor authority, apply trust
policy, evaluate a package, or make any decision. It carries **no** aggregate
`valid_attestation` boolean and **no** allow/deny/authorize verdict.

## How it relates to `AttestationValidationInput`

Sprint 38 defined the closed validation *question*; Sprint 39 defines the *answer
shape*. A future validator consumes an `AttestationValidationInput` and produces an
`AttestationValidationResult`, echoing the `validation_id` / `trace_id` and the
judged attestation's `attestation_id` / `attestation_version`.

## The four RFC-0009 axes (kept separate)

RFC-0009 separates attestation judgment across four axes; this result carries them
as four independent status values that are **never** collapsed into one decision:

1. **structural_status** — `AttestationStructuralStatus`: `valid` / `invalid` /
   `indeterminate`.
2. **lifecycle_status** — the Sprint 34 `AttestationLifecycleStatus`: `active` /
   `expired` / `withdrawn` / `superseded` / `indeterminate`.
3. **attestor_authority_status** — the existing `AuthorityStatus` (`active` /
   `expired` / `revoked` / `suspended` / `indeterminate`), carried **verbatim** —
   authority is not re-resolved here.
4. **trust_status** — the canonical `TrustResultStatus`: `trusted` / `not_trusted` /
   `indeterminate`.

An **unassessed axis is `indeterminate`** — each vocabulary has that member, so a
validator that has not evaluated an axis records `indeterminate`, never a guessed
positive value. The axes are independent: a structurally `valid`, `active`,
authority-`active` attestation may still be `not_trusted`.

## structural_status vocabulary

`valid` / `invalid` are the determinate outcomes of a structural check;
`indeterminate` means the check could not be determined from the admitted material.
The enum only names outcomes; nothing here performs a check.

## lifecycle_status vocabulary

The Sprint 34 `AttestationLifecycleStatus`, reused unchanged
(`withdrawn > superseded > expired > indeterminate > active`). The result stores the
value verbatim; it does not compute it from dates or process withdrawal/supersession
claims.

## Attestor-authority status/result policy

The attestor-authority axis is carried as an `AuthorityStatus` value
(`attestor_authority_status`) — the existing model — recorded verbatim. The result
does **not** re-resolve authority; a validator obtains the status from the authority
layer (Sprints 29–33) and records it here. (The richer `AuthorityResolutionResult`
belongs on the *input* side as evidence; the result distils the axis to its status.)

## trust_status vocabulary

`trusted` / `not_trusted` / `indeterminate` — the **canonical `TrustResultStatus`**
(RFC-0010). There is **no trust-policy evaluator** on this axis; nothing here computes
trust. Originally (Sprint 39) this axis used a minimal attestation-scoped placeholder
enum, `AttestationTrustStatus`; Sprint 48 unified it to the canonical
`TrustResultStatus`, and `AttestationTrustStatus` is now only a compatibility alias
(see [Trust Status Vocabulary Unification](trust-status-unification.md)).

## Signature status/result policy

Signature evidence is carried as an optional `signature_verification_result`
(`RuntimeResult`), preserving the Sprint 38 type — an *already-computed* outcome. No
new signature-status enum is introduced, and no signature verification is performed
here. A present, successful signature result is **not** trust and **not**
authorization.

## Reason versus error separation

- A **reason** (`AttestationValidationReason`: `code` / `message` / `details`) is an
  *honest validation condition or indeterminacy* — why an axis is what it is. An
  honest "not valid" or "indeterminate" is a reason.
- An **error** (`RuntimeErrorDetail`) is a *malformed result or a failed evaluation
  process*.

The two are separate fields and never conflated: a non-affirmative but honest
outcome carries reasons, while a broken attempt carries errors.

## Why the result is not a decision

The four axes are deliberately not combined. Whether a `valid`, `active`,
authority-`active`, `trusted` attestation should *authorize* an action composes
these axes with the constitution's verdict, integrity, and policy in a later,
separately reviewed decision phase — not here. This object reports axis outcomes and
nothing decision-shaped.

## Why trusted is not authorization / active is not trust / signature is not trust

- **trusted ≠ authorization** — trust says an attestation is *believed*; authorization
  says an action is *permitted*. Different questions, different layers.
- **active lifecycle ≠ trust** — a live attestation may be untrusted; lifecycle and
  trust are orthogonal axes.
- **signature verified ≠ trust / authorization** — a verified signature establishes
  integrity/origin of bytes, not that the signer is believed or that anything is
  permitted.

## How a future validator may produce this result

A later validator will take an `AttestationValidationInput`, perform — as separate,
reviewed steps — the structural check, lifecycle-status derivation (folding
validity/withdrawal/supersession evidence via the Sprint 37 combiner), consumption
of the carried authority and signature results, and trust evaluation (RFC-0010), and
then populate this result's four axes plus reasons/errors. This object is the fixed,
auditable shape those computations report into.
