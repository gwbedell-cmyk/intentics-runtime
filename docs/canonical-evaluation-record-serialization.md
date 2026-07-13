# Canonical Evaluation Record Serialization

Sprint 18 adds **deterministic canonical serialization** for a
`ConstitutionalEvaluationRecord` (Sprint 16): the same record content always
serializes to exactly the same bytes. It is the stable substrate that future
hashing, signing, attestation, and verifier modules will consume — and nothing
more.

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `EvaluationRecordCanonicalizer` | `canonicalize(record) -> bytes` |
| `EvaluationRecordCanonicalizationError` | structured error for invalid/unserializable input |

`canonicalize` returns the **UTF-8 bytes of canonical JSON** for the record —
bytes because that is what a future hash or signature is computed over. A caller
who wants text can `.decode("utf-8")`.

## What it is not

Canonical serialization is **not proof**. It does **not**:

- hash, sign, attest, or verify anything;
- persist or write an audit log;
- interpret the per-rule outcomes, compute a summary, or count verdicts;
- decide anything, or add any allow / deny / authorize / enforce / escalate field.

It **adds nothing** to the record: no hash, signature, attestation, verifier
result, decision, aggregate verdict, summary, count, or score. It is a pure,
faithful re-encoding of what the record already holds.

## Why canonicalization precedes hashing / signing / verifier work

A hash or signature is only meaningful if the *same content* always produces the
*same bytes*. Python dictionaries, `to_dict` orderings, and default JSON output do
not guarantee that on their own. So before the Runtime can hash or verify records,
it needs **one** agreed, deterministic byte representation. This sprint builds that
substrate — deliberately *without* any hashing or signing, so the canonical form
can be reviewed and fixed in place before proof layers depend on it.

## Canonical JSON policy

The canonical form is JSON produced from the record's own `to_dict`, with:

- **sorted object keys** (recursively) — key insertion order never affects the
  bytes;
- **stable, compact separators** (`","` and `":"`) — no whitespace;
- **UTF-8** output (`ensure_ascii=False`) — a faithful text encoding, not an
  ASCII-escaped one;
- **no `NaN` / `Infinity`** (`allow_nan=False`) — non-standard JSON tokens are
  rejected;
- **array order preserved** — the per-rule `outcomes` list order is meaningful
  (rule insertion order, Sprint 15) and already deterministic, so it is kept
  as-is. Only *object key* order is normalized.

Every value a record serializes to is a string, `null`, or a nested object/array
of those — there are no floats or integers — so there are no number-formatting
ambiguities to resolve. (If a future record field introduces numbers, this policy
would need a number-canonicalization rule; it is called out here so that change is
deliberate.)

## Timestamp handling

The record's operational `created_at` (Sprints 16–17) is preserved verbatim in the
canonical form, as an ISO-8601 string. The embedded CRL verdict results
(`CRLEvaluationResult`, `CRLRuleSetEvaluationResult`) carry no timestamp and gain
none here: **pure CRL verdicts remain timestamp-free**, even inside the canonical
bytes. So `created_at` appears exactly once — at the record level.

## Metadata handling

Metadata is serialized as a JSON object with **sorted keys**, so two records that
differ only in the *insertion order* of their metadata produce byte-identical
canonical output. The record's own validation (Sprints 16–17) guarantees metadata
is string-to-string, so it is always serializable; a record whose content is
somehow not serializable fails clearly (see below) rather than producing a raw
`TypeError`.

## Structured errors

`canonicalize` raises `EvaluationRecordCanonicalizationError` (carrying a
`RuntimeErrorDetail`) for:

- **invalid record input** — anything that is not a
  `ConstitutionalEvaluationRecord` (code `invalid_record`);
- **unserializable content** — an unserializable metadata value or unsupported
  nested value (code `unserializable_record`). This is a defensive backstop: a
  well-formed record is always serializable, so this path only triggers if a
  record's invariants have been bypassed.

## Why canonical serialization is not proof or verification

Determinism is a *precondition* for proof, not proof itself. Canonical bytes say
"this is exactly what the record contains, encoded stably" — they make **no**
claim that the record is authentic, untampered, authorized, or legitimate.
Establishing those is the job of the future hashing/signing (integrity) and
verifier (RFC-0004, legitimacy) layers, which will *consume* these bytes. Keeping
canonicalization free of any such claim is what lets those layers be built on a
trustworthy, reviewable substrate.

## Why no aggregate surface exists

The canonical form is a faithful re-encoding of the record, and the record itself
carries no aggregate verdict, summary, counts, score, or decision field. The
canonicalizer adds none either. Any aggregation would be the first step of a
constitutional decision — out of scope for a serialization substrate.

## How future modules may consume the canonical form

- an **integrity** layer could hash and/or sign `canonicalize(record)` to produce
  a tamper-evident digest or signature — **out of scope here**;
- a **verifier / audit** layer (RFC-0004) could compare canonical bytes, or verify
  a signature over them, as part of adjudication — **out of scope here**;
- tooling could store or transmit the canonical bytes as a stable record identity.

None of those exist yet. Sprint 18 delivers the deterministic substrate and
nothing more.
