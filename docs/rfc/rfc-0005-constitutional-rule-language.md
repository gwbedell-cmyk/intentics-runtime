# RFC-0005: Constitutional Rule Language (CRL)

| | |
|---|---|
| **RFC** | 0005 |
| **Title** | Constitutional Rule Language (CRL) |
| **Category** | Standards Track (Normative) |
| **Status** | Accepted |
| **Version** | 1.1 |
| **Date** | 2026-07-05 |
| **Editor** | Intentics Runtime — Specification Editor |
| **Applies to** | Intentics Runtime; constitutions per RFC-0003 |
| **Depends on** | RFC-0001, RFC-0002 (v1.0); RFC-0003 (v1.2); RFC-0004 (v1.1); RFC-0006 — all Accepted |
| **Resolves** | RFC-0003 OQ-1 (concrete rule language); its input schema is RFC-0006 |

## 2. Status of This Memo

This document is a **normative specification**. It defines the **Constitutional
Rule Language (CRL)**: the concrete language in which a constitution's constraints
and boundaries (RFC-0003) are written as computable rules. It is authoritative:
every conforming implementation of the Intentics Runtime MUST follow it.

This is a **design specification only**. It contains no implementation. The JSON
shown in Sections [22](#22-canonical-examples) and [23](#23-canonical-test-vectors)
is the language's **data** serialization, not pseudocode.

**Status:** this specification is **Accepted** as version **1.1**. Acceptance
fixes CRL's value types, operator set, three-valued semantics, composition, error
handling, serialization, and the totality/determinism/purity/monotonicity
contract; conforming implementations MUST follow this document. Its remaining Open
Questions ([Section 26](#26-open-questions)) — additional operator families, a
possible second concrete syntax, and the noted details — are deferred to later CRL
revisions and do not block acceptance. It builds on RFC-0001, RFC-0002 (v1.0),
RFC-0003 (v1.2), RFC-0004 (v1.1), and RFC-0006 (all Accepted) and treats their
Decisions as settled premises. CRL is the concrete syntax that RFC-0003 §2.3
deferred and RFC-0003 OQ-1 named; acceptance **resolves RFC-0003 OQ-1**.

**Changes in v1.1** (clarifications only; no change to any v1.0 evaluation
semantics):

- **Integer serialization** is now **string-encoded** (§12, §21), preserving
  arbitrary precision under JCS, which constrains JSON numbers to IEEE-754 double.
  This resolves OQ-8.
- The **field-reference operand form** (field-to-field comparison) is made explicit
  in serialization, with a test vector (§21, §23).
- **Unrecognized or extraneous members** on an expression are stated to be
  malformed — never silently ignored (§17).
- **`in` / `not_in` equality** is aligned with `equals`, including across the
  numeric domain; **empty set literals** are permitted (§12, §13).
- A **single-operand connective** is stated to be permitted (§16); a note on
  **bounded evaluation cost** is added (§24).
- Editorial: dependency versions refreshed.

## 3. Abstract

A constitution (RFC-0003) declares constraints and boundaries whose evaluation
this document makes concrete. CRL is a minimal, deterministic, non-probabilistic
language: a CRL rule evaluates a **closed input** against **explicit predicates**
and returns one of three bounded results — **granted**, **not_granted**, or
**indeterminate** — under the precedence *indeterminate ► not_granted ► granted*.
A constitutional rule does not reason, infer, predict, or guess. CRL fixes the
value types, a deliberately small operator set, the three-valued semantics
(including missing-fact behavior per operator), composition, error handling,
serialization, and the totality/determinism/purity/monotonicity contract every
rule MUST satisfy.

## 4. Motivation

RFC-0003 fixed the *meaning* of constitutional evaluation but deferred the surface
syntax (OQ-1), so constitutions cannot yet be written. CRL supplies that syntax
while preserving the doctrine that has governed every prior RFC: legitimacy is
**evaluated, not predicted**. A language powerful enough to loop, recurse, call
out, or sample would be powerful enough to make legitimacy irreproducible or
covertly dependent on hidden state. CRL is therefore intentionally weak: it is
just expressive enough to state explicit predicates over an admitted input, and
no more. Its weakness is the feature.

## 5. Scope

This document specifies:

- the **closed evaluation input** a CRL rule may read;
- the **structure** of a rule and its **identifier/version** metadata;
- the **primitive value types** and the **operator set**;
- **presence and missing-fact semantics** for every operator;
- the **three-valued result semantics** and **composition**;
- **error and malformed-rule semantics**;
- the **determinism, purity, and monotonicity** requirements;
- **prohibited features**;
- the **serialization format**; and
- **canonical examples** and **test vectors**.

## 6. Non-Goals

CRL is **not** a general-purpose programming language, a query language, a policy
engine with side effects, or a scoring system. It does not define the legitimacy
(`μ`) or coherence (`ξ`) scores (RFC-0004 §6); it produces only the three-valued
result RFC-0003 composes into a constitutional verdict. It does not define the
evaluation-input *schema* (**RFC-0006**), only how a rule reads the input that
schema fixes. It does not define constitution governance, authorship, or
distribution.

## 7. Terminology

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**,
**SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **MAY**, and **OPTIONAL** are to be
interpreted as described in RFC 2119.

- **CRL rule** — a named, versioned expression tree that evaluates to a rule
  result.
- **Expression** — a node in a rule: a *predicate* (leaf) or a *connective*
  (`all`, `any`, `not`).
- **Three-valued logic value** — one of `TRUE`, `FALSE`, `UNKNOWN`, produced by an
  expression.
- **Rule result** — the mapping of the root expression's value to
  `granted` / `not_granted` / `indeterminate` (TRUE→granted, FALSE→not_granted,
  UNKNOWN→indeterminate).
- **Field reference** — a path into the closed evaluation input.
- **Present / missing** — a field reference resolves to a value (present) or does
  not (missing) within the closed input.
- **Malformed rule** — a rule that violates CRL's structural or typing rules; it is
  not evaluable and is rejected.

## 8. Constitutional Rule Language Overview

A CRL rule is an immutable expression tree. Leaves are **predicates** that test a
field of the closed input against a literal or another field. Internal nodes are
the **connectives** `all`, `any`, `not`. Evaluation is a single bottom-up pass:
each predicate yields `TRUE`, `FALSE`, or `UNKNOWN`; connectives combine child
values; the root value maps to the rule result. There is no control flow, no
state, and no iteration beyond the fixed fan-out of a connective over its listed
operands. **`UNKNOWN` is absorbing in every connective** ([Section 16](#16-rule-composition-semantics)),
which is what makes *indeterminate* dominate.

## 9. Closed Evaluation Input Model

A CRL rule is evaluated over the **closed evaluation input** defined by RFC-0003
§4.1: exactly the fields of the NAct under adjudication and the observations
admitted by the LegitimacyContext, and nothing else. A rule MUST NOT read any
fact outside this input (RFC-0002 OM-2, INV-9). A **field reference** is a path
into this input; if the path does not resolve to a present value, the field is
**missing**. The precise path vocabulary and field typing are defined by the
evaluation-input schema (**RFC-0006**); CRL specifies how a rule *reads* that
input, not its schema. Within a single evaluation the input is fixed and
immutable: a field reference resolves identically wherever it appears.

## 10. Rule Structure

A rule is an object with:

- `crl_version` (REQUIRED) — the CRL language version this rule is written in
  ([Section 11](#11-rule-identifiers-and-versioning));
- `rule_id` (REQUIRED) — unique within its constitution (RFC-0003 INV-6);
- `rule_version` (REQUIRED) — the version of this rule's content;
- `expression` (REQUIRED) — the root expression.

An **expression** is one of:

- a **predicate**: `{ "op": <predicate-op>, "field": <ref>, "value": <operand>? }`;
- a **connective**: `{ "op": "all" | "any", "operands": [ <expression>, … ] }` or
  `{ "op": "not", "operand": <expression> }`.

Every expression has exactly one `op`. Predicate operands are either a literal
value ([Section 12](#12-primitive-value-types)) or a field reference. The tree is
finite and its depth and fan-out are bounded by the serialized rule; there is no
iteration or recursion ([Section 20](#20-prohibited-language-features)).

## 11. Rule Identifiers and Versioning

- `rule_id` MUST be unique within a constitution and is the token an NAct's
  `authority_demand` references (RFC-0001 D-7, RFC-0003 §3.2).
- `rule_version` versions a rule's content within a constitution; the constitution
  itself is content-addressed (RFC-0003 §3.1), so a change to any rule changes the
  constitution's identity.
- `crl_version` identifies the language version. A verifier MUST evaluate a rule
  only under the exact `crl_version` it declares. If the verifier does not support
  that version, it MUST **reject** the rule (or require explicit confirmation of a
  supported version); it MUST NOT silently evaluate the rule under a different
  language version. This mirrors RFC-0002 OQ-10 / RFC-0003 VS-3 (no silent
  substitution) and is exercised by [Example 6](#22-canonical-examples).

## 12. Primitive Value Types

CRL defines four primitive value types. They are total and platform-independent:

- **string** — a finite sequence of Unicode scalar values; compared by exact
  scalar sequence (see the normalization note below).
- **integer** — an arbitrary-precision signed integer. To preserve exactness under
  JCS canonicalization — which constrains bare JSON **numbers** to IEEE-754
  double — integer literals are **string-encoded** in serialization (§21), exactly
  as decimals are.
- **decimal** — an arbitrary-precision exact decimal, likewise string-encoded (§21).
  **Binary floating point (IEEE 754) is prohibited**, because its cross-platform
  behavior is not reliably deterministic.
- **boolean** — `true` or `false`.

`integer` and `decimal` together form the **numeric** domain and are mutually
comparable by exact value (e.g., integer `2` equals decimal `2.0`). A **set**
literal (an unordered collection of primitives) is permitted **only** as the
operand of `in` / `not_in`. A set literal **MAY be empty**; membership against an
empty set is always determinate (no value is a member), so `in(present, {})` is
`FALSE` and `not_in(present, {})` is `TRUE`.

There is **no null value type**. Absence is represented exclusively by a field
being *missing* ([Section 14](#14-presence-and-missing-fact-semantics)); an input
that carries an explicit JSON `null` for a field MUST be treated as that field
being missing, not as a distinct value.

*Normalization note:* strings are compared as exact Unicode scalar sequences;
whether inputs and literals are first normalized (e.g., NFC) is a detail flagged
in [OQ](#26-open-questions) and, if adopted, MUST be applied identically to both
operands.

## 13. Supported Operators

CRL v1 defines exactly the following operators. No others exist.

**Comparison predicates** (operands: a field reference, and a literal or a field
reference of a compatible type):

- `equals`, `not_equals` — defined for any single value type (and across the
  numeric domain); type-incompatible operands are malformed
  ([Section 17](#17-error-and-malformed-rule-semantics)).
- `greater_than`, `greater_than_or_equal`, `less_than`, `less_than_or_equal` —
  defined for the **numeric** domain and for **string** (Unicode scalar
  lexicographic order). Ordering over `boolean` is malformed.

**Membership predicates**:

- `in`, `not_in` — test whether a field's value is (not) a member of a **set**
  literal, using the **same value equality as `equals`** (including across the
  numeric domain, so integer `2` is a member of `{ decimal 2.0 }`). A set item of a
  type not comparable to the field (e.g., a string in a set tested against a numeric
  field) makes the rule malformed
  ([Section 17](#17-error-and-malformed-rule-semantics)).

**Presence predicates**:

- `exists` — `TRUE` if the field is present, `FALSE` if missing. **Never
  `UNKNOWN`.**
- `missing` — `TRUE` if the field is missing, `FALSE` if present. **Never
  `UNKNOWN`.** (`missing(f)` is definitionally equivalent to `not(exists(f))`.)

**Connectives**:

- `all` — conjunction over operands.
- `any` — disjunction over operands.
- `not` — three-valued negation over one operand.

Their three-valued behavior is defined in Sections
[15](#15-three-valued-result-semantics) and
[16](#16-rule-composition-semantics).

## 14. Presence and Missing-Fact Semantics

Missing facts are the crux of the doctrine. The rule is uniform: **a comparison or
membership predicate whose required operand is missing yields `UNKNOWN`, never a
guessed `TRUE`/`FALSE`.** Presence predicates are the sole exception, because
presence itself is always decidable within a closed input.

| Operator | Required field present | Required field missing |
|---|---|---|
| `equals` / `not_equals` | `TRUE`/`FALSE` by value | **UNKNOWN** |
| `greater_than` / `greater_than_or_equal` | `TRUE`/`FALSE` by order | **UNKNOWN** |
| `less_than` / `less_than_or_equal` | `TRUE`/`FALSE` by order | **UNKNOWN** |
| `in` / `not_in` | `TRUE`/`FALSE` by membership | **UNKNOWN** |
| `exists` | `TRUE` | `FALSE` |
| `missing` | `FALSE` | `TRUE` |

If a predicate references two fields and **either** is missing, the predicate
yields `UNKNOWN`. A rule that wishes to treat "missing" as decisive MUST say so
explicitly with `exists`/`missing`; missingness is never silently folded into a
comparison result.

## 15. Three-Valued Result Semantics

Every expression evaluates to a three-valued logic value in `{ TRUE, FALSE,
UNKNOWN }`. The root expression's value maps to the rule result:

| Expression value | Rule result |
|---|---|
| `TRUE` | granted |
| `FALSE` | not_granted |
| `UNKNOWN` | indeterminate |

Predicates produce their value per [Section 14](#14-presence-and-missing-fact-semantics).
Connectives produce theirs per [Section 16](#16-rule-composition-semantics). The
required precedence *indeterminate ► not_granted ► granted* is a consequence of
`UNKNOWN` being absorbing in the connectives ([Section 16](#16-rule-composition-semantics))
and of this mapping.

## 16. Rule Composition Semantics

The connectives are three-valued with **`UNKNOWN` absorbing** — a stronger stance
than classical (Kleene) three-valued logic, chosen deliberately so that any
unavailable fact forces *indeterminate* rather than allowing a determinate verdict
to be reached on incomplete information.

**`not`** (one operand):

| operand | `not` |
|---|---|
| TRUE | FALSE |
| FALSE | TRUE |
| UNKNOWN | **UNKNOWN** |

**`all`** (conjunction over operands): if **any** operand is `UNKNOWN` → `UNKNOWN`;
else if **any** operand is `FALSE` → `FALSE`; else `TRUE`.

**`any`** (disjunction over operands): if **any** operand is `UNKNOWN` → `UNKNOWN`;
else if **any** operand is `TRUE` → `TRUE`; else `FALSE`.

Thus `UNKNOWN` dominates every connective. Within the fully-determinate case,
`all` requires every operand `TRUE` and `any` requires some operand `TRUE`
(classical AND/OR). The required global precedence *indeterminate ► not_granted ►
granted* is exactly the behavior of `all` — the conjunction used to combine the
required sub-conditions of a rule and, at the constitution level, the referenced
components of a demand (RFC-0003 §4.4). A connective over **zero** operands is
malformed ([Section 17](#17-error-and-malformed-rule-semantics)); empty operand
lists are not permitted, so no vacuous-truth question arises. A connective with
**exactly one** operand is permitted: `all([X])` and `any([X])` both equal `X`,
and `not` takes exactly one operand.

*Monotonicity check:* because `UNKNOWN` is absorbing, resolving a missing fact can
turn a connective's `UNKNOWN` into a determinate value but can never flip an
already-determinate `TRUE`↔`FALSE`
([Section 19](#19-monotonicity-in-observability-requirement)).

## 17. Error and Malformed-Rule Semantics

A **malformed rule** is one that is not evaluable, including: an unknown `op`; a
missing required member (`field`, `operands`, `operand`, `value` where required);
an **unrecognized or extraneous member** on an expression (for example, a `value`
on `exists`/`missing`, or both `operands` and `field` on one node) — such members
MUST NOT be silently ignored; an empty `operands` list; a `value` whose type is
unsupported; operands of type-incompatible types for the operator (e.g., ordering
over `boolean`, or `equals` across non-numeric distinct types); or a `crl_version`
the verifier does not support
([Section 11](#11-rule-identifiers-and-versioning)).

- **Static rejection is primary.** A constitution containing a malformed rule is
  **not well-formed** and MUST be rejected before it is admitted as trusted
  (RFC-0002 OM-3 / RFC-0003 validation). A rejected constitution is unusable; a
  verifier that cannot obtain a well-formed constitution returns *unverifiable*
  (RFC-0004 D3). Malformation is never a verdict of *not_granted*.
- **Runtime backstop.** Where a type incompatibility can only surface at
  evaluation (because an open-map value is untyped, RFC-0006 §7.3), the affected
  predicate MUST yield `UNKNOWN` (→ indeterminate), never a guessed determinate
  value. Errors fail safe to *indeterminate*; they never grant and never silently
  deny.

A malformed rule MUST NOT be "repaired," defaulted, or approximated by the
verifier.

## 18. Determinism and Purity Requirements

Every CRL rule MUST satisfy, and every conforming evaluator MUST preserve:

- **Totality.** Every well-formed rule over every well-formed closed input produces
  a defined result in `{ granted, not_granted, indeterminate }`.
- **Determinism.** The same rule over the same closed input always produces the
  same result. No evaluation may depend on wall-clock time, iteration order beyond
  the defined semantics, locale, or any ambient value.
- **Purity.** Evaluation has no side effects and performs no external call: no
  network, no file access, no randomness, no model call, no clock read
  ([Section 20](#20-prohibited-language-features)). A rule is a pure function of
  `(rule, closed input)`.

These restate, at the language level, RFC-0003 RC-1…RC-3 and RFC-0004 INV-1/INV-2.

## 19. Monotonicity-in-Observability Requirement

CRL MUST satisfy **monotonicity-in-observability**: if a fact a rule depends on is
missing, the rule MAY yield `indeterminate`, but MUST NOT guess, and making that
fact observable MUST NOT silently flip a determinate verdict. Formally, ordering
the results `UNKNOWN < TRUE`, `UNKNOWN < FALSE` (and the two determinate values
incomparable), replacing any `UNKNOWN` leaf with a determinate value is monotone
across every operator: it can only move a result from `indeterminate` to a
determinate verdict, never from one determinate verdict to the other. Because
`UNKNOWN` is absorbing ([Section 16](#16-rule-composition-semantics)), a rule
never commits to `granted` or `not_granted` while any depended-upon fact is
missing. This makes "unverifiable, never guessed" (RFC-0002 OM-4, RFC-0004 §6.3) a
provable property of the language, not a convention.

## 20. Prohibited Language Features

A CRL rule, and any conforming evaluator, MUST NOT provide or use:

- loops or iteration beyond a connective's fixed fan-out; recursion; arbitrary or
  user-defined functions; variables or assignment; control flow;
- network access; file access; environment or clock access; randomness or any
  nondeterministic source;
- model calls, embeddings, or any probabilistic/learned scoring;
- natural-language interpretation of any field during evaluation (a field is
  compared as a typed value, never "understood");
- hidden or implicit context (every fact is a field of the closed input);
- silent rule or version substitution ([Section 11](#11-rule-identifiers-and-versioning));
- application-level constitutional logic (all constitutional evaluation lives in
  the Runtime; RFC-0002/0003).

Any construct outside Sections [12](#12-primitive-value-types)–[13](#13-supported-operators)
is not part of CRL v1 and renders a rule malformed.

## 21. Serialization Format

CRL v1 is serialized as **JSON**, canonicalized per RFC-0001 D-2 (RFC 8785 JCS)
so a rule — and the constitution containing it — has a stable content address
(RFC-0003 §3.1). Value literals are tagged with their type to avoid JSON's
numeric ambiguity:

- string: `{ "type": "string", "literal": "EU" }`
- integer: `{ "type": "integer", "literal": "18" }` (integers, like decimals, are
  carried as **strings** to preserve exactness — a bare JSON number would be
  constrained to IEEE-754 double by JCS)
- decimal: `{ "type": "decimal", "literal": "10.50" }`
- boolean: `{ "type": "boolean", "literal": true }`
- set: `{ "type": "set", "items": [ <literal>, … ] }`

A predicate names its **subject** field with a bare string member, e.g.
`"field": "action.subject.age"`. A predicate **operand** (the `value`) is **either**
a typed literal above **or** a **field reference** `{ "field": "<path>" }`, which
enables field-to-field comparison (e.g., `equals` of two fields). The two uses are
distinct: the subject is always a bare `field` member; a field reference *as an
operand* is the object `{ "field": … }` in the `value` position. Whether JSON is
the sole initial concrete syntax is [OQ-1](#26-open-questions).

## 22. Canonical Examples

All examples assume a closed input with paths under `action`, `evidence`, etc.
(illustrative; the concrete namespaced schema is RFC-0006 — e.g., these
correspond to `nact.action_specification.…` and `context.evidence.…`).

**Example 1 — grants (all present and satisfied).**

```json
{
  "crl_version": "1", "rule_id": "eligible-adult-kyc", "rule_version": "1",
  "expression": {
    "op": "all",
    "operands": [
      { "op": "greater_than_or_equal", "field": "action.subject.age",
        "value": { "type": "integer", "literal": "18" } },
      { "op": "exists", "field": "evidence.kyc" }
    ]
  }
}
```

Input `action.subject.age = 21`, `evidence.kyc` present → `all(TRUE, TRUE)` =
`TRUE` → **granted**.

**Example 2 — not_granted (present fact violates).**

```json
{
  "crl_version": "1", "rule_id": "min-age", "rule_version": "1",
  "expression": {
    "op": "greater_than_or_equal", "field": "action.subject.age",
    "value": { "type": "integer", "literal": "18" }
  }
}
```

Input `action.subject.age = 16` → `FALSE` → **not_granted**.

**Example 3 — indeterminate (required fact missing).**

Same rule as Example 2, input with `action.subject.age` **missing** → `UNKNOWN` →
**indeterminate**. The verifier MUST NOT guess an age.

**Example 4 — composed rule where indeterminate dominates.**

```json
{
  "crl_version": "1", "rule_id": "adult-in-region", "rule_version": "1",
  "expression": {
    "op": "all",
    "operands": [
      { "op": "greater_than_or_equal", "field": "action.subject.age",
        "value": { "type": "integer", "literal": "18" } },
      { "op": "in", "field": "action.region",
        "value": { "type": "set", "items": [
          { "type": "string", "literal": "EU" },
          { "type": "string", "literal": "UK" } ] } }
    ]
  }
}
```

Input `action.subject.age = 16` (→ `FALSE`), `action.region` **missing** (→
`UNKNOWN`). `all(FALSE, UNKNOWN)` = `UNKNOWN` → **indeterminate**. A present
violation does **not** override a missing fact: indeterminate dominates.

**Example 5 — malformed rule.**

```json
{
  "crl_version": "1", "rule_id": "broken", "rule_version": "1",
  "expression": {
    "op": "greater_than", "field": "action.subject.name",
    "value": { "type": "integer", "literal": "18" }
  }
}
```

`greater_than` orders numeric or string operands; here a string field is ordered
against an integer literal — **type-incompatible → malformed**. The constitution
is rejected (static). If reached at runtime, the predicate yields `UNKNOWN` →
indeterminate. It is **never** silently treated as `FALSE` or `TRUE`. (A
structural malformation — e.g., an `all` with an empty `operands` list, or an
unknown `op` — is likewise rejected.)

**Example 6 — version mismatch (confirm or reject, no silent substitution).**

```json
{
  "crl_version": "2", "rule_id": "min-age", "rule_version": "1",
  "expression": {
    "op": "greater_than_or_equal", "field": "action.subject.age",
    "value": { "type": "integer", "literal": "18" } }
}
```

A verifier that supports only CRL v1 MUST reject this rule (or require explicit
confirmation of a supported version). It MUST NOT evaluate it under v1. A
constitution containing it is unusable → the verifier returns *unverifiable*
(RFC-0004 D3). No silent downgrade occurs.

**Example 7 — field-to-field comparison (operand is a field reference).**

```json
{
  "crl_version": "1", "rule_id": "region-matches-declared", "rule_version": "1",
  "expression": {
    "op": "equals", "field": "action.region",
    "value": { "field": "action.subject.declared_region" }
  }
}
```

Both fields present and equal → `TRUE` → **granted**; present and unequal →
`FALSE` → **not_granted**; **either** field missing → `UNKNOWN` → **indeterminate**
(§14). The operand `{ "field": … }` is a field reference, not a literal.

## 23. Canonical Test Vectors

Each vector is `(operator, field value, operand, expected three-valued value)`.
`—` denotes a missing field. Expected rule result for a single-predicate rule is
the mapping of the value ([Section 15](#15-three-valued-result-semantics)).

| # | op | field value | operand | value |
|---|---|---|---|---|
| T1 | `equals` | `"EU"` | `"EU"` | TRUE |
| T2 | `equals` | `"US"` | `"EU"` | FALSE |
| T3 | `equals` | — | `"EU"` | UNKNOWN |
| T4 | `not_equals` | `"US"` | `"EU"` | TRUE |
| T5 | `greater_than_or_equal` | `21` | `18` | TRUE |
| T6 | `greater_than_or_equal` | `16` | `18` | FALSE |
| T7 | `greater_than_or_equal` | — | `18` | UNKNOWN |
| T8 | `less_than` | `10.50` | `20` | TRUE |
| T9 | `in` | `"EU"` | `{"EU","UK"}` | TRUE |
| T10 | `in` | `"US"` | `{"EU","UK"}` | FALSE |
| T11 | `in` | — | `{"EU","UK"}` | UNKNOWN |
| T12 | `not_in` | `"US"` | `{"EU","UK"}` | TRUE |
| T13 | `exists` | present | — | TRUE |
| T14 | `exists` | — | — | FALSE |
| T15 | `missing` | — | — | TRUE |
| T16 | `missing` | present | — | FALSE |
| T17 | `not` | operand=TRUE | — | FALSE |
| T18 | `not` | operand=UNKNOWN | — | UNKNOWN |
| T19 | `all` | operands=(TRUE,TRUE) | — | TRUE |
| T20 | `all` | operands=(TRUE,FALSE) | — | FALSE |
| T21 | `all` | operands=(FALSE,UNKNOWN) | — | UNKNOWN |
| T22 | `any` | operands=(FALSE,TRUE) | — | TRUE |
| T23 | `any` | operands=(FALSE,FALSE) | — | FALSE |
| T24 | `any` | operands=(TRUE,UNKNOWN) | — | UNKNOWN |
| T25 | `equals` (field↔field) | `"EU"` | field → `"EU"` | TRUE |
| T26 | `equals` (field↔field) | `"EU"` | field → — (missing) | UNKNOWN |
| T27 | `in` | `2` (integer) | `{ 2.0 (decimal) }` | TRUE |
| T28 | `in` | present | `{}` (empty) | FALSE |

Vectors T21 and T24 are the decisive ones: a determinate operand never overrides
an `UNKNOWN` operand. T25–T26 exercise a field-reference operand; T27 exercises
cross-numeric membership; T28 the empty set.

## 24. Security Considerations

- **Weakness is the safety property.** By forbidding loops, recursion, I/O,
  randomness, and model calls ([Section 20](#20-prohibited-language-features)), CRL
  cannot introduce nondeterminism, hidden state, or unbounded computation. This is
  what lets RFC-0004's determinism guarantee hold end to end.
- **Missing never means false.** The uniform `UNKNOWN`-on-missing rule
  ([Section 14](#14-presence-and-missing-fact-semantics)) and absorbing `UNKNOWN`
  ([Section 16](#16-rule-composition-semantics)) prevent an omitted fact from being
  read as a satisfied or violated condition — closing the most dangerous failure
  mode, where withholding data silently produces a grant or a denial.
- **No silent substitution.** Version handling
  ([Section 11](#11-rule-identifiers-and-versioning)) prevents a rule from being
  evaluated under semantics it was not written for.
- **Errors fail safe.** Malformed rules are rejected, and un-evaluable predicates
  fail to *indeterminate* ([Section 17](#17-error-and-malformed-rule-semantics)),
  never to a grant.
- **Expressivity pressure.** Future operator additions (temporal, jurisdictional)
  MUST preserve totality, determinism, purity, and monotonicity; each addition
  SHOULD receive a safety review, since an over-powerful operator could reintroduce
  the very risks CRL exists to exclude.
- **Bounded evaluation.** Because there is no recursion or iteration (§20),
  evaluation cost is linear in the serialized rule's size and always terminates. A
  deployment MAY additionally bound rule depth and size; a rule exceeding a
  deployment limit is **rejected**, never partially evaluated.

## 25. Compatibility With Future Verifier Work

CRL produces exactly the three-valued rule result RFC-0003 §4.4 composes into a
constitutional verdict, which RFC-0004 D6 consumes. CRL introduces no new verifier
determination and no score; `μ` and `ξ` (RFC-0004 §6) are computed by the verifier
*over* CRL results and are out of scope here. Additional operators or a second
concrete syntax MAY be introduced by a later CRL version under the no-silent-
substitution rule; existing constitutions remain bound to the `crl_version` they
declare.

## 26. Open Questions

- **OQ-1 — JSON-only initially?** Should CRL v1 fix JSON (§21) as its sole concrete
  syntax, or admit an additional surface form (with a shared canonical model)?
- **OQ-2 — Temporal operators.** Do time-relative operators (e.g., before/after a
  timestamp, duration comparisons) belong in RFC-0005 or a later RFC? (They must
  still read time as an admitted field, never a clock — RFC-0002 OM-2.)
- **OQ-3 — Jurisdictional boundary operators.** Do jurisdiction/region boundary
  operators belong here or in a later RFC?
- **OQ-4 — Negation over indeterminate.** This draft defines `not(UNKNOWN) =
  UNKNOWN` (§16), which preserves monotonicity; confirm this is the intended
  semantics, or specify an alternative.
- **OQ-5 — Rule compilation.** Should a canonical compilation/normalization of CRL
  rules (for caching or faster evaluation) be specified now or deferred? Any
  compilation MUST be semantics-preserving and deterministic.
- **OQ-6 — Verifier obligations placement.** Should the verifier's obligations when
  handling CRL (rejection on malformation/version mismatch, fail-safe to
  indeterminate) be normative *here*, or consolidated into the Verifier RFC
  (RFC-0004)? This draft states them here and cross-references RFC-0004.
- **OQ-7 — String normalization.** Should string comparison normalize (e.g., NFC)
  before comparing (§12)? If so, it MUST apply identically to both operands.
- **OQ-8 — Numeric bounds.** **Resolved (v1.1):** `integer` and `decimal` are
  arbitrary-precision and **string-encoded** in serialization (§12, §21), which
  preserves exactness under JCS. A deployment MAY impose explicit bounds as a
  resource limit (§24).

---

## References

### Normative

- **RFC-0001** — *NAct Constitutional Specification* (Accepted, v1.0).
- **RFC-0002** — *LegitimacyContext Specification* (Accepted, v1.0).
- **RFC-0003** — *Constitution Specification* (Accepted, v1.2).
- **RFC-0004** — *Verifier and VerificationResult Specification* (Accepted, v1.1).
- **RFC-0006** — *Constitutional Evaluation Input Schema* (the input a rule reads).
- **RFC 2119** — *Key words for use in RFCs to Indicate Requirement Levels.*
- **RFC 8785** — *JSON Canonicalization Scheme (JCS).*

### Informative

- Prior Intentics Runtime design notes: `docs/object-model.md`,
  `docs/architecture.md`.

---

## Appendix A. Operator Summary

| Operator | Kind | Determinate values | Missing-field result |
|---|---|---|---|
| `equals`, `not_equals` | comparison | TRUE / FALSE | UNKNOWN |
| `greater_than`, `greater_than_or_equal` | comparison (numeric/string) | TRUE / FALSE | UNKNOWN |
| `less_than`, `less_than_or_equal` | comparison (numeric/string) | TRUE / FALSE | UNKNOWN |
| `in`, `not_in` | membership | TRUE / FALSE | UNKNOWN |
| `exists` | presence | TRUE / FALSE | (n/a — tests presence) |
| `missing` | presence | TRUE / FALSE | (n/a — tests presence) |
| `all` | connective | per §16; UNKNOWN absorbing | — |
| `any` | connective | per §16; UNKNOWN absorbing | — |
| `not` | connective | per §16; UNKNOWN preserved | — |

---

*End of RFC-0005 v1.1 (Accepted).*
