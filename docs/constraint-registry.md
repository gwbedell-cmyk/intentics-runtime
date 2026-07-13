# The Constitutional Constraint Registry

Sprint 5 introduces a small, typed **registry** for constitutional constraints:
a controlled place where `ConstitutionalConstraint` objects can be registered
and discovered by identifier, before any future module learns how to evaluate
them.

> **What this is not.** The registry is **infrastructural storage**. It stores
> and retrieves constraints; it does not evaluate, apply, score, judge, enforce,
> verify, compile, execute, or escalate them. Holding a constraint is not the
> same as acting on one, and the registry never acts on one. No constitutional
> decision-making exists here.

## The objects

All four are exported from the public Runtime API and consumed as
`from intentics.runtime import ...`.

| Object | Role |
|---|---|
| `ConstitutionalConstraintRegistry` | Stores and retrieves constraints by identifier |
| `ConstraintRegistryError` | Base class for registry errors |
| `DuplicateConstraintError` | Raised when an identifier is already registered |
| `ConstraintNotFoundError` | Raised when a looked-up identifier is not registered |

## What the registry does

`ConstitutionalConstraintRegistry` is a typed, in-memory, append-only
collection. It supports exactly these operations:

- **`register(constraint)`** — add a constraint under its own identifier.
- **`get(identifier)`** — return the constraint registered under an identifier.
- **`contains(identifier)`** — test whether an identifier is registered (the
  `in` operator works too).
- **`identifiers()`** — the registered identifiers, in registration order.
- **`constraints()`** — the registered constraints, in registration order.

It also supports `len(registry)` and iteration (`for constraint in registry`).
Registration order is preserved, and listing methods return immutable tuples so
callers cannot mutate the registry's internal state.

## Failure behaviour

Failures are **structured** and raised as exceptions:

- **Duplicate registration** → `DuplicateConstraintError` (carries the offending
  `identifier`).
- **Missing lookup** → `ConstraintNotFoundError` (carries the requested
  `identifier`).
- **Invalid registration** (a non-`ConstitutionalConstraint`, or a non-`str`
  lookup identifier) → `TypeError`, consistent with the rest of the Runtime's
  structural validation.

Both registry-specific errors derive from `ConstraintRegistryError`, so a
consumer can catch that base class to handle any registry failure, or catch the
specific subclass it cares about.

### Why exceptions rather than the result envelope

The [result envelope](result-envelope.md) exists for future Runtime *operations*
that produce structured outcomes. The registry's operations are synchronous
collection operations — registering, looking up, listing — where failure is
genuinely exceptional. Raising exceptions (as `dict` does for a missing key) is
the natural, Pythonic contract here, and it keeps the common success path free
of envelope-unwrapping. Sprint 5 therefore uses exceptions and does not force
the result envelope onto the registry.

## Why it stores constraints but does not evaluate them

Before the Runtime can reason about constraints, it needs a controlled place to
put them and a reliable way to find them. Separating *storage* from *evaluation*
means:

- **A stable inventory.** Future modules can rely on a single, ordered,
  duplicate-free source of registered constraints.
- **A clean seam.** Evaluation, when it is built, will *read* from the registry.
  The registry will not gain the ability to evaluate; a separate, individually
  reviewed module will consume what the registry holds.
- **No premature commitments.** Nothing here presupposes *how* a constraint will
  be evaluated, only that it can be stored and retrieved.

## How future Runtime modules will consume it

A future evaluation or compilation module will accept a registry (or the
constraints it lists), read the constraints it needs by identifier, and produce
its own result — most likely a [`RuntimeResult`](result-envelope.md). It will
not add evaluation behaviour to the registry itself. Consumers (applications and
examples) will continue to import only the public Runtime API. See
[architecture.md](architecture.md) for the import contract.
