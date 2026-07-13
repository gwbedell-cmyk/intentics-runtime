# The Authority Resolution Result

Sprint 30 adds the **Authority Resolution Result**: the typed output shape a
*future* authority resolver will return. It is the counterpart to the Sprint 29
`AuthorityResolutionInput` — the input seals the question, this result shapes the
answer. It performs **no** resolution and makes **no** decision.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as two symbols:

| Symbol | Role |
|---|---|
| `AuthorityResolutionResult` | the immutable container for a resolver's answer |
| `AuthorityResolutionReason` | a structured reason (`code`/`message`/`details`) for a non-affirmative outcome |

`AuthorityResolutionResult` echoes the demand it answers and carries the answer:

| Field | Obligation | Meaning |
|---|---|---|
| `resolution_id` | required | identifier of the resolution question answered |
| `trace_id` | required | the request/trace this answer belongs to |
| `subject_principal_id` | required | the demand's subject (RFC-0007 §9 identity) |
| `required_purpose` | required | the purpose authority was demanded for (§13) |
| `resolved_status` | required | an RFC-0007 `AuthorityStatus` (`active`/`expired`/`revoked`/`suspended`/`indeterminate`) |
| `required_scope` | optional | the demanded scope (§12), if any |
| `required_jurisdiction` | optional | the demanded jurisdiction (§15), if any |
| `matched_authority_records` | optional (default empty) | the records the status was drawn from |
| `unresolved_reasons` | optional (default empty) | why the outcome is indeterminate/negative (§27–§28) |
| `error` | optional | a `RuntimeErrorDetail` for a malformed resolution *attempt* |
| `metadata` | optional | descriptive string-to-string metadata |

It offers `to_dict()` and validates every field structurally.

## Why result shape is not resolver behavior

This object only *carries* a resolver's answer; it does not produce one. The
`resolved_status` and any matched records are **supplied by the caller** (later, the
resolver). Fixing the output shape first — in isolation, before the resolver —
lets its structure and invariants be reviewed independently, exactly as the Sprint
29 input was fixed before any resolver consumes it. The result computes no status,
applies no precedence, and resolves nothing.

## Resolved status states

`resolved_status` is one of the RFC-0007 §20.1 states: `active`, `expired`,
`revoked`, `suspended`, `indeterminate`. The result *represents* the status the
resolver reports; it never derives it. A non-`AuthorityStatus` value fails clearly.

## Matched authority record policy

Matched records are **preserved verbatim, in order, without mutation** — all
versions are kept, none selected or collapsed. The per-status policy is a
**structural coherence invariant** (not status computation):

- **`indeterminate`** — `matched_authority_records` **may be empty**. No covering
  grant may have been located (RFC-0007 §27, `no_covering_grant`); an empty match
  set is the honest shape of "could not determine."
- **determinate statuses** (`active` / `expired` / `revoked` / `suspended`) — must
  cite **at least one** matched record. A determinate authority conclusion is drawn
  from specific records/facts (RFC-0007 §8), so the result must name the record(s)
  it was drawn from. Supplying a determinate status with an empty match set is a
  `ValueError`.

This mirrors the `RuntimeResult` FAILURE↔error invariant: it checks that the
*supplied* status and records are coherent; it never computes or second-guesses the
status. (The caller owns the status; the result just refuses to carry an obviously
incoherent pairing.)

## Unresolved reason policy

`unresolved_reasons` is an optional tuple of `AuthorityResolutionReason`, each a
machine-readable `code` plus human `message` (and optional string `details`). A
*reason* explains a determined outcome — most often an `indeterminate` result
(RFC-0007 §27: `no_covering_grant`, `broken_chain`, `unestablished_boundary`,
`not_yet_active`) or a conflict (§28: `conflicting_records`).

A reason is deliberately **not** an error. An `indeterminate` outcome is an honest
non-answer, not a failure — so it is explained by *reasons*, while a malformed
resolution *attempt* is carried separately in the `error` field as the existing
`RuntimeErrorDetail`. The container does not tie reasons to a particular status
(they are optional explanatory data), but they are typically populated for
indeterminate/negative outcomes.

## What it is not

By construction the result carries **no** trust status, attestation status,
constitutional decision, allow/deny/authorize/enforce/escalate field, score, or
aggregate legitimacy field — and exposes no method for any of them. It also:

- does **not** resolve authority, or select/collapse/supersede versions;
- does **not** evaluate delegation chains, or check revocation;
- does **not** compute `active`/`expired`/`revoked`/`suspended`/`indeterminate`,
  or apply the RFC-0007 §20.3 status precedence;
- does **not** apply trust policy, validate attestations, or evaluate packages;
- does **not** mutate matched records.

A matched `active` record is neither *trusted* (a trust-policy concern, RFC-0007
§25 / RFC-0010) nor *authorized* (a decisioning concern, §26). This object carries
an authority answer only; consuming it to reach a trust or authorization outcome is
a later, separately reviewed layer.

## How it relates to AuthorityResolutionInput

The result is the output counterpart of the Sprint 29 input. It echoes the same
demand fields (`resolution_id`, `trace_id`, `subject_principal_id`,
`required_purpose`, optional `required_scope` / `required_jurisdiction`) so an
answer can be matched back to its question, and adds the answer fields
(`resolved_status`, `matched_authority_records`, `unresolved_reasons`, `error`). A
future resolver consumes an `AuthorityResolutionInput` and produces an
`AuthorityResolutionResult`.

## How future authority-resolution modules may produce this result

A future resolver (RFC-0007 §8 layer 3; RFC-0011) will consume an
`AuthorityResolutionInput`, apply the resolution semantics this layer refuses to —
version supersession (§22), chain assembly/attenuation (§16–§17),
revocation/suspension facts (§19), temporal evaluation (§18), and §20.3 status
combination (via `combine_authority_statuses`) — and then **populate** an
`AuthorityResolutionResult`:

- setting `resolved_status` to the combined status, citing the
  `matched_authority_records` it was drawn from (non-empty for a determinate
  status);
- attaching `unresolved_reasons` for an `indeterminate` or conflicting outcome
  (§27–§28), and an `error` only if the attempt itself was malformed.

Sprint 30 fixes only the shape of that answer; it takes no step toward resolution
itself.
