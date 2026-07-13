# The Trust Evaluation Result

Sprint 45 adds the **Trust Evaluation Result**: the typed output shape a *future*
trust evaluator will return. It is the trust-layer analogue of the attestation
validation result (Sprint 39). It **carries** an RFC-0010 trust outcome and the
evidence a future evaluator considered — **without performing any evaluation**.

## What it is

Two public types (`intentics.runtime`):

- **`TrustEvaluationResult`** — a frozen, structurally validated result carrying one
  `TrustResultStatus` for one policy applied to one attestation judgment, plus the
  considered evidence, reasons, errors, and metadata, with `to_dict()`.
- **`TrustEvaluationReason`** — a structured reason (`code` / `message` / optional
  `details`).

## What it is not

It computes no `trusted` / `not_trusted` / `indeterminate`, evaluates no policy,
applies no accepted filters, applies no positive grants, applies no required-material
rules, applies **no** RFC-0010 precedence, resolves no trust anchor, combines no
results, composes no policies, validates no attestation, verifies no signature,
resolves no authority, evaluates no package, and makes no decision. It **is not the
trust evaluator** — only the shape that evaluator will fill.

## How it relates to `TrustEvaluationInput`

A future trust evaluator will consume a `TrustEvaluationInput` (Sprint 44) and
produce a `TrustEvaluationResult`. The result echoes identity from that question —
`evaluation_id` / `trace_id`, the applied policy's `policy_id` / `policy_version`,
and the judged attestation's `attestation_id` / `attestation_version`.

## How it relates to `TrustPolicy`

The result records *which* policy was applied (by identity) and *what* of that
policy's material a future evaluator considered — matched filters, matched grants,
requirement disposition — but it holds no `TrustPolicy` object and interprets none of
it here.

## How it aligns with RFC-0010

- **Trust result states** are `trusted`, `not_trusted`, `indeterminate`
  (`TrustResultStatus` — the canonical trust-layer vocabulary).
- **Trust precedence** is `not_trusted > indeterminate > trusted` — **documented
  only**; this object applies no precedence and combines no results.

## Trust result states

`trust_status` is a `TrustResultStatus`. The Sprint 39 `AttestationTrustStatus`
placeholder is **not** used here.

## `matched_filters` policy

Opaque tokens naming the accepted filters a future evaluator **considered matched**.
Represented, not computed — this sprint applies no accepted filters.

## `matched_grants` policy

Opaque tokens naming the positive trust grants a future evaluator **considered
matched**. Represented, not computed — this sprint applies no grants.

## Requirements field policy

Three opaque-token collections, all represented and none computed here:

- `satisfied_requirements` — required material considered **present and passing**.
- `unsatisfied_requirements` — required material considered **present and failing**.
- `unresolved_requirements` — required material considered **missing or unresolved**.

## `considered_trust_anchors` policy

Opaque `TrustAnchorReference` locators a future evaluator **considered**. Represented,
**never resolved** — matching or dereferencing an anchor is a later concern.

## Reason vs. error separation

- A **reason** (`TrustEvaluationReason`) is an honest trust condition, mismatch,
  missing material, or indeterminacy — *why* the status is what it is.
- An **error** (`RuntimeErrorDetail`) is a malformed result or a failed evaluation
  process.

An honest `not_trusted` or `indeterminate` is a **reason**, never an error. The two
are carried in distinct, differently-typed fields.

## Why the result is not trust evaluation itself

The object records outcomes some other component produced; it derives none of them.
Fixing this output shape before the evaluator exists lets the evaluator be designed
and reviewed against a stable contract — the same pattern the attestation layer used
(Sprint 39 result → Sprint 40 validator).

## Why `trusted` is not authorization

Trust answers *may this material be trusted?* — not *is this actor permitted to act?*
A `trusted` status authorizes nothing; authorization is a separate, later concern.

## Why grant presence is not authorization

A `matched_grant` records that a policy's positive grant was considered matched. It
is trust evidence, not a permission; it grants no authority and authorizes nothing.

## Why trust-anchor presence is not trust or authorization

A `considered_trust_anchor` is an opaque locator the evaluator looked at — nothing is
resolved, so its presence yields neither trust nor authorization. Per the Sprint 41
ruling, anchors and grant references are opaque; presence is never trust.

## Why `TrustResultStatus` and `AttestationTrustStatus` are not unified here

`TrustResultStatus` is the canonical RFC-0010 trust-layer vocabulary; the Sprint 39
`AttestationTrustStatus` remains an untouched attestation-scoped placeholder.
Unification is deferred to a later dedicated sprint once the trust-evaluator surface
is clearer (Sprint 41 CTO ruling). This result uses `TrustResultStatus` and leaves
the placeholder alone.

## How a future trust evaluator may produce this result

A future evaluator will take a `TrustEvaluationInput`, apply the documented family
semantics — closed filters → `not_trusted` on out-of-filter values, absent grants →
`indeterminate`, required material missing → `indeterminate` / failing →
`not_trusted` — combine per the RFC-0010 precedence, and record the resulting
`TrustResultStatus`, the considered filters/grants/requirements/anchors, and honest
reasons into this result. This sprint provides only the shape it will fill.
