# Architecture — Runtime boundary and import contract

This document defines the architectural boundary between the **Intentics
Runtime** and everything that consumes it. The rules here are enforced by tests
(see `tests/test_runtime.py` and `tests/test_runtime_boundary.py`), not left to
convention alone.

> **Status.** As of v2.0.0 the RFC-0001–RFC-0004 verification arc is complete: the
> Runtime represents constitutional material (constitutions, packages, authority
> records, attestations, trust policies) and evaluates it, up to and including the
> `DirectVerifier`, which renders an NAct's RFC-0004 determination against a
> LegitimacyContext by the D1–D7 procedure with exact-rational μ/ξ scoring.
> Cryptography and trust policy are caller-injected — the Runtime holds no keys and
> performs no signing or verification itself. The Runtime still renders **no**
> allow/deny/execute outcome: acting on its evidence is application-layer work. This
> document describes the *boundary* and the *import contract* that govern where
> constitutional logic lives (inside the Runtime) and where consumption lives (outside).

## The single rule

> **All constitutional logic lives in the Runtime. Nothing else does.**

Everything downstream of the Runtime — applications, examples, tools, tests —
is a **consumer**. A consumer orchestrates, configures, and displays; it never
*is* the constitutional logic.

## Package layout

```
intentics/
├── __init__.py            # top-level package; single source of the version
├── py.typed               # PEP 561 marker: this package ships inline types
└── runtime/
    ├── __init__.py        # THE public API of the Runtime (see __all__)
    └── _internal/
        ├── __init__.py    # private namespace: where constitutional logic
        │                  # will eventually live
        ├── validation.py  # private structural-validation helpers (shared)
        ├── model.py       # private definitions of the constitutional object
        │                  # model (re-exported through the public API)
        ├── result.py      # private definitions of the result envelope
        │                  # (re-exported through the public API)
        ├── registry.py    # private definition of the constraint registry
        │                  # (re-exported through the public API)
        ├── builder.py     # private definition of the request builder
        │                  # (re-exported through the public API)
        ├── intake.py      # private definition of the intake validator
        │                  # (re-exported through the public API)
        └── plan.py        # private definitions of the evaluation plan
                           # (re-exported through the public API)
```

- **`intentics.runtime`** is the Runtime's public face. Its `__all__` is the
  complete, explicit list of everything a consumer may rely on.
- **`intentics.runtime._internal`** is private. The leading underscore marks it
  as private by convention; the import contract below makes it private by rule.
  This is the reserved home of future constitutional computation.

## The import contract

1. **Consumers import the Runtime only through its public API.**
   The single supported entry point is `intentics.runtime`. Consumers use the
   names exported in its `__all__` and nothing else.

   ```python
   # Correct — depend on the public API.
   from intentics.runtime import __version__
   ```

2. **Private Runtime modules are off limits to consumers.**
   Any module whose path contains an underscore-prefixed component — for
   example `intentics.runtime._internal` — is private. Consumers must never
   import it. Its contents may change, move, or disappear without notice.

   ```python
   # Prohibited — reaching into a private Runtime module from a consumer.
   from intentics.runtime._internal import something   # never do this
   ```

3. **The public API is minimal and deliberate.**
   A symbol becomes public only by being added to `intentics.runtime.__all__`,
   which is a reviewed change. Today the public API contains only the version;
   it will grow as constitutional computation is designed and implemented.

4. **Consumers contain no constitutional logic.**
   Because all constitutional logic lives in the Runtime, a consumer should
   never be mistakable for the thing it consumes. Examples in `examples/` are
   intentionally trivial for exactly this reason.

## How the contract is enforced

- `tests/test_runtime.py` pins the public API: the package imports cleanly and
  `__all__` (plus `from intentics.runtime import *`) exposes exactly the
  intended symbols — no accidental leakage of internal names.
- `tests/test_runtime_boundary.py` parses every consumer file under
  `examples/` and fails if any of them imports a private Runtime module. It
  also confirms that the private namespace exists and is marked private, yet is
  absent from the public API.

## Why this exists before any behaviour

Establishing the boundary first means that when constitutional computation is
built, it lands in a place with a clear, tested contract around it. Consumers
can never accidentally couple to Runtime internals, and the public surface
grows only through deliberate, reviewed additions. This ordering — boundary
before behaviour — is the same discipline applied throughout the project.
