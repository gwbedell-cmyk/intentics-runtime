# The CRL Rule Loader

Sprint 10 introduces the **admission path** for Constitutional Rule Language
(CRL) rule documents (RFC-0005): a `CRLRuleLoader` that converts explicit
serialized rule data into a typed `CRLRule` (the Sprint 9
[object model](crl-rule-model.md)). Loading a rule is not evaluating a rule.

## What it is

`CRLRuleLoader`, exposed through the public Runtime API (`intentics.runtime`),
with two methods:

| Method | Accepts | Returns |
|---|---|---|
| `load(data)` | an explicit mapping (dict) | a typed `CRLRule` |
| `load_json(text)` | a JSON string | a typed `CRLRule` |

The loader validates the structure of the incoming data, rejects anything
unrecognized, and delegates construction to the Sprint 9 model. On any problem it
raises a structured `CRLRuleLoadError`.

## What it is not

The loader **decides nothing**. It does not compile, evaluate, verify, execute,
score, judge, enforce, escalate, allow, deny, grant, or decide. It admits
well-formed rule *data* into the typed model and returns the descriptive object;
it never checks a fact, inspects a request, or produces a result label. Its only
public methods are `load` and `load_json`.

## Accepted serialized shape

The loader accepts the RFC-0005 §10 / §21 rule shape:

```json
{
  "crl_version": "1",
  "rule_id": "eligible-adult-kyc",
  "rule_version": "1",
  "expression": {
    "op": "all",
    "operands": [
      {
        "op": "greater_than_or_equal",
        "field": "action.subject.age",
        "value": {"type": "integer", "literal": "18"}
      },
      {"op": "exists", "field": "evidence.kyc"}
    ]
  },
  "metadata": {"category": "eligibility"}
}
```

- `crl_version`, `rule_id`, `rule_version` — required non-empty strings.
- `expression` — required; a predicate (`op` + `field` + operand `value` where the
  operator takes one) or a connective (`all`/`any` over `operands`, or `not` over
  one `operand`).
- Operands are literals (`{"type", "literal"}`), set literals
  (`{"type": "set", "items": [...]}`, only for `in`/`not_in`), or field references
  (`{"field": "<path>"}`). Numeric literals are string-encoded (RFC-0005 §21).
- `metadata` — optional string→string map; a Runtime-level descriptive annotation,
  not part of RFC-0005's normative rule structure.

## Unknown-field policy: reject

Unknown or extraneous fields are **rejected**, not ignored. This is not a
discretionary choice — **RFC-0005 §17** states that an unrecognized or extraneous
member "MUST NOT be silently ignored" and renders the rule malformed. Rejection
is *operator-aware* and *recursive*: it walks the whole expression tree and every
operand, so it also catches **misplaced known keys** — for example an `operands`
array on a predicate, or an `operand` on an `all` node. (Bare construction alone
would silently drop such keys, because the model reads only the members it expects
for a given operator; the loader closes that gap.)

## Structured errors

Every failure raises `CRLRuleLoadError`, which carries a `RuntimeErrorDetail`
(`code`, `message`, `details`). The loader reuses that structured-error value but
deliberately does **not** wrap successful loads in a `RuntimeResult` envelope —
the load result *is* a `CRLRule`, so an envelope would be unnecessary ceremony.
The machine-readable codes are:

| `code` | Raised when |
|---|---|
| `not_a_mapping` | the data (or decoded JSON) is not a mapping / JSON object |
| `malformed_json` | `load_json` was given a string that is not valid JSON |
| `missing_field` | a required top-level field is absent |
| `unknown_field` | an unrecognized or misplaced field is present (RFC-0005 §17) |
| `invalid_rule` | the model's structural validation rejected the rule (bad operator, malformed expression, invalid operand or metadata) |

For `invalid_rule`, the `message` is the precise reason from the Sprint 9 model's
structural validation (for example, `unrecognized CRL operator: 'blort'` or
`operator 'in' requires a set-literal 'value'`), so the failure is always
specific and actionable.

## Why loading a rule is not evaluating a rule

Loading answers "**is this a well-formed CRL rule?**" — a question about the
*shape of the data*. Evaluation answers "**what does this rule say about a
particular input?**" — resolving field references against a real evaluation input
(RFC-0006), applying the three-valued semantics of RFC-0005 §14–§16, and
producing a result. Sprint 10 delivers only the former. A rule can be admitted,
stored, transmitted, and reviewed without any input existing and without any
judgement being made; that separation keeps constitutional evaluation explicit
and auditable when it is eventually built.

## How future Runtime modules will consume it

Later sprints will build the pieces that *use* loaded rules, each consuming the
loader's output without changing it:

- a **CRL evaluator** that takes a loaded `CRLRule` and an evaluation input
  (RFC-0006) and produces a three-valued result (RFC-0005 §15) — the first module
  permitted to produce a `CRLResultLabel`;
- **constitution** loading (RFC-0003), which will admit whole constitutions whose
  constraints and boundaries carry CRL rules loaded through this path; and
- the **verifier** (RFC-0004), which composes rule results into a determination.

None of these exist yet. Sprint 10 delivers the admission path they will rely on,
and nothing more.
