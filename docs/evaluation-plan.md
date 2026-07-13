# The Constitutional Evaluation Plan

Sprint 8 introduces a typed, **descriptive** structure that records the intended
path of a *future* constraint evaluation: the `ConstitutionalEvaluationPlan` and
its `ConstitutionalEvaluationStep`. A plan says what *would* be evaluated, and in
what order. It performs no evaluation.

> **What this is not.** A plan is **not** an evaluation and **not** a decision.
> It never evaluates whether a constraint passes or fails, applies policy,
> verifies evidence, processes testimony, scores, judges, enforces, compiles,
> executes, escalates, allows, denies, or decides. It produces no constitutional
> outcome of any kind.

## The objects

Both are exported from the public Runtime API and consumed as
`from intentics.runtime import ...`.

| Object | Describes | Key fields |
|---|---|---|
| `ConstitutionalEvaluationStep` | One intended step, naming one constraint | `identifier`, `constraint_identifier`, `group` |
| `ConstitutionalEvaluationPlan` | An ordered plan for a future evaluation | `identifier`, `trace_id`, `request_identifier`, `created_at`, `steps`, `metadata` |

### `ConstitutionalEvaluationStep`

A step names exactly one constraint (by identifier) that a future evaluation
would consider, and carries its own identifier so steps can be ordered and
de-duplicated. It may also carry an optional **`group`** — a descriptive
grouping/category label (a non-empty string, or absent) used to organize steps
within a plan, for example to record that several steps belong to the same phase.
The group is a *label*, not a judgement: grouping steps is not the same as ranking
or deciding them. When absent, `group` is `None` and is omitted from the
serialized form, so ungrouped steps serialize exactly as before. Crucially, a step
has **no** result, outcome, verdict, or score field — it records only *what would
be looked at* and *how it is grouped*.

### `ConstitutionalEvaluationPlan`

- **`identifier`** — the plan's own identifier.
- **`trace_id`** — a trace/request identifier for correlation.
- **`request_identifier`** — a reference, *by identifier*, to the
  `ConstitutionalRequest` the plan is for. The plan does not embed the request
  itself; it points to it, which keeps the plan lightweight and decoupled.
- **`created_at`** — a timezone-aware creation timestamp, supplied by the caller
  (the plan embeds no clock).
- **`steps`** — the ordered `ConstitutionalEvaluationStep` objects. Order is
  preserved exactly as given.
- **`metadata`** — optional str-to-str grouping/category metadata.

## Structural validation

Construction checks *structure only*, and fails clearly:

- the plan, trace, and request identifiers must be non-empty strings;
- `created_at` must be a timezone-aware `datetime`;
- every step must be a well-formed `ConstitutionalEvaluationStep`;
- **step identifiers must be unique** within a plan (a duplicate raises
  `ValueError`); and
- `metadata` must be a str-to-str mapping.

Both objects are frozen dataclasses, provide `to_dict()`/`from_dict()` with
round-trip identity, and use only the standard library.

## Why planning is separate from evaluation

Deciding *what* to evaluate, and in *what order*, is a different concern from
*doing* the evaluation. Separating them means:

- **A clean seam.** A future evaluation module will *read* a plan and carry out
  its steps. The plan itself never gains the ability to evaluate.
- **Inspectability.** Because the plan is descriptive data, it can be
  serialized, logged, and reviewed before anything acts on it.
- **No premature commitments.** The plan presupposes nothing about *how* a
  constraint will be judged — only which constraints are in scope and in what
  order they are intended to be considered.

## Why ordering constraints is not judging them

An order is a sequence, not a verdict. Saying "consider constraint A, then B"
expresses intent about *sequence*; it says nothing about whether A or B is
satisfied, and nothing about whether the request should be permitted. A plan
that lists a constraint first does not favour it, weight it, or decide it. The
step objects deliberately carry no pass/fail, score, or outcome field, so there
is nowhere for a judgement to hide.

## How future Runtime modules will consume the plan

A future evaluation module will accept a plan (and the constraints its steps
reference, resolved via the [constraint registry](constraint-registry.md)),
work through the ordered steps, and return its *own* result — most likely a
[`RuntimeResult`](result-envelope.md). It will not add evaluation behaviour to
the plan objects defined here. Applications continue to import only the public
Runtime API; see [architecture.md](architecture.md) for the import contract.
