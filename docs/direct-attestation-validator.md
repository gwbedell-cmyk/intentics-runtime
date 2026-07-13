# The Direct Attestation Validator

Sprint 40 adds the **Direct Attestation Validator**: the first attestation
*validator behavior*. It consumes one closed `AttestationValidationInput` (Sprint
38) and returns one `AttestationValidationResult` (Sprint 39), mapping the
**admitted input material** into the four RFC-0009 axes. It validates only what is
directly present — it fetches and infers nothing outside the input.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as one symbol,
`DirectAttestationValidator`, a stateless validator with a single method:

```python
result = DirectAttestationValidator().validate(validation_input)
```

## What it is not

The validator reads **only** the input and the `Attestation` inside it. It does
**not** read an `AttestationRegistry` or `AuthorityRecordRegistry`, call
`AttestationQuery`, call `DirectAuthorityResolver` / `CoverageAwareAuthorityResolver`,
resolve authority, verify a signature, compute lifecycle status, evaluate a package,
apply trust policy, read a clock, or make any decision. It emits no
allow/deny/authorize/enforce/escalate and no aggregate `valid_attestation` boolean.

## How it relates to the input and result

It is the function that turns the Sprint 38 *question* into the Sprint 39 *answer*:
`AttestationValidationInput → AttestationValidationResult`. It echoes the
`validation_id` / `trace_id` and the judged attestation's `attestation_id` /
`attestation_version`, and fills the four axes plus reasons.

## How it aligns with RFC-0009 — the four axes it reports

### Structural axis

The input and attestation are already structurally valid by construction, so the
structural axis starts `valid` and is escalated **only** by *admitted expectation*
checks. Escalation precedence is `invalid > indeterminate > valid` — a determinate
invalidity dominates an indeterminacy.

- **expected_subject_type** — present and unequal to `attestation.subject_type` →
  `invalid` (`subject_type_mismatch`); absent → not inferred.
- **expected_claim_type** — present and unequal to `attestation.claim_type` →
  `invalid` (`claim_type_mismatch`); absent → not inferred.
- **subject_reference** — present and its `reference_id` unequal to the
  attestation's `subject_reference.reference_id` → `invalid`
  (`subject_reference_mismatch`). Matched by the **identity sub-field**
  (`reference_id`), the Sprint 36 discipline — a differing `reference_version` still
  matches. Absent → not inferred.
- **declared_purpose** (required) — unequal to `attestation.declared_purpose` →
  `invalid` (`declared_purpose_mismatch`). **Literal equality only** — there is no
  attestation purpose-coverage helper, and this is documented rather than invented.
- **declared_jurisdiction** — if present on the input: attestation has none →
  `indeterminate` (`declared_jurisdiction_missing_on_attestation`); both present and
  unequal → `invalid` (`declared_jurisdiction_mismatch`). Absent on the input → not
  inferred.

Structural `valid` never means trusted, authoritative, or authorized.

### Lifecycle axis

`lifecycle_status` **mirrors** `attestation.lifecycle_status` verbatim. It is never
computed from `validity_start` / `validity_end` / `reference_time` / supporting
attestations / withdrawal or supersession claims / the clock. An `expired` lifecycle
is not a structural invalidity; a `withdrawn` lifecycle is not an authority
revocation.

### Attestor-authority axis

If an `attestor_authority_result` is admitted, the axis is its distilled
`resolved_status`. If none is admitted, the axis is `indeterminate` with reason
`attestor_authority_not_resolved`. Authority is **never** resolved here, and active
attestor authority is not trust. A `revoked` attestor authority is represented on
its axis — it is not collapsed into an automatic deny (there is no decision).

### Trust axis

`trust_status` is always `indeterminate` in this sprint (reason
`trust_not_assessed`): no trust result is admitted by the input model and no RFC-0010
trust policy is applied. Trust is never inferred from structural validity, active
lifecycle, active attestor authority, or a signature.

## Signature result preservation policy

A present `signature_verification_result` is carried **verbatim** onto the result
(Sprint 39 policy). If absent, signatures are not verified and nothing is marked
verified. A signature *reference* on the attestation is not verification.

## Reason versus error policy

- A **reason** (`AttestationValidationReason`) is an honest validation condition,
  mismatch, or indeterminacy.
- An **error** (`RuntimeErrorDetail`) is a malformed result or a failed evaluation
  process.

Mismatches are **reasons**, not exceptions: for a structurally valid closed input,
`errors` stays empty. (A non-`AttestationValidationInput` passed to `validate`
raises `TypeError` at the boundary — that is a caller error, not a result error.)

## Why it does not query registries / resolve authority / verify signatures / apply trust / evaluate packages / authorize

Each is a distinct, separately-reviewed concern deferred by the doctrine. This
sprint delivers the *direct* mapping of already-admitted material into the four axes
so that behavior can be fixed and reviewed first. Registry lookup, authority
resolution, signature verification, trust-policy evaluation (RFC-0010), package
evaluation, and authorization are later steps that *consume* this result (or feed
its inputs) — they are not folded into the direct validator, and the four axes are
never collapsed into an authorization verdict.

## How a future validator may extend this

A richer validator will consume the same closed input and produce the same result
shape, adding — as separate, reviewed steps — lifecycle-status *derivation* (folding
the validity window and admitted withdrawal/supersession supporting attestations via
the Sprint 37 combiner), consumption of a verified signature result, deeper
structural checks, and RFC-0010 trust evaluation. Each reuses the four-axis result;
the direct validator is the base case those layers generalize.
