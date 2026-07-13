# The CRL Rule Set

Sprint 11 introduces a typed, **descriptive** collection for Constitutional Rule
Language (CRL) rules: a `CRLRuleSet` that stores, deduplicates, lists, and
retrieves loaded `CRLRule` objects. It is the CRL-specific analogue of the
[constraint registry](constraint-registry.md). A rule set is not an evaluator.

## What it is

`CRLRuleSet`, exposed through the public Runtime API (`intentics.runtime`), is an
in-memory collection of `CRLRule` objects keyed by `rule_id`:

| Method | Does |
|---|---|
| `add(rule)` | add one rule under its `rule_id` |
| `add_all(rules)` | add many, in iteration order (sequential, not transactional) |
| `get(rule_id)` | return the rule with that identifier |
| `contains(rule_id)` | whether a rule with that identifier is present |
| `identifiers()` | the present `rule_id` values, in insertion order |
| `rules()` | the present rules, in insertion order |

It also supports `in`, iteration, and `len()`. The set preserves insertion order,
rejects duplicate identifiers, and is append-only (there is intentionally no
removal).

## What it is not

The rule set **decides nothing**. It does not compile, evaluate, verify, project
inputs, execute, score, judge, enforce, escalate, allow, deny, grant, or decide.
It never determines whether a rule would return `granted` / `not_granted` /
`indeterminate`, never inspects a `ConstitutionalRequest`, and never performs
RFC-0006 input projection. Its only public methods are the six storage operations
above. Collecting rules is not acting on them.

## How it relates to Sprint 9 and Sprint 10

- **Sprint 9 — `CRLRule`** ([object model](crl-rule-model.md)) is the typed
  representation of a single rule.
- **Sprint 10 — `CRLRuleLoader`** ([loader](crl-rule-loader.md)) is the admission
  path that turns serialized data into a `CRLRule`.
- **Sprint 11 — `CRLRuleSet`** is the collection that *holds* those loaded rules.

A typical flow: load serialized documents with the loader, then add the resulting
`CRLRule` objects to a set for controlled lookup. The set stores exactly what the
loader produced; it neither re-validates nor transforms the rules it holds.

## Rule identity policy: `rule_id`

Identity is **`rule_id`** (RFC-0005 §11 — `rule_id` identifies the rule). The set
holds at most one rule per `rule_id`; adding a second rule with an already-present
`rule_id`, **of any `rule_version`**, raises `DuplicateCRLRuleError`.

`rule_version` is a descriptive content version carried on each rule, not a second
identity axis. The set does not key, resolve, or select by version, and it
intentionally offers **no** version-based retrieval: the Sprint 9 model has no
clean versioned-identity concept, so providing version selection would invent
policy (which version wins? how are versions ordered?) that this sprint must not.
That question — if it ever matters — belongs to a later, explicitly specified
module, not to a storage collection. The stored rule's `rule_version` remains
available on the object returned by `get`.

This is the smallest policy consistent with RFC-0005 and the existing model, and
it mirrors the constraint registry exactly.

## Structured errors

Failures are a typed exception hierarchy (mirroring the constraint registry rather
than the result envelope — the collection's operations either succeed or raise,
so a `RuntimeResult` wrapper would be unnecessary ceremony):

| Exception | Raised when | Carries |
|---|---|---|
| `CRLRuleSetError` | base class for all rule-set errors | — |
| `DuplicateCRLRuleError` | adding an already-present `rule_id` | `.rule_id` |
| `CRLRuleNotFoundError` | `get` of an absent `rule_id` | `.rule_id` |

Adding a non-`CRLRule`, or looking up a non-`str` identifier, raises `TypeError`
with a clear message.

## Why a rule set is not an evaluator (and why evaluation is deferred)

A rule set answers "**which rules do we hold, and what is the one named `X`?**" —
questions about a *collection*. Evaluation answers "**what does this rule say
about a particular input?**" — resolving field references against a real
evaluation input (RFC-0006), applying the three-valued semantics of RFC-0005
§14–§16, and producing a result.

Evaluator work is deliberately **deferred until RFC-0006 input projection
exists**. A CRL rule reads a closed evaluation input (RFC-0006); without a
faithful projection of that input, an evaluator would have nothing legitimate to
read and would be forced to fabricate context or reach for unavailable facts. The
doctrine forbids that. So the Runtime first builds the descriptive substrate —
model, loader, collection — and adds evaluation only once its inputs are real.

## How future Runtime modules will consume it

Later sprints will consume a `CRLRuleSet` without changing it:

- a **CRL evaluator** (once RFC-0006 input projection exists) will iterate a rule
  set and evaluate each held rule against a projected input — the first module
  permitted to produce a `CRLResultLabel`;
- **constitution** structures (RFC-0003) will hold rule sets as the rules behind
  their constraints and boundaries; and
- the **verifier** (RFC-0004) will compose the results of a rule set into a
  determination.

None of these exist yet. Sprint 11 delivers the collection they will consume, and
nothing more.
