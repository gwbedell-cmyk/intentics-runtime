# The Authority Resolution Input

Sprint 29 adds the **Authority Resolution Input**: the closed, typed input object
that a *future* authority resolver may consume. It pins down the exact authority
question being asked and the candidate records admitted for it. It performs **no**
resolution and makes **no** decision.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as one symbol,
`AuthorityResolutionInput` — a frozen, structurally validated object binding the
RFC-0007 §7 *authority demand* to its admitted candidate records:

| Field | Obligation | Meaning |
|---|---|---|
| `resolution_id` | required | stable identifier of this resolution question |
| `trace_id` | required | the request/trace this question belongs to |
| `subject_principal_id` | required | the demand's subject, by RFC-0007 §9 identity (`principal_id`) |
| `required_purpose` | required | the purpose authority is demanded for (§13) |
| `candidate_authority_records` | required (may be empty) | the admitted candidate grants (§8), preserved verbatim |
| `required_scope` | optional | the demanded scope (§12), an exact `AuthorityScope` |
| `required_jurisdiction` | optional | the demanded jurisdiction token (§15) |
| `evaluation_time` | optional | the as-of instant (§7, §18); timezone-aware if present |
| `metadata` | optional | descriptive string-to-string metadata |

It offers `to_dict()` and validates every field structurally (malformed values
fail loudly); an unknown constructor keyword is a `TypeError`.

## Why closed resolver input is required

Before the Runtime resolves authority, resolution must read from **one explicit
object**, not from arbitrary registries, application state, network sources, a
clock, or hidden context. This is the same discipline as the RFC-0006 evaluation
input: a resolver is a pure function of admitted material (RFC-0007 §8), so the
material must be closed and inspectable. `AuthorityResolutionInput` is that closed
surface — it holds only what the caller supplies, reads nothing else, and infers
nothing from missing data. This makes any future resolution deterministic,
reproducible, and auditable.

## Required fields

`resolution_id`, `trace_id`, `subject_principal_id`, `required_purpose`, and
`candidate_authority_records` must all be provided. The first four are non-empty
strings; `candidate_authority_records` must be a sequence of `AuthorityRecord`
objects (empty is allowed — see below). The optional fields default to absent and
are validated only when present.

## Candidate record policy

Candidate records are **preserved verbatim, in order, without selection**. The
input:

- normalizes the sequence to an immutable tuple, preserving the caller's order;
- keeps **all versions** of an `authority_id` — it never selects a latest/highest
  version, collapses versions, or applies supersession (RFC-0007 §22);
- never mutates a candidate record (the stored records are the very objects passed
  in);
- **permits an empty candidate list** — a resolution with no admitted candidates is
  a valid closed question (a resolver would later report `indeterminate` with
  reason `no_covering_grant`, RFC-0007 §27). The field is still *required* (it must
  be supplied), but it may be empty.

## Duplicate candidate policy

**Duplicates are preserved**, not rejected or deduplicated. The input is a faithful
record of exactly what was admitted for the question; imposing uniqueness would be
a form of selection/collapse, which this sprint forbids (unlike the Sprint 26
registry, which *stores* records and dedupes by identity, this object *transports* a
demand's admitted material and keeps it verbatim). A resolver may deduplicate or
select later, with full context.

## evaluation_time / reference_time policy

`evaluation_time` is **optional**. RFC-0007 §18 states that an absent as-of time
resolves the temporal predicate as `indeterminate` — a *resolver* concern — so the
input need not require one. When present it is **input data only**: it must be
timezone-aware, it is **never** sourced from a clock (omitting it leaves it `None`,
not "now"), and **no expiry is computed from it** in this sprint. Resolvers will
read it later; this object only carries it.

## What it is not

Defining the resolution question is **not** answering it. The input:

- does **not** resolve authority or locate a covering grant;
- does **not** select a latest/highest version, collapse versions, or apply
  supersession;
- does **not** evaluate delegation chains, or check revocation/suspension;
- does **not** compute `active`/`expired`/`revoked`/`suspended`/`indeterminate`,
  or apply the RFC-0007 §20.3 status precedence;
- does **not** apply trust policy, validate attestations, or evaluate packages;
- does **not** call the clock, access a registry, or reach the network/filesystem;
- does **not** enforce, score, escalate, or produce any allow/deny/authorize
  outcome.

A candidate `active` record is neither *trusted* (a trust-policy concern, RFC-0007
§25 / RFC-0010) nor *authorized* (a decisioning concern, §26). The object carries
records; it makes no judgment about them, and exposes no resolve/select/authorize
surface.

## How it relates to AuthorityRecord, the registry, and the query

- It carries Sprint 25 **`AuthorityRecord`** objects as its candidates (validated,
  never mutated).
- A caller typically draws those candidates from a Sprint 26
  **`AuthorityRecordRegistry`** and/or narrows them with a Sprint 28
  **`AuthorityRecordQuery`** — then hands the resulting records to this input. The
  input itself never touches the registry or runs a query; it receives an explicit
  record sequence. This keeps candidate *sourcing* (registry/query, a caller
  concern) separate from the closed resolver *input* (this object).

## Why this sprint does not resolve authority

Resolution — locating a covering, valid, unrevoked, in-scope/purpose/jurisdiction,
in-time chain and combining statuses under §20.3 — is a substantial, separately
reviewed computation. Fixing the *input* first, in isolation, lets its shape and
closed-input discipline be reviewed before any resolver depends on it, exactly as
the RFC-0006 input was fixed before the CRL evaluator consumed it.

## How future authority-resolution modules may consume this object

A future resolver (RFC-0007 §8 layer 3; RFC-0011) will take an
`AuthorityResolutionInput` as its **sole** input and:

- read the demand (`subject_principal_id`, `required_purpose`, `required_scope`,
  `required_jurisdiction`, `evaluation_time`) and match it against the candidates;
- assemble and validate delegation chains among the candidates, apply supersession
  (§22), apply explicitly-carried revocation semantics, evaluate the temporal
  window against `evaluation_time` (§18), and combine statuses with
  `combine_authority_statuses` under the §20.3 precedence;
- return an authority status / coverage condition, reporting `indeterminate` for
  missing or conflicting authority (§27–§28) rather than fabricating a grant.

Sprint 29 fixes only the closed input the resolver will read; it takes no step
toward resolution itself.
