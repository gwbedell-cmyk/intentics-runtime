# Trust Result Status Combination

Sprint 46 adds **pure RFC-0010 trust result status combination**: deterministic
helpers for comparing and combining already-known `TrustResultStatus` values under
the RFC-0010 precedence. It is the trust-layer analogue of the authority status
combination (Sprint 27) and the attestation lifecycle status combination (Sprint 37).

## What it is

Three public functions (`intentics.runtime`):

- **`compare_trust_result_statuses(first, second)`** → `int` — positive if `first`
  dominates, negative if `second` dominates, `0` if equal.
- **`dominant_trust_result_status(first, second)`** → `TrustResultStatus` — the
  higher of two by precedence.
- **`combine_trust_result_statuses(statuses)`** → `TrustResultStatus` — folds a
  sequence into the single dominant status.

## What it is not

Combination is **not evaluation**. These helpers operate on trust status *values* a
caller already holds. They do **not** evaluate a trust policy, apply accepted
filters, apply positive trust grants, apply required-material rules, resolve a trust
anchor, compose policies, validate an attestation, verify a signature, resolve
authority, evaluate a package, or make any decision. They inspect no
`TrustPolicy`, `TrustEvaluationInput`, or `TrustEvaluationResult`, and consult no
registry or clock. The inputs are statuses; the output is one of the same statuses.

## How it aligns with RFC-0010

### Trust result states

`trusted`, `not_trusted`, `indeterminate` (`TrustResultStatus` — the canonical
trust-layer vocabulary).

### Trust precedence

```
not_trusted  ►  indeterminate  ►  trusted
```

Any `not_trusted` dominates; `indeterminate` dominates `trusted`. A trusted
conclusion is never reached while any input is unresolved (`indeterminate`) or
negative (`not_trusted`).

## Empty-sequence behavior

`combine_trust_result_statuses([])` returns **`indeterminate`**. With no statuses to
combine there is nothing to determine trust from, so the honest result is
`indeterminate` — never a fabricated `trusted`. RFC-0010 does not specify otherwise,
and this matches the meaning of `indeterminate` and the never-guess doctrine (the
same choice the authority and lifecycle combiners make).

## Invalid-status behavior

A non-`TrustResultStatus` argument raises `TypeError` (clearly, naming the offending
position). A non-sequence passed to `combine_trust_result_statuses` raises
`TypeError`; a bare string is rejected (not treated as a sequence of characters). The
Sprint 39 `AttestationTrustStatus` placeholder — a distinct enum — is **not** accepted.

## Why trust status combination is not trust evaluation

Folding known statuses by precedence answers "given these outcomes, what is the
dominant one?" — not "is this material trusted?". Producing the statuses (from
policies, filters, grants, requirements, anchors, attestations) is the future
evaluator's job; this helper only orders results the caller already has.

## Why precedence does not apply policies, filters, grants, requirements, or anchors

The helper never reads a policy or its filters/grants/requirements, and never
resolves an anchor. It takes `TrustResultStatus` values in and returns one out; there
is no policy material in its inputs to apply.

## Why `trusted` is not authorization

Trust answers *may this material be trusted?* — not *is this actor permitted to act?*
A combined `trusted` status authorizes nothing; authorization is a separate, later
concern.

## Why `not_trusted` is not an enforcement decision

A combined `not_trusted` status is a trust outcome, not a denial. It enforces
nothing, blocks nothing, and rejects no request — enforcement/decisioning is a
separate, later layer.

## Why `TrustResultStatus` and `AttestationTrustStatus` are not unified here

`TrustResultStatus` is the canonical RFC-0010 trust-layer vocabulary; the Sprint 39
`AttestationTrustStatus` remains an untouched attestation-scoped placeholder.
Unification is deferred to a later dedicated sprint (Sprint 41 CTO ruling). These
helpers operate only on `TrustResultStatus`.

## How future trust evaluators or composition modules may consume this helper

A future trust evaluator will compute per-axis or per-check `TrustResultStatus`
values (closed filters → `not_trusted`, absent grants → `indeterminate`, requirements
→ `indeterminate`/`not_trusted`) and fold them with `combine_trust_result_statuses` to
reach one policy outcome. A future multi-policy-composition module will similarly fold
per-policy statuses. Both reuse this precedence rather than re-deriving it — exactly
as the authority-resolution and attestation-validation layers reuse their status
combiners.
