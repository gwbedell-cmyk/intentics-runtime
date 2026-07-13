# The Constitutional Object Model

Sprint 3 introduces the first foundational data model of the Intentics Runtime:
a small set of typed, immutable objects that describe the **inputs and
boundaries** of constitutional computation.

> **What this is not.** This model does not make decisions. It performs no
> policy evaluation, verification, testimony, evidence validation, scoring,
> judgement, escalation, compilation, or enforcement. None of that behaviour
> exists in the Runtime yet. The model is *descriptive*, not *decisive*.

## The objects

All six objects are exported from the public Runtime API and consumed as
`from intentics.runtime import ...`.

| Object | Describes | Key fields |
|---|---|---|
| `ConstitutionalActor` | An entity that may take an action (identity only) | `identifier`, `roles`, `attributes` |
| `ConstitutionalAction` | An action that may be contemplated | `identifier`, `description`, `parameters` |
| `ConstitutionalContext` | The situational context of a request | `identifier`, `attributes` |
| `ConstitutionalConstraint` | A single named boundary condition (inert) | `identifier`, `description` |
| `ConstitutionalBoundary` | A named grouping of related constraints | `identifier`, `description`, `constraints` |
| `ConstitutionalRequest` | A complete request aggregating the above | `identifier`, `actor`, `action`, `context`, `boundaries`, `constraints`, `metadata` |

A `ConstitutionalRequest` composes the others: it records *who* (`actor`) would
do *what* (`action`), in *what situation* (`context`), under *which limits*
(`boundaries`, each grouping `constraints`). Constraints may also be listed
directly on the request via `constraints` when they do not belong to a named
boundary, and free-form `metadata` (a str-to-str mapping) may accompany the
request. Crucially, it has **no** result field — no verdict, allowance, denial,
or score — because the Runtime decides nothing yet.

> The `constraints` and `metadata` fields default to empty and were added in
> Sprint 6 to give the [request builder](request-builder.md) an honest place for
> standalone constraints and metadata. Both are purely descriptive.

## Why descriptive rather than decisive

Constitutional Computation will eventually reason about requests. That
reasoning must operate on a stable, well-typed description of its inputs. By
building the description first — and proving, with tests, that it decides
nothing — we get:

- **A clean seam.** Future decision modules will *consume* these objects; they
  will not redefine what a request is.
- **Safety by construction.** The objects are immutable (frozen dataclasses),
  so a consumer cannot accidentally mutate a request while "processing" it.
- **No premature commitments.** Nothing here presupposes *how* decisions will
  be made. We have described the problem's inputs without answering it.

## Design characteristics

- **Typed and immutable.** Each object is a frozen dataclass. Sequences are
  normalized to tuples and mappings to read-only proxies, so instances cannot
  be mutated after construction.
- **Structurally validated.** Construction checks *structure only* — required
  fields are present and non-empty, and field types are correct. Structural
  validation asks "is this well-formed data?", never "is this constitutionally
  acceptable?". Violations raise `TypeError` (wrong type) or `ValueError`
  (missing/empty required field) with a clear message.
- **Explicitly serializable.** Each object provides `to_dict()` and a
  `from_dict()` classmethod. Round-tripping is an identity: for any object `x`,
  `type(x).from_dict(x.to_dict()) == x`. Because dicts contain only strings,
  lists, and nested dicts, `json.dumps(x.to_dict())` just works.
- **Dependency-free.** The model uses only the Python standard library.

## How future Runtime modules will consume it

Later, individually reviewed sprints will build modules that *read* these
objects — for example, a compiler that translates a constitution into an
internal form, or a verifier that checks a request against boundaries. Those
modules will:

- accept these objects as inputs (never redefine them),
- live inside the Runtime's private namespace until they expose a reviewed
  public API, and
- return their *own* result types; they will not add decision fields or methods
  to the descriptive objects defined here.

Consumers (applications and examples) will continue to import only the public
Runtime API. See [architecture.md](architecture.md) for the import contract.
