# The Direct Trust Policy Evaluator

Sprint 47 adds the **Direct Trust Policy Evaluator**: the first trust *evaluator
behavior*. It consumes one closed `TrustEvaluationInput` (Sprint 44) and returns one
`TrustEvaluationResult` (Sprint 45), mapping the **admitted policy and material** into
an RFC-0010 `TrustResultStatus` via the documented family semantics. It is the
trust-layer analogue of the direct attestation validator (Sprint 40).

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as one symbol,
`DirectTrustPolicyEvaluator`, a stateless evaluator with a single method:

```python
result = DirectTrustPolicyEvaluator().evaluate(evaluation_input)
```

## What it is not

The evaluator reads **only** the input and the objects inside it. It does **not** read
a `TrustPolicyRegistry` / `AttestationRegistry` / `AuthorityRecordRegistry`, call
`TrustPolicyQuery` / `AttestationQuery`, resolve a trust anchor, resolve a
`trusted_issuer` / `trusted_attestor` / `trusted_authority_reference`, validate an
attestation, verify a signature, resolve authority, evaluate a package, compose
multiple policies, read a clock, or make any decision. It emits no
allow/deny/authorize/enforce/escalate.

## How it relates to `TrustEvaluationInput` and `TrustEvaluationResult`

It is the function that turns the Sprint 44 *question* into the Sprint 45 *answer*:
`TrustEvaluationInput → TrustEvaluationResult`. It uses **only the direct
`TrustEvaluationInput` fields** — it never re-derives a value from the optional
attestation. It echoes identity (`evaluation_id` / `trace_id`, the policy's
`policy_id` / `policy_version`, the judged attestation's `attestation_id` /
`attestation_version` from the carried validation result) and fills the trust status
and evidence.

## How it aligns with RFC-0010

Nothing is trusted by default. Evaluation begins from a **provisional `trusted`** that
every check can only hold back, reconciled with the Sprint 46
`combine_trust_result_statuses` under the precedence `not_trusted > indeterminate >
trusted`.

## Accepted filter semantics (closed gates)

For each `accepted_*` policy collection checked against a direct input value:

- **Missing collection** → the filter does not constrain.
- **Present, input value in the set** → records a matched filter (e.g.
  `accepted_purpose`).
- **Present, input value outside the set** (including a present-but-empty set, which
  accepts nothing) → `not_trusted` with a `*_mismatch` reason.
- **Present, input value missing** → `indeterminate` with a `*_input_missing` reason.

Filters: `accepted_purposes` vs `declared_purpose`; `accepted_jurisdictions` vs
`declared_jurisdiction`; `accepted_subject_types` vs `subject_type`;
`accepted_claim_types` vs `claim_type`; `accepted_scopes` vs `claim_scope` (literal
structural equality).

## Positive trust grant semantics

Grants are **required** for `trusted`. Categories: `trusted_issuers` (vs
`issuer_reference`), `trusted_attestors` (vs `attestor_reference`),
`trusted_authority_references` (vs `attestor_authority_reference`) — all literal
string membership — and `trust_anchors` (vs admitted `trust_anchor_references`, by
**full `TrustAnchorReference` structural equality**). A match records a matched grant
(opaque token) and, for anchors, populates `considered_trust_anchors`.

- **No grant category on the policy** → `indeterminate` (`no_positive_grant_category`)
  — nothing is trusted by default.
- **Categories present but none match** → `indeterminate`
  (`no_positive_grant_matched`) — the **absence** of a grant is never `not_trusted`.

References and anchors are **never resolved**; a match is a structural/string
comparison of admitted values.

## Required material semantics

Each `require_*` flag is checked against **admitted material only**:

- present-and-passing → **satisfied** requirement token;
- present-and-failing → **`not_trusted`** with an unsatisfied token and reason;
- missing/unresolved → **`indeterminate`** with an unresolved token and reason.

Specifics: `require_signature_verification` reads the admitted `RuntimeResult`
(`SUCCESS` → satisfied, `FAILURE` → unsatisfied, missing → unresolved; no
verification performed). `require_attestor_authority` reads
`attestation_validation_result.attestor_authority_status` (`active` → satisfied;
`revoked`/`suspended`/`expired` → unsatisfied; `indeterminate` → unresolved; no
authority resolution). `require_active_lifecycle` reads `lifecycle_status` (`active`
→ satisfied; `expired`/`withdrawn`/`superseded` → unsatisfied; `indeterminate` →
unresolved; no date computation). `require_structural_validity` reads
`structural_status` (`valid` → satisfied; `invalid` → unsatisfied; `indeterminate`
→ unresolved). `require_declared_purpose` / `require_declared_jurisdiction` check the
presence of the direct input field.

## Trust status production rules

Reconciled by precedence:

- Any accepted-filter failure **or** any unsatisfied requirement → `not_trusted`.
- Else any unresolved requirement, any missing required filter input, no grant
  category, or no grant matched → `indeterminate`.
- Filters pass **and** requirements satisfied **and** at least one grant matches →
  `trusted`.

## Use of `TrustResultStatusCombiner`

Every check appends an internal `TrustResultStatus` (seeded with a provisional
`trusted`); the final status is `combine_trust_result_statuses(...)` over them. This
reuses the Sprint 46 precedence rather than re-deriving it, so a filter failure or
unsatisfied requirement dominates a grant match automatically.

## Evidence-token policy

`matched_filters`, `matched_grants`, `satisfied_requirements`,
`unsatisfied_requirements`, and `unresolved_requirements` hold **opaque
evaluator-defined string tokens** (e.g. `accepted_purpose`, `trusted_issuer`,
`require_active_lifecycle`) — no closed enum, per the Sprint 45 ruling.

## `considered_trust_anchors` policy

When the policy declares a `trust_anchors` grant category, every admitted
`trust_anchor_references` value is recorded in `considered_trust_anchors` (as
`TrustAnchorReference` objects) — considered, **never resolved**. A considered anchor
is not trust unless it also matches as a positive grant.

## Reason vs. error separation

Mismatches, missing material, unmatched grants, and indeterminacy are **reasons**
(`TrustEvaluationReason`). `errors` (`RuntimeErrorDetail`, malformed-result /
failed-process) stay empty for a valid closed input; a non-`TrustEvaluationInput`
passed to `evaluate` raises `TypeError` at the boundary (a caller error, not a result
error).

## Why it does not query registries / resolve anchors / validate / verify / resolve authority / evaluate packages / compose / authorize

Each is a distinct, separately-reviewed concern deferred by the doctrine. This sprint
delivers the *direct* single-policy evaluation over already-admitted material. Registry
lookup, query, trust-anchor resolution, attestation validation, signature
verification, authority resolution, package evaluation, and multi-policy composition
either feed this evaluator's input or consume its result — they are not folded in. A
`trusted` result is not authorization; a `not_trusted` result is not an enforcement
denial.

## Why `TrustResultStatus` and `AttestationTrustStatus` are not unified here

`TrustResultStatus` is the canonical RFC-0010 trust-layer vocabulary; the Sprint 39
`AttestationTrustStatus` remains an untouched attestation-scoped placeholder.
Unification is deferred to a later dedicated sprint (Sprint 41 CTO ruling). The
evaluator uses `TrustResultStatus` only.

## How future multi-policy composition may consume `TrustEvaluationResult`

A future composition module will run this evaluator per applicable policy and fold the
per-policy `trust_status` values with `combine_trust_result_statuses` under the same
RFC-0010 precedence (and may aggregate the evidence collections). This evaluator
produces one result per policy; combining across policies is deferred.
