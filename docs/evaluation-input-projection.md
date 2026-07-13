# The Evaluation Input Projection (RFC-0006)

Sprint 12 introduces the **projection layer** specified by
[RFC-0006](rfc/rfc-0006-evaluation-input-schema.md): it converts an admitted
`ConstitutionalRequest` and explicitly admitted context observations into a
**closed evaluation input** — the `nact` / `context` object a *future* CRL
evaluator will read by dotted field reference (RFC-0005 §9). Projecting an input
is not evaluating one.

## What it is

Two structures, exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `ConstitutionalEvaluationInput` | the closed, immutable input: the two RFC-0006 namespaces (`nact`, `context`) plus descriptive provenance (`request_identifier`, `trace_id`, `created_at`, `metadata`) |
| `EvaluationInputProjector` | builds a `ConstitutionalEvaluationInput` from an admitted request and admitted observations |

Typical use: `EvaluationInputProjector().project(request, observations=…)`.

## What it is not

The projection **decides nothing**. It does not compile, evaluate, verify,
execute, score, judge, enforce, escalate, allow, deny, grant, resolve a field
reference, or return `granted` / `not_granted` / `indeterminate`. The input holds
no result and exposes no resolution method — resolving a path to a value or to
`UNKNOWN` is the *evaluator's* job, and the evaluator does not exist yet. Its only
methods are `to_dict` / `from_dict` (input) and `project` (projector).

## Why the evaluation input must be closed

A CRL rule must **never** read arbitrary application state or infer unavailable
facts; if it could, constitutional evaluation would be neither deterministic nor
auditable. RFC-0006 (EP-2) therefore fixes the input as a *closed* projection of
`(NAct, LegitimacyContext)`: it admits nothing the caller did not admit. This
module enforces that closure — it makes **no external call, reads no application
state, admits no hidden context, infers nothing, and never mutates the original
request**. What goes in is exactly what was explicitly admitted; nothing else can
leak in.

## Why projection is not evaluation

Projection answers "**what facts are available, and how are they named?**" —
building the `nact` / `context` object. Evaluation answers "**what does a rule say
about these facts?**" — resolving field references, applying the three-valued
semantics of RFC-0005 §14–§16, and producing a result. Sprint 12 delivers only
the former. Separating the two is what keeps evaluation honest: the evaluator can
read *only* this closed object, so it cannot reach for anything the projection did
not admit.

## Why missing data must remain missing

RFC-0006 §7.1 has **no null value**; §7.4 and EP-5 make an in-schema path with no
value *missing* → CRL `UNKNOWN` → indeterminate (RFC-0005 §14). The projector
honours this precisely:

- an admitted fact that is simply absent is **omitted** from the input — never
  defaulted, never guessed, never encoded as null (null is rejected outright);
- observations not admitted (e.g. an evidence type never passed in) are absent
  keys within the open `context.testimony` / `context.evidence` maps
  (RFC-0006 §7.3) — missing, not fabricated as present *or* absent.

This is what lets a future evaluator return an honest **indeterminate** for a fact
that was never admitted, rather than a false grant or denial.

### Honest partiality of the `nact` namespace

RFC-0006 §4.1 fixes `nact.action_specification` as the canonical
`ConstitutionalRequest.to_dict()` object — and this module populates exactly that.
The remaining `nact.*` fields (issuer, constitution reference, authority demand,
timestamps, …) originate in an **NAct (RFC-0001)**, a type the Runtime has not
implemented yet. Per doctrine they are **not fabricated**: they are simply absent,
i.e. *missing*, which is the correct RFC-0006 §7.4 behaviour. When the NAct type
exists, the projector will populate them; until then a rule referencing, say,
`nact.issuer` would resolve to missing — honestly.

## Accepted shapes

**Request** — any admitted `ConstitutionalRequest`. Its `to_dict()` becomes
`nact.action_specification`.

**Admitted observations** (`observations=…`, optional) — the RFC-0006 §5 context,
a mapping with only these keys:

```python
{
    "verification_time": "2026-07-05T12:00:00Z",  # optional RFC 3339 UTC string
    "testimony": {"identity": True},               # optional <type> -> true markers
    "evidence":  {"kyc": True},                    # optional <type> -> true markers
}
```

`testimony` / `evidence` values must be the presence marker `true` (RFC-0006 §5,
EP-4) — content is never carried. Unknown observation keys are rejected. Anything
omitted stays missing.

**Provenance** (`trace_id`, `created_at`, `metadata`, all optional) is descriptive
and *not* rule-addressable: a field reference reads only `nact` / `context`.

## Structured errors

Projection failures raise plain, clear exceptions (no result envelope is forced —
a projection either produces an input or raises):

- `TypeError` — `request` is not a `ConstitutionalRequest`; an observation section
  is not a mapping; metadata is not a string map; `created_at` is not a datetime.
- `ValueError` — an unknown observation key; a presence marker that is not `true`;
  an empty `verification_time` / `trace_id`; a `null` anywhere in the input; a
  non–timezone-aware `created_at`.

## How future CRL evaluators must consume this object

A future evaluator (once it exists) **must** take a `ConstitutionalEvaluationInput`
and read **only** its `nact` / `context` namespaces, resolving each rule's field
references against them per RFC-0006 §7.4: an in-schema path present → its value; an
in-schema path absent → missing → `UNKNOWN`; an out-of-schema path → malformed
rule. It must not consult the request, the application, or anything outside this
object. That single constraint — *the evaluator reads this closed input and
nothing else* — is the guarantee this sprint exists to establish.

None of that evaluation exists yet. Sprint 12 delivers the closed input it will
consume, and nothing more.
