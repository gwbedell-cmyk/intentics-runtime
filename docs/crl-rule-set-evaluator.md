# The CRL Rule Set Evaluator

Sprint 15 adds the **CRL Rule Set Evaluator**: it evaluates a whole
`CRLRuleSet` (Sprint 11) against a single closed RFC-0006
`ConstitutionalEvaluationInput` (Sprint 12) and returns the **ordered per-rule
results**. Each rule is evaluated by the existing single-rule evaluator
(Sprints 13–14), so every rule keeps its own RFC-0005 verdict or its own
structured error. It evaluates a *collection*; it does **not** decide anything.

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `CRLRuleSetEvaluator` | `evaluate(rule_set, evaluation_input) -> CRLRuleSetEvaluationResult` |
| `CRLRuleSetEvaluationResult` | the trace id + ordered tuple of per-rule outcomes |
| `CRLRuleEvaluationOutcome` | one rule's outcome: a verdict **or** a structured error |

## What it is not

The rule-set evaluator runs each rule and **preserves** the results. It is **not**:

- a **constitution evaluation** — it composes nothing across a constitution's
  constraints, boundaries, or requirements (RFC-0003);
- a **verifier** — no NAct/LegitimacyContext adjudication, no `μ`/`ξ` scores;
- a **decision** — it produces no allow / deny / authorize / enforce / escalate
  outcome, and no single aggregate answer.

It deliberately does **not** aggregate the per-rule verdicts into one result.
Combining many rules' results into a decision — under a constitution's structure —
is a later, separately-reviewed layer. Evaluating a set of rules is not deciding
anything about them.

## How it uses the Sprint 13–14 single-rule evaluator

The rule-set evaluator holds a `CRLPrimitiveEvaluator` and calls its `evaluate`
on each rule. It adds **no** evaluation semantics of its own: every verdict — and
every missing-fact, type-mismatch, and UNKNOWN-absorbing composition behaviour —
comes unchanged from Sprints 13–14. The per-rule success outcome carries the very
`CRLEvaluationResult` the single-rule evaluator returns.

## Per-rule result semantics

Each rule contributes exactly one `CRLRuleEvaluationOutcome`, which carries the
rule's `rule_id` / `rule_version` and **exactly one** of:

- `result` — the rule's `CRLEvaluationResult` (its `granted` / `not_granted` /
  `indeterminate` verdict), when evaluation succeeded; or
- `error` — a structured `RuntimeErrorDetail`, when the rule was malformed or used
  an unsupported operator/version.

`outcome.succeeded` distinguishes the two. The rule identity is carried on the
outcome directly so it is available even in the error case (where there is no
verdict to read it from).

## Error handling policy — collect-all-errors

Every rule in the set is evaluated. A rule that raises `CRLEvaluationError`
(malformed rule, unsupported operator, unsupported `crl_version`) contributes an
**error outcome** carrying its structured `RuntimeErrorDetail`, and evaluation
continues with the remaining rules. One malformed rule never aborts the set and
never hides the results of the others.

This is preferred over fail-fast because the rule-set evaluator is *descriptive*:
its job is to report what every rule says, and a caller inspecting a set is best
served by a complete, per-rule picture rather than the first failure. (Argument
misuse — passing a non-`CRLRuleSet` or a non-`ConstitutionalEvaluationInput` — is
a programming error and still raises `TypeError` immediately; collect-all applies
only to per-rule CRL evaluation errors.)

**A malformed/unsupported rule is never converted into `indeterminate`**
(RFC-0005 §17). An error outcome carries *no* verdict at all — not `indeterminate`.
`indeterminate` is a constitutional truth-state (an unresolved but well-formed
rule over incomplete facts); a malformed rule is not a truth-state, it is an error.
Collapsing the two would corrupt the meaning of `indeterminate`.

## Ordering policy — insertion order

Outcomes are returned in the rule set's insertion / listing order
(`CRLRuleSet.rules()`). RFC-0005 and RFC-0006 impose no evaluation order on a set
of independent rules — each rule is evaluated in isolation against the same closed
input, so order does not affect any verdict — but a **deterministic, predictable**
order is valuable for callers, diffs, and tests. Preserving the storage order is
the least surprising choice and invents no policy.

## Purity / no-timestamp decision

Like the single-rule result, `CRLRuleSetEvaluationResult` carries **no
timestamp**. Rule-set evaluation is a pure function of `(rule_set, input)`: it
reads no clock, performs no I/O, uses no randomness, and mutates neither the rule
set, the rules, nor the input. Adding a creation timestamp would break that purity
and make results non-reproducible, so it is deliberately omitted — consistent with
the Sprint 13 discipline. (The operational `RuntimeResult` envelope, which *does*
carry a caller-supplied timestamp, is for operational outcomes, not constitutional
verdicts.)

## No aggregate / decision surface

The result exposes only `trace_id` and the ordered `outcomes`. It carries no
summary, no counts, no "overall" verdict, and no allow/deny field — by design.
Any such aggregate would be the first step of a constitutional decision, which
belongs to a later module and a separate review. Callers that want to inspect the
set read the per-rule outcomes directly.

## Why rule-set evaluation is not constitutional decisioning

Evaluating a set answers "**what does each of these rules say about these
facts?**" — a *collection* of independent three-valued results and errors. A
constitutional **decision** requires composing those results under a
constitution's structure (RFC-0003 §4.4), adjudicating the NAct against the
LegitimacyContext (RFC-0004), and computing the `μ`/`ξ` scores — none of which
happens here. Keeping set evaluation purely descriptive, order-deterministic, and
free of aggregation is what lets the constitution/verifier layers be built on a
trustworthy foundation.
