# The Authority Record Query

Sprint 28 adds the **Authority Record Query**: a deterministic way to filter
stored `AuthorityRecord` objects by their explicit fields. It selects *candidate*
records for a future authority-resolution layer to reason over. It performs **no**
authority resolution and makes **no** decision.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as two symbols:

| Symbol | Role |
|---|---|
| `AuthorityRecordQuery` | typed, immutable filter criteria over explicit record fields |
| `AuthorityRecordQueryEngine` | runs a query over a snapshotted source, returning matches in order |

Usage: construct an engine over a source (an `AuthorityRecordRegistry` or any
iterable of records), then `run` a query:

```python
engine = AuthorityRecordQueryEngine(registry)          # snapshots the source
candidates = engine.run(AuthorityRecordQuery(status=AuthorityStatus.ACTIVE))
```

## Supported filters

Every `AuthorityRecordQuery` field is optional; a field left `None` is not
applied. Each is matched by **literal equality or membership** on an explicit
record field:

| Filter | Matches |
|---|---|
| `authority_id` | exact `record.authority_id` |
| `authority_version` | exact `record.authority_version` |
| `issuer_principal_id` | exact `record.issuer_reference.principal_id` |
| `subject_principal_id` | exact `record.subject_reference.principal_id` |
| `status` | exact `AuthorityStatus` value (no precedence) |
| `purpose` | literal membership in `record.purposes` |
| `scope` | literal membership of an exact `AuthorityScope` in `record.scopes` |
| `jurisdiction` | exact `record.jurisdiction` |

The `issuer_reference` / `subject_reference` filters are keyed on the referenced
principal's **`principal_id`** — its stable RFC-0007 §9 identity. Role
(`principal_kind`) and `key_reference` are not identity and are not matched; the
field names `issuer_principal_id` / `subject_principal_id` say so plainly.

## AND semantics for combined filters

Multiple set filters are combined with **AND**: a record matches only if it
satisfies *every* provided filter. Filters are never OR-ed and never ranked; the
result is exactly the intersection.

## Ordering policy

Results preserve the **source's iteration order** — for an `AuthorityRecordRegistry`
that is insertion order (Sprint 26), for a list/tuple it is list order. The engine
takes a **snapshot** of its source at construction, so ordering (and membership) is
fixed at that point; later mutations of a live registry are not reflected (build a
new engine for a fresh view). Output is deterministic: the same snapshot and query
always yield the same tuple.

## Empty-query behavior

**An empty query (no fields set) returns all snapshotted records**, in order. This
is the smallest, most conventional policy — a filter with no predicate is the
identity — and needs no special-casing (with no filters, every record satisfies
the vacuous AND). `AuthorityRecordQuery().is_empty()` reports this state.

## No-match behavior

**No match returns an empty tuple `()`, never an error.** An absent candidate set
is a normal, expected result of candidate selection, not a failure.

## Invalid-query behavior

- **Unsupported query field → `TypeError`.** `AuthorityRecordQuery` is a typed
  dataclass, so an unknown keyword (e.g. `role=...`) is rejected at construction.
- **Malformed query value → `TypeError`/`ValueError`.** A non-string or empty
  string for a string filter, a non-`AuthorityStatus` `status`, or a
  non-`AuthorityScope` `scope` fails clearly. Nothing is coerced.
- **Invalid source or query object → `TypeError`.** A non-iterable source, a
  source item that is not an `AuthorityRecord`, or a `run` argument that is not an
  `AuthorityRecordQuery` fails clearly.

## What it is not

Querying candidates is **not** resolving authority. The query:

- does **not** select the highest/latest version, collapse versions, or apply
  supersession — all matching versions of an `authority_id` are returned
  (RFC-0007 §22 version selection is a resolver's job);
- does **not** resolve or evaluate delegation chains;
- does **not** check revocation, or compute `active`/`expired` from `valid_from` /
  `valid_until` — status filtering is *exact stored value* only;
- does **not** apply the RFC-0007 §20.3 status precedence (status filtering is
  exact-value; precedence is never used to rank or select);
- does **not** apply trust policy, validate attestations, or evaluate packages;
- does **not** infer applicability — purpose/scope/jurisdiction filters are
  **literal**, so a `["*"]`-purpose record does not match a concrete purpose and a
  `jur:global` record does not match a `jur:eu` filter (that would be RFC-0007
  §12–§15 coverage matching, i.e. resolution);
- does **not** enforce, score, escalate, or produce any allow/deny/authorize
  outcome.

A returned `active` record is neither *trusted* (a trust-policy concern, RFC-0007
§25 / RFC-0010) nor *authorized* (a decisioning concern, §26). The engine returns
records; it makes no judgment about them, and exposes no resolve/select/authorize
surface.

## Why version selection and supersession are deferred

RFC-0007 §22 defines a newer version as *superseding* an older one and says
"resolution uses the highest applicable version." Choosing that version is a
**resolution** decision that depends on an as-of time and the full set of admitted
material — it is not a property of any single record. The query deliberately
returns *all* matching versions so a later resolver can apply supersession with the
full context; collapsing versions here would bake a resolution policy into
candidate selection and hide alternatives the resolver may need (§28 conflicts).

## How it relates to AuthorityRecord and the registry

The query is a pure *consumer* of Sprint 25 records and the Sprint 26 registry. It
reads only explicit record fields (never mutating them), accepts a registry or any
record iterable as its source, and — like the registry — adds no interpretation of
what a record *means*.

## How future authority-resolution modules may consume query results

A future resolver (RFC-0007 §8 layer 3; RFC-0011) will use the query to **narrow**
the admitted material before reasoning:

- select candidate grants for a demand's subject/issuer/scope/purpose/jurisdiction
  with a single AND-combined query, then apply the *resolution* semantics the query
  refuses to — version supersession (§22), chain assembly and attenuation (§16–§17),
  revocation/suspension facts (§19), temporal evaluation (§18), and §20.3 status
  combination (via `combine_authority_statuses`);
- treat the ordered candidate tuple as a stable, deterministic input, re-running
  queries as its admitted material changes.

Sprint 28 fixes only the deterministic candidate selection the later modules will
call; it takes no step toward resolution itself.
