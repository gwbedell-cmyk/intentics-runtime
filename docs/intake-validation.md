# Constitutional Intake Validation

Sprint 7 introduces a narrow **intake gate** for constitutional requests: the
`ConstitutionalIntakeValidator`. It answers one structural question — is a
request *well-formed enough to enter future processing?* — and returns that
answer as a [`RuntimeResult`](result-envelope.md).

> **What this is not.** Intake validation is **not** a constitutional decision.
> The validator never evaluates constraints, applies policy, verifies evidence,
> processes testimony, scores, judges, enforces, compiles, executes, escalates,
> or decides. It produces **no allow / deny / escalate** outcome. Every result
> it returns records `constitutional_decision = not_performed`.

## The object

`ConstitutionalIntakeValidator` is exported from the public Runtime API and
consumed as `from intentics.runtime import ConstitutionalIntakeValidator`.

It has a single method:

```python
result = ConstitutionalIntakeValidator().validate(request)
```

`validate` accepts *any* object and returns a `RuntimeResult`. It never raises
on malformed input — a non-request is reported as inadmissible, not treated as
an error.

## What "structurally admissible" means

The validator checks that the input is a structurally well-formed
`ConstitutionalRequest`:

- the object is a `ConstitutionalRequest`;
- `actor`, `action`, and `context` are present and of the correct type;
- the trace/request `identifier` is a non-empty string;
- `boundaries`, if present, are `ConstitutionalBoundary` objects;
- `constraints`, if present, are `ConstitutionalConstraint` objects;
- `metadata`, if present, is a str-to-str mapping.

Because the object model validates itself at construction, a genuine
`ConstitutionalRequest` always passes these checks. The intake gate states them
explicitly so that *admissibility is defined here*, and so that non-request or
malformed inputs are reported field by field rather than causing an exception.

## The result

The validator returns a `RuntimeResult`:

- **Admissible** → `status = SUCCESS`, no error, and
  `metadata = {"intake_valid": "true", "constitutional_decision": "not_performed"}`.
- **Not admissible** → `status = FAILURE` with a structured
  `RuntimeErrorDetail` (`code = "INTAKE_NOT_ADMISSIBLE"`, and `details` mapping
  each malformed field to a reason), and
  `metadata = {"intake_valid": "false", "constitutional_decision": "not_performed"}`.

The `trace_id` is the request's own identifier when available.

### Why `FAILURE` is not a denial

A `FAILURE` result here means **the request is not structurally admissible** —
it is malformed. It is emphatically **not** a constitutional denial; no such
outcome exists in the Runtime. The `constitutional_decision = not_performed`
metadata, present on every result, makes this explicit and machine-checkable. A
denial, an allowance, and an escalation are all future concepts that do not
exist yet.

## Why structural admissibility is not a constitutional decision

Admitting a request means only that it is *shaped correctly* — the right parts,
of the right types, are present. Whether the request should be *permitted* is an
entirely separate question that depends on evaluating its constraints and
boundaries against a constitution. That evaluation does not exist yet. Confusing
"well-formed" with "allowed" would be exactly the kind of premature decision
this project is built to avoid.

## Why this validator exists before evaluation modules

Future evaluation modules should be able to assume their input is well-formed.
Placing a narrow, tested intake gate first means:

- **A clean precondition.** Evaluation logic, when it is built, can start from a
  structurally admissible request instead of re-checking shape.
- **A uniform result contract.** Intake reports its outcome as a `RuntimeResult`,
  the same envelope future operations will use.
- **No premature commitments.** The gate decides nothing constitutional; it only
  confirms shape.

## How applications should use it

1. Build a `ConstitutionalRequest` (typically with the
   [request builder](request-builder.md)).
2. Call `ConstitutionalIntakeValidator().validate(request)`.
3. Inspect the returned `RuntimeResult`: a `SUCCESS` status means the request is
   structurally admissible; a `FAILURE` status carries a structured error
   describing what is malformed.

Treat the result as a structural gate only. It does not tell you whether a
request is constitutionally permitted — nothing does yet. Applications continue
to import only the public Runtime API; see [architecture.md](architecture.md)
for the import contract.
