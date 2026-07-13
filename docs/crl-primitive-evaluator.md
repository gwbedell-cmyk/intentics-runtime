# The CRL Primitive Evaluator

Sprint 13 introduces the **first actual CRL evaluation** in the Runtime: a
`CRLPrimitiveEvaluator` that evaluates a **single** `CRLRule` (Sprint 9) against a
**closed** `ConstitutionalEvaluationInput` (Sprint 12 / RFC-0006) and returns one
of the three RFC-0005 rule results — `granted`, `not_granted`, or
`indeterminate`. Evaluating one rule is not making a constitutional decision.

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `CRLPrimitiveEvaluator` | `evaluate(rule, evaluation_input) -> CRLEvaluationResult` |
| `CRLEvaluationResult` | the CRL result state + rule identity + trace id + optional `reason` |
| `CRLEvaluationError` | structured error for a malformed rule or an unsupported operator |

## What it is not

The evaluator evaluates **one rule**. It is **not** a rule-set evaluation, **not**
a constitution evaluation, **not** a verifier, and **not** an allow/deny
decision. It produces no `μ`/`ξ` score, no allow/deny/escalate outcome, and no
constitutional verdict. A single rule's three-valued result is an *input* to a
future constitution-level composition (RFC-0003) and verifier (RFC-0004) — not a
decision on its own.

## How it aligns with RFC-0005

- **Three-valued logic (§15).** A predicate yields `TRUE` / `FALSE` / `UNKNOWN`;
  the root value maps to `granted` / `not_granted` / `indeterminate`.
- **Missing is never guessed (§14).** A comparison or membership predicate over a
  missing field yields `UNKNOWN` → indeterminate. `exists` / `missing` are the
  sole totals: they decide presence and are never `UNKNOWN`.
- **Errors fail safe, never to a verdict (§17).** A malformed rule or an
  unsupported operator raises `CRLEvaluationError`; malformation is never
  `not_granted`.
- **Purity (§18).** Evaluation is a pure function of `(rule, input)`: it mutates
  nothing, reads no clock (the result carries **no timestamp**), performs no I/O,
  and uses no randomness. The same rule over the same input always gives the same
  result.

### Implemented operators (Sprint 13)

The ten **primitive predicates** of RFC-0005 §13:

`equals`, `not_equals`, `greater_than`, `greater_than_or_equal`, `less_than`,
`less_than_or_equal`, `in`, `not_in`, `exists`, `missing`.

Field-reference operands (field-to-field, RFC-0005 §21 / vectors T25–T26) are
supported for `equals` / `not_equals`.

The **connectives** `all` / `any` / `not` (RFC-0005 §16) that compose these
predicates inside one rule are added in Sprint 14 — see
[CRL Composition Evaluation](crl-composition-evaluation.md).

### Intentionally deferred

- **Field-reference operands on ordering operators.** Ordering needs a declared
  type domain (numeric vs. string) to be safe; a field-to-field ordering has none,
  so rather than guess (which would silently mis-order numeric strings) it raises
  `unsupported`.

## Why evaluation consumes only the closed RFC-0006 input

A CRL rule must never read arbitrary application state or infer unavailable facts.
The evaluator therefore reads **only** the `nact` / `context` namespaces of the
closed `ConstitutionalEvaluationInput`. A path outside those namespaces does not
resolve → the field is *missing* → indeterminate. The evaluator never consults the
originating request, the application, the clock, or any hidden context. This is
the guarantee Sprint 12's closed projection exists to make possible.

## Missing-data semantics

| Situation | Result |
|---|---|
| comparison / membership, required field **missing** | `indeterminate` (`UNKNOWN`) |
| field-to-field comparison, **either** field missing | `indeterminate` |
| `exists`, field present / missing | `granted` / `not_granted` |
| `missing`, field missing / present | `granted` / `not_granted` |

A field that does not resolve within `nact` / `context` is treated as missing —
the fail-safe direction (indeterminate, never a false verdict). *(Full RFC-0006
§7.4 out-of-schema **rejection** — distinguishing an undefined path from a merely
absent one — requires the complete RFC-0006 schema and is deferred to a future
constitution/rule validation layer.)*

## Type-mismatch semantics

Because RFC-0006 open-map values are untyped (RFC-0006 §7.3), the **literal's
declared type drives interpretation** and the field value is checked against it:

- A **numeric** literal (`integer` / `decimal`) interprets the field value as an
  exact `Decimal`; a value that is not a finite number → `indeterminate`.
  Integers and decimals compare across the numeric domain (integer `2` equals
  decimal `2.0`). IEEE-754 binary floats are rejected (RFC-0005 §12).
- A **string** literal requires a string field value; otherwise → `indeterminate`.
- A **boolean** literal requires a boolean field value (e.g. a presence marker);
  otherwise → `indeterminate`.

Type mismatch is **never** silently coerced and **never** a verdict — it is
`indeterminate` (RFC-0005 §17 runtime backstop). Field-to-field `equals` compares
same-typed scalars by value and yields `indeterminate` for differing or structured
operands (no numeric interpretation, since neither side declares a type).

## Unsupported-operator semantics

An operator this evaluator does not support — a field-reference operand on an
ordering operator, or an unsupported `crl_version`
(no silent substitution, RFC-0005 §11) — raises `CRLEvaluationError` with a
machine-readable `code` (`unsupported`, `unsupported_crl_version`) and a precise
message. A malformed rule (e.g. a numeric literal that is not a valid number)
raises with code `malformed_rule`. An unsupported operator is **never** treated as
`not_granted`.

## Why single-rule evaluation is not constitutional decisioning

This evaluator answers "**what does this one rule say about these facts?**" — a
three-valued result. A constitutional **decision** requires composing many rule
results across a constitution's constraints and boundaries (RFC-0003 §4.4),
adjudicating the NAct against the LegitimacyContext (RFC-0004), and computing the
`μ`/`ξ` scores — none of which happens here. Keeping single-rule evaluation
separate, pure, and free of allow/deny semantics is what lets those higher layers
be built on a trustworthy foundation.

## How future modules will consume it

- a **rule-set / constitution evaluator** will apply this evaluator to each rule
  and compose the results under RFC-0003 §4.4 (the `all`-style `UNKNOWN`-absorbing
  composition);
- the **verifier** (RFC-0004) will consume those composed results to produce a
  determination and the `μ`/`ξ` scores.

Neither exists yet. Sprint 13 delivers faithful single-rule evaluation, and
nothing more.
