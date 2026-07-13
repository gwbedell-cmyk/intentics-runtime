# The Constitutional Evaluation Record

Sprint 16 adds the **Constitutional Evaluation Record**: a typed, immutable,
in-memory audit record for a completed CRL rule-set evaluation run (Sprint 15). A
`ConstitutionalEvaluationRecord` *binds together* — by reference — **what** was
evaluated (the request), against **what** closed input (RFC-0006), using **which**
rule set, and the **per-rule outcomes** that were produced (the embedded
`CRLRuleSetEvaluationResult`). It records; it does not decide.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as a single symbol,
`ConstitutionalEvaluationRecord`, with these fields:

| Field | Meaning |
|---|---|
| `record_id` | identifier of this audit record |
| `trace_id` | the evaluation's trace id (must match the embedded result's `trace_id`) |
| `request_identifier` | reference to the originating request |
| `evaluation_input_reference` | reference to the closed RFC-0006 input (typically its trace id) |
| `result` | the embedded `CRLRuleSetEvaluationResult`, preserved whole |
| `created_at` | timezone-aware timestamp **of the record** (operational audit metadata) |
| `rule_set_reference` | optional reference to the rule set, if the caller has one |
| `metadata` | optional descriptive string-to-string metadata |

It offers structural validation and explicit `to_dict` serialization — nothing
else.

## What it is not

The record adds **no interpretation** to what it holds. It has:

- **no aggregate verdict** and **no summary counts**;
- **no** allow / deny / authorize / compliant / enforce / escalate field;
- **no** score, rank, risk, legitimacy, or decision field.

It is not a constitution evaluation, a verifier, a decision, a persistence layer,
an audit-log writer, or a signing/attestation mechanism. It is an in-memory value
object that binds and preserves.

## Why recording an evaluation is not constitutional decisioning

Recording *that* an evaluation happened — and preserving its ordered per-rule
outcomes verbatim — is not the same as ruling on them. A constitutional
**decision** would require composing those outcomes under a constitution's
structure (RFC-0003), adjudicating against the LegitimacyContext (RFC-0004), and
computing the `μ`/`ξ` scores. The record does none of that; it deliberately
exposes no surface on which such a decision could masquerade. Combining outcomes
into a decision is a later, separately-reviewed layer.

## Why pure CRL verdicts remain timestamp-free

A CRL verdict is a **pure function** of `(rule, input)` (RFC-0005 §18): the same
rule over the same input must always give the same result, so it can read no clock
and carries **no timestamp**. This holds for every `CRLEvaluationResult` and for
the `CRLRuleSetEvaluationResult` — including the one embedded inside a record.
Making a verdict carry time would make it non-reproducible and would blur a
constitutional truth-state into an operational event.

## Whether the record carries a timestamp, and why

**Yes** — but it belongs to the *record*, not to the verdict. A
`ConstitutionalEvaluationRecord` is an **operational audit** entry, and "when this
audit entry was created" is legitimately part of it. So `created_at` records the
record's creation time, while the embedded CRL results stay timestamp-free.

Crucially, `created_at` is **supplied by the caller** and must be timezone-aware;
the record embeds no clock and reads no time itself. This keeps the whole Runtime
clock-free (the same discipline as the operational `RuntimeResult` envelope) — the
timestamp is data handed in, not a side effect performed inside.

## Why there is no aggregate surface

An "overall verdict", a count of granted/not_granted/indeterminate, or an
allow/deny field would each be the **first step of a constitutional decision** —
exactly the boundary this sprint must not cross. The record therefore exposes only
`trace_id`, the references, the embedded `result`, `created_at`, and `metadata`.
Callers that want to inspect the run read the per-rule outcomes on
`record.result.outcomes` directly; any aggregation is the caller's (or a future
decision module's) responsibility, not the record's.

## Referencing vs. embedding

The record **embeds** the `CRLRuleSetEvaluationResult` (an immutable frozen value)
so the audit entry is self-contained. It holds the request, input, and rule set by
**string reference** rather than embedding them: the request and input are
identified by their identifiers/trace, and a `CRLRuleSet` is a *mutable*
collection with no intrinsic identifier, so embedding it could let the record
observe later mutation. `rule_set_reference` is therefore optional ("if
available"), and nothing the record holds is mutated by constructing it.

## How future verifier/audit modules may consume records

The record is designed as a stable hand-off point:

- a **constitution / decision** layer could read `record.result.outcomes` and
  compose them under RFC-0003 to produce a decision — leaving this record
  untouched as the evidence of *what was evaluated*;
- a **verifier / audit** layer (RFC-0004) could persist, hash, sign, or attest
  records — deliberately **out of scope here**; this sprint adds no persistence,
  hashing, or signing — to build a tamper-evident trail;
- tooling could serialize `record.to_dict()` for logs or inspection.

None of those exist yet. Sprint 16 delivers the binding record and nothing more.
