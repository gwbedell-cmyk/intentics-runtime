# The Runtime Result Envelope

Sprint 4 introduces a standard, typed container for the outcome of future
Runtime operations: the **result envelope**. It gives every Runtime operation a
consistent way to return a status, an optional payload, structured error
information, metadata, a trace identifier, and a creation timestamp.

> **What this is not.** The result envelope is **infrastructural**, not
> constitutional. It makes no decisions. `ResultStatus.SUCCESS` means an
> *operation ran and produced a result* — it is **not** an allow/deny verdict,
> a score, a judgement, or any constitutional outcome. No policy evaluation,
> verification, testimony, evidence validation, scoring, escalation, compiler,
> verifier, or execution behaviour exists here.

## The objects

All three are exported from the public Runtime API and consumed as
`from intentics.runtime import ...`.

| Object | Describes | Key fields |
|---|---|---|
| `ResultStatus` | Whether an operation completed | `SUCCESS`, `FAILURE` |
| `RuntimeErrorDetail` | Structured information about a failure | `code`, `message`, `details` |
| `RuntimeResult` | The outcome envelope of an operation | `status`, `trace_id`, `created_at`, `payload`, `error`, `metadata` |

### `RuntimeResult` fields

- **`status`** — a `ResultStatus` (`SUCCESS` or `FAILURE`).
- **`trace_id`** — a non-empty identifier tying the result to a request or
  operation trace.
- **`created_at`** — a timezone-aware `datetime`. Callers supply it explicitly;
  the envelope embeds no clock, which keeps it deterministic and testable.
- **`payload`** — an optional, opaque `str`-to-`str` mapping. The envelope never
  interprets it.
- **`error`** — an optional `RuntimeErrorDetail`.
- **`metadata`** — a `str`-to-`str` mapping for out-of-band information.

## Why infrastructural rather than decisional

Future Runtime modules — a compiler, a verifier, and eventually constitutional
operations — will need to return results in a uniform shape so that callers can
handle success and failure consistently. Defining that shape now, before any
such operation exists, means:

- **Uniformity.** Every future operation returns the same envelope; consumers
  learn one result contract.
- **A clean seam.** Decision logic, when it is built, will *populate* an
  envelope. It will not redefine what a result looks like, and the envelope
  will not encode the decision — the envelope only reports that an operation
  produced an outcome.
- **No premature commitments.** Nothing here presupposes *what* operations will
  do or *how* they will decide anything.

## Design characteristics

- **Typed and immutable.** `RuntimeResult` and `RuntimeErrorDetail` are frozen
  dataclasses; mappings are stored as read-only proxies.
- **Structurally validated.** Construction checks structure only — required
  fields present and non-empty, correct field types, a timezone-aware
  timestamp. Two structural *consistency* invariants keep the two states clean:
  a `FAILURE` must carry an `error`, and a `SUCCESS` must not. These are
  envelope-shape rules, not constitutional judgements.
- **Structured errors.** Failures are represented by a `RuntimeErrorDetail`
  (code, message, details), never by a loose string alone.
- **Explicitly serializable.** Each object provides `to_dict()` and
  `from_dict()`, with round-trip identity
  (`type(x).from_dict(x.to_dict()) == x`). `status` serializes to its string
  value and `created_at` to an ISO 8601 string, so `json.dumps(x.to_dict())`
  just works.
- **Dependency-free.** Standard library only.

## How future Runtime modules will use it

A future operation will accept its own inputs (for example, a
`ConstitutionalRequest` from the [object model](object-model.md)), do its work
in the Runtime's private namespace, and return a `RuntimeResult`:

- on success, with an optional `payload` describing the operation's output; and
- on failure, with a `RuntimeErrorDetail` describing what went wrong.

The envelope's `status` will report whether the *operation* ran — never a
constitutional verdict. Consumers (applications and examples) will continue to
import only the public Runtime API. See [architecture.md](architecture.md) for
the import contract.
