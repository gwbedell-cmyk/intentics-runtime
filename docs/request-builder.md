# The Constitutional Request Builder

Sprint 6 introduces a minimal, typed **builder** for assembling
[`ConstitutionalRequest`](object-model.md) objects: a single, controlled
construction path so that applications do not hand-assemble requests in
inconsistent ways.

> **What this is not.** The builder is **infrastructural construction**, not
> evaluation. It NEVER evaluates, applies, scores, judges, enforces, verifies,
> compiles, executes, escalates, or decides anything. Building a request is not
> the same as evaluating one — the builder produces a descriptive request object
> and stops there.

## The object

`ConstitutionalRequestBuilder` is exported from the public Runtime API and
consumed as `from intentics.runtime import ConstitutionalRequestBuilder`.

It is a small fluent builder: each `with_*` / `add_*` method returns the
builder, and `build()` produces the request.

```python
request = (
    ConstitutionalRequestBuilder()
    .with_actor(actor)
    .with_action(action)
    .with_context(context)
    .add_boundary(boundary)          # zero or more
    .add_constraint(constraint)      # zero or more
    .with_metadata({"origin": "app"})  # optional
    .with_identifier("req-001")        # optional
    .build()
)
```

### Methods

- **`with_actor(actor)`**, **`with_action(action)`**, **`with_context(context)`**
  — set the three required parts.
- **`with_identifier(identifier)`** — set an optional non-empty trace/request
  identifier. If none is set, `build()` generates one.
- **`add_boundary(boundary)`** — attach a boundary (call zero or more times).
- **`add_constraint(constraint)`** — attach a standalone constraint (call zero or
  more times).
- **`with_metadata(metadata)`** — set optional str-to-str metadata.
- **`build()`** — assemble and return the `ConstitutionalRequest`.

## Validation and failure behaviour

The builder validates *structure* only, and fails clearly:

- **Required parts.** `build()` raises `ValueError` if the actor, action, or
  context has not been set (`"actor is required"`, and so on).
- **Wrong types.** `with_actor` / `with_action` / `with_context` /
  `add_boundary` / `add_constraint` raise `TypeError` if given the wrong object
  type. `with_metadata` raises `TypeError` for a non-str-to-str mapping.
- **Identifiers.** `with_identifier` requires a non-empty string.

These mirror the structural validation used throughout the Runtime; the builder
adds no new public exception types.

## Why request construction belongs inside the Runtime

Applications only consume the Runtime, and requests are a Runtime concept. If
each application assembled requests on its own, request construction would drift
into inconsistent, application-specific shapes — the opposite of a single
reference implementation. Placing the builder inside the Runtime keeps one
canonical, validated construction path for everyone, while applications remain
pure consumers of the public API.

## Why building a request is not evaluating a request

A request *describes* what is being asked; it carries no answer. The builder
only assembles that description and checks it is well-formed. Deciding whether a
request is permitted — evaluating its constraints and boundaries — is a separate
concern that does not exist yet and will be built, and reviewed, on its own. The
builder deliberately exposes no method that could be mistaken for evaluation.

## How applications should use it

1. Construct a `ConstitutionalRequestBuilder`.
2. Set the required actor, action, and context.
3. Optionally attach boundaries, standalone constraints, metadata, and a
   trace/request identifier.
4. Call `build()` to obtain a validated `ConstitutionalRequest`.

The resulting request is an ordinary immutable model object: it can be
serialized with `to_dict()` and will, in a later sprint, be handed to a Runtime
operation that knows how to evaluate it. Applications continue to import only the
public Runtime API — see [architecture.md](architecture.md) for the import
contract.
