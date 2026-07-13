# The CRL Rule Object Model

Sprint 9 introduces a typed, **descriptive** representation of a Constitutional
Rule Language (CRL) rule, aligned with **[RFC-0005](rfc/rfc-0005-constitutional-rule-language.md)**.
It gives the Runtime a safe, explicit structure for a rule *before* any evaluator
is built. It represents a rule; it does not run one.

## What it is

A small object model, exposed through the public Runtime API
(`intentics.runtime`), that mirrors the abstract syntax of RFC-0005 §10:

| Object | Describes | Notes |
|---|---|---|
| `CRLRule` | A versioned, identified rule | `crl_version`, `rule_id`, `rule_version`, `expression`, optional `metadata` |
| `CRLExpression` | One node of the expression tree | a *predicate* (comparison/membership/presence over a `field`) or a *connective* (`all`/`any` over `operands`, or `not` over one `operand`) |
| `CRLOperator` | The RFC-0005 §13 operators | exactly the 13 names; nothing else can be represented |
| `CRLValueType` | The RFC-0005 §12 primitive types | `string`, `integer`, `decimal`, `boolean` |
| `CRLLiteral` | A typed scalar literal | value carried in RFC-0005 §21 serialized form |
| `CRLSetLiteral` | A set literal (only for `in`/`not_in`) | may be empty |
| `CRLFieldReference` | A field-reference operand (field-to-field) | stores the path string only |
| `CRLResultLabel` | The RFC-0005 §15 result labels | `granted`/`not_granted`/`indeterminate` — **structural vocabulary only** |

Each object is an immutable frozen dataclass (or enum) that performs *structural
validation only* and provides explicit `to_dict()`/`from_dict()` serialization
matching RFC-0005 §21.

## What it is not

The model **decides nothing**. It does not parse text, compile, evaluate, verify,
execute, score, judge, enforce, escalate, allow, deny, grant, infer a missing
fact, or inspect request data. `CRLResultLabel` names the three result labels so
the vocabulary is typed, but **no code produces one** — producing a result is
evaluation, which is out of scope for this sprint. The only public methods on the
model objects are `to_dict` and `from_dict`.

## How it aligns with RFC-0005

- **Operators** (`CRLOperator`) are exactly the RFC-0005 §13 set. An unrecognized
  operator name cannot be represented and fails clearly.
- **Value types** (`CRLValueType`) are the four primitives of RFC-0005 §12;
  integers and decimals are string-encoded literals per RFC-0005 §21.
- **Structure** follows RFC-0005 §10: a predicate carries a subject `field` and,
  where the operator takes one, an operand `value`; a connective carries child
  expressions. Structural validation enforces the shape rules of RFC-0005 §10 and
  §17 (for example, `in`/`not_in` require a set literal; presence operators take
  no value; ordering a boolean literal is rejected; `all`/`any` require at least
  one operand; `not` requires exactly one).
- **Serialization** is the JSON shape of RFC-0005 §21, including the field-
  reference operand form and string-encoded numeric literals.

Where RFC-0005 leaves representation open, the model takes the smallest
structurally useful option and documents it: `crl_version`/`rule_id`/
`rule_version` are validated strings (not wrapper types); a single recursive
`CRLExpression` represents every node; and `rule` `metadata` is a Runtime-level
descriptive annotation, not part of RFC-0005's normative rule structure.

## Why representing a rule is not evaluating a rule

A `CRLRule` is a *description* of a predicate over a closed input — the shape of a
question. **Evaluating** that rule would mean resolving its field references
against a real evaluation input (RFC-0006), applying the three-valued semantics of
RFC-0005 §14–§16, and producing a result. This sprint builds only the former. A
representation can be constructed, stored, transmitted, and reviewed without any
input existing and without any judgement being made; that separation is what keeps
constitutional evaluation explicit and auditable when it is eventually built.

## How future Runtime modules will consume it

Later sprints will build the pieces that *use* a `CRLRule`, each consuming this
model without changing it:

- a **CRL evaluator** that takes a `CRLRule` and an evaluation input (RFC-0006)
  and produces a three-valued result (RFC-0005 §15) — the first module permitted
  to produce a `CRLResultLabel`;
- **constitution** structures (RFC-0003) that hold `CRLRule` objects as the rules
  behind their constraints and boundaries; and
- the **verifier** (RFC-0004), which composes rule results into a determination.

None of these exist yet. Sprint 9 delivers the representation they will consume,
and nothing more.
