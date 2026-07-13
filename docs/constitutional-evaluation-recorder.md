# The Constitutional Evaluation Recorder

Sprint 17 adds the **Constitutional Evaluation Recorder**: a small Runtime service
that constructs `ConstitutionalEvaluationRecord` objects (Sprint 16) from existing
Runtime artifacts. It is the single, controlled construction path for audit
records — so applications do not hand-assemble them inconsistently. It records; it
does not persist, verify, interpret, or decide.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as one symbol,
`ConstitutionalEvaluationRecorder`, with one method:

```python
recorder.record(
    evaluation_input,            # a closed RFC-0006 ConstitutionalEvaluationInput
    result,                      # a CRLRuleSetEvaluationResult
    *,
    record_id=None,              # caller-supplied, else a uuid4 is minted
    created_at=None,             # caller-supplied (aware), else now(UTC)
    rule_set_reference=None,     # optional
    metadata=None,               # optional string-to-string
) -> ConstitutionalEvaluationRecord
```

It **derives** the record's `trace_id`, `request_identifier`, and
`evaluation_input_reference` from the two artifacts, **enforces trace/result
integrity**, and mints the operational `record_id` / `created_at` when omitted.

## What it is not

The recorder **constructs records only**. It does **not**:

- persist, write an audit log, hash, sign, or attest records;
- verify records or evaluate anything;
- interpret the per-rule outcomes — it computes no summary, counts no verdicts,
  and produces no aggregate result;
- decide legitimacy or emit any allow / deny / authorize / enforce / escalate
  outcome.

## Why controlled record construction belongs inside the Runtime

An audit record binds several artifacts and carries an integrity rule (the record
must correspond to the result it embeds). If every application assembled records by
hand, references would drift, integrity checks would be forgotten, and identifier
and timestamp policy would vary between callers. Centralising construction in the
Runtime — the sole home of constitutional logic — gives one correct, consistent
path and keeps applications as pure consumers. The recorder *derives* references
from the artifacts precisely so a caller cannot bind mismatched ones by accident.

## Why recording is not verification

Recording captures *what was evaluated* and preserves the result; **verification**
(RFC-0004) would adjudicate an NAct against a LegitimacyContext and produce a
determination with `μ`/`ξ` scores. The recorder does none of that: it neither
inspects nor judges the outcomes it stores. A record is evidence to be verified
later, not a verification.

## Why recording is not constitutional decisioning

A constitutional **decision** would compose the per-rule outcomes under a
constitution's structure (RFC-0003) into a single ruling. The recorder never looks
inside `result.outcomes`; it only binds and preserves. Producing a decision is a
later, separately-reviewed layer.

## Record identifier policy

`record_id` is **caller-supplied when given, otherwise minted** as a `uuid4`
string. This follows the Runtime's existing operational-construction convention:
the request builder, intake validator, and input projection all mint a `uuid4`
identifier when the caller omits one. Supplying `record_id` explicitly yields a
fully reproducible record; omitting it is a convenience for the common case. An
empty or non-string `record_id`, when supplied, is rejected by the record's own
validation.

## Timestamp policy

`created_at` follows Sprint 16 exactly: it is an **operational** timestamp that
belongs to *the record*, not to any CRL verdict, and it must be timezone-aware.
The recorder supplies it — caller-supplied when given, otherwise `now(UTC)` — the
same convention the input projection uses for its own `created_at`. The record
dataclass itself embeds no clock; the recorder, an operational service, is where
the time is read. **Pure CRL verdict results (`CRLEvaluationResult`,
`CRLRuleSetEvaluationResult`) remain timestamp-free**, including the result
embedded in the record.

> The Runtime keeps its *pure evaluation* layers clock-free and randomness-free.
> The recorder is an *operational construction* layer, so — like the builder and
> projection — it may mint a uuid and read the clock. Callers who need fully
> deterministic records supply both `record_id` and `created_at`.

## Trace/result integrity rule

The recorder requires `evaluation_input.trace_id == result.trace_id` — i.e. the
result was produced from *that* input. If they differ, construction fails clearly
with a `ValueError`, because binding an input reference to an unrelated result
would produce an incoherent audit record. Because the record's `trace_id` is then
derived from the (verified) shared value, the Sprint 16 record-level integrity
check is satisfied and acts as a backstop.

## Why no aggregate surface exists

The recorder adds no overall verdict, summary, counts, score, or
allow/deny/authorize/compliant/legitimacy/enforce/escalate field — any of which
would be the first step of a constitutional decision. The produced record exposes
only its references, the embedded `result`, `created_at`, and `metadata`. Callers
read per-rule detail via `record.result.outcomes`.

## How future verifier/audit modules may consume records later

The recorder is the stable entry point that produces records; later layers may
consume them:

- a **constitution / decision** layer could read `record.result.outcomes` and
  compose them under RFC-0003 into a decision, leaving the record as untouched
  evidence of what was evaluated;
- a **verifier / audit** layer (RFC-0004) could persist, hash, sign, or attest
  records — **out of scope here** (this sprint adds none of that) — to build a
  tamper-evident trail;
- tooling could serialize `record.to_dict()` for logs or inspection.

None of those exist yet. Sprint 17 delivers the controlled construction path and
nothing more.
