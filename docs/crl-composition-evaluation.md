# CRL Composition Evaluation

Sprint 14 extends the CRL evaluator (Sprint 13) with the RFC-0005 §16
**connectives** — `all`, `any`, `not` — so that a **single** `CRLRule` can carry a
composed expression *tree* rather than only a single primitive predicate. It is
still single-rule evaluation: no rule sets, no constitutions, no verdicts.

## What CRL composition evaluation is

The same `CRLPrimitiveEvaluator.evaluate(rule, evaluation_input)` now recurses
through a rule's expression tree. A connective node composes the three-valued
results of its child expressions (each of which may itself be a predicate or a
nested connective) into one `granted` / `not_granted` / `indeterminate` result for
the rule.

No new public symbols are introduced: composition is a capability of the existing
`CRLPrimitiveEvaluator`, returning the existing `CRLEvaluationResult` and raising
the existing `CRLEvaluationError`.

## What it is not

Composition operates **inside one rule**. It is emphatically **not**:

- **rule-set evaluation** — composing an `all` of several predicates in *one* rule
  is a rule author's expression tree, not the Runtime evaluating a `CRLRuleSet`;
- **constitution evaluation** — no constraints, boundaries, or requirements
  (RFC-0003) are composed;
- **a verifier** — no NAct/LegitimacyContext adjudication, no `μ`/`ξ` scores;
- **a decision** — no allow / deny / enforce / escalate behaviour.

A rule-set/constitution evaluator (a later, separately-reviewed layer) will apply
this evaluator to *many* rules and compose *their* results. That does not exist
yet.

## How `all` / `any` / `not` implement RFC-0005 three-valued semantics

The connectives are **UNKNOWN-absorbing** (RFC-0005 §16) — a deliberately stronger
stance than classical Kleene logic. Writing `T`/`F`/`U` for
granted/not_granted/indeterminate:

| Connective | Result |
|---|---|
| `all` | `U` if **any** child is `U`; else `F` if any child is `F`; else `T` |
| `any` | `U` if **any** child is `U`; else `T` if any child is `T`; else `F` |
| `not` | `not(T)=F`, `not(F)=T`, `not(U)=U` |

The decisive property (RFC-0005 §16, vectors T21 and T24): **a determinate operand
never overrides an `UNKNOWN` operand.** So `all(F, U) = U` *and* `any(T, U) = U`.
This is exactly what realises the required dominance order — **indeterminate
dominates not_granted dominates granted** — and is why an unavailable fact anywhere
in the tree forces the whole rule to indeterminate rather than letting a verdict be
reached on incomplete information.

Concretely, mapped to the RFC-0005 §23 vectors:

- T17 `not(granted) = not_granted`; T18 `not(indeterminate) = indeterminate`
- T19 `all(granted, granted) = granted`; T20 `all(granted, not_granted) =
  not_granted`; T21 `all(not_granted, indeterminate) = indeterminate`
- T22 `any(not_granted, granted) = granted`; T23 `any(not_granted, not_granted) =
  not_granted`; T24 `any(granted, indeterminate) = indeterminate`

> **Design note / spec reconciliation (CTO-ruled).** A classical Kleene reading of
> `any` would return `granted` as soon as one child is `granted` (i.e.
> `any(granted, indeterminate) = granted`). RFC-0005 §16 and vector **T24**
> deliberately reject that: `any` is UNKNOWN-absorbing. The Sprint 14 brief carried
> an erroneous Kleene-style phrasing for `any`; the **CTO review overruled it** in
> favour of RFC-0005 and the dominance principle. Ruling: *"A granted operand
> cannot override an unresolved constitutional operand. Indeterminate represents
> unresolved constitutional admissibility, not ordinary boolean uncertainty."*
> All CRL composition operators are therefore UNKNOWN-absorbing unless a later RFC
> explicitly defines a different connective.

## Why composition inside a single rule is not rule-set evaluation

A `CRLRule` *is* an expression tree; `all`/`any`/`not` are how a rule author writes
"all of these conditions", "any of these", "not this" **within one rule's logic**.
Evaluating that tree answers one question — "what does this one rule say?" — and
yields one three-valued result. A **rule set** is a *collection of distinct rules*
(`CRLRuleSet`, Sprint 11); evaluating a rule set means running each rule and
composing across rules under a constitution's structure (RFC-0003 §4.4). That
cross-rule composition is a different layer and is not implemented.

## Why composition evaluation is still not constitutional decisioning

Even a fully composed rule result is a *truth-state about facts*, not a decision. A
constitutional decision requires the constitution structure (constraints,
boundaries, requirements), the verifier's adjudication, and the `μ`/`ξ` scores —
none of which exists here. Keeping composition pure, three-valued, and free of
allow/deny semantics is what lets those higher layers be built on a trustworthy
foundation.

## Which Sprint 13 semantics remain unchanged

Everything. Composition only adds the connective layer above the predicates:

- the result carries **no timestamp**; evaluation is a **pure** function of
  `(rule, input)` — no mutation, no clock, no I/O, no randomness;
- it consumes **only** the closed RFC-0006 `nact` / `context` input;
- **missing facts stay missing** → the child predicate is `indeterminate`, which
  (being `UNKNOWN`) then absorbs its connective;
- **type mismatches stay indeterminate** (literal-driven interpretation, no
  coercion); numeric comparison via exact `Decimal`; IEEE-754 floats rejected;
- **malformed / unsupported** predicates still **raise** `CRLEvaluationError`
  rather than returning a verdict — and a raise anywhere in the tree propagates out
  (an error is not `indeterminate`).

## Malformed composition behaviour

Composition shapes are validated structurally:

- `all` and `any` require a **non-empty** list of child expressions;
- `not` requires **exactly one** child expression.

Malformed shapes fail clearly. The `CRLExpression` model (Sprint 9) rejects them at
**construction** (a `ValueError`), so a malformed tree cannot normally reach the
evaluator; the evaluator additionally performs a **defensive** structural check and
raises `CRLEvaluationError` (code `malformed_rule`) if it is ever handed a
connective node with an empty operand list or a missing `not` operand. A malformed
composition is never a verdict.

## Implemented vs. deferred

- **Implemented (Sprint 14):** `all`, `any`, `not`, including arbitrarily nested
  trees over the Sprint 13 predicates.
- **Still deferred:** field-reference operands on ordering operators (no declared
  type domain — see the [primitive evaluator](crl-primitive-evaluator.md)); and all
  higher layers — rule-set/constitution evaluation, the verifier, scoring, and any
  allow/deny/enforce behaviour.
