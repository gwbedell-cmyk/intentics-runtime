# The Trust Policy Query

Sprint 43 adds the **Trust Policy Query**: deterministic candidate retrieval of
`TrustPolicy` objects (Sprint 41) by explicit fields. It is the trust-layer analogue
of the attestation query (Sprint 36) and the authority record query (Sprint 28).
**Querying candidate policies is not evaluating trust.**

## What it is

Two public types (`intentics.runtime`):

- **`TrustPolicyQuery`** — typed, immutable filter criteria (all fields optional).
- **`TrustPolicyQueryEngine`** — snapshots a source (`TrustPolicyRegistry` or any
  iterable of `TrustPolicy`) at construction and returns, via `run(query)`, the
  matching policies in source order.

## What it is not

It evaluates **no** trust policy, applies **no** RFC-0010 precedence, resolves **no**
trust anchor and **no** `trusted_issuers` / `trusted_attestors` /
`trusted_authority_references`, infers no policy *applicability*, applies no accepted
filter as a trust gate, applies no required-material rule, composes no policies,
evaluates no attestation, and produces no `trusted` / `not_trusted` / `indeterminate`.
It does not touch `DirectAttestationValidator` and does not unify `TrustResultStatus`
with `AttestationTrustStatus`.

## How it relates to `TrustPolicy` and `TrustPolicyRegistry`

The engine reads policies from a `TrustPolicyRegistry` (or a plain iterable), takes a
snapshot in insertion order, and filters them by the query's explicit fields. It
returns the exact stored `TrustPolicy` objects — candidates for a *future* trust
evaluator to reason over.

## Why querying candidate policies is not trust evaluation

Selecting which policies *mention* a value is not deciding whether anything is
trusted. The query reads explicit fields and tests equality or membership; drawing a
trust conclusion from those fields (applying filters as gates, honouring grants,
enforcing requirements, combining by precedence) is the deferred evaluator's job.

## Supported filters

**Scalar (exact-string equality on the policy's own field):** `policy_id`,
`policy_version`, `declared_purpose`, `declared_jurisdiction`.

**Collection membership (a singular value contained in the policy's plural
collection):** `accepted_purpose` (in `accepted_purposes`), `accepted_jurisdiction`,
`accepted_subject_type` (`AttestationSubjectType`), `accepted_claim_type`
(`AttestationClaimType`), `accepted_scope`, `trusted_issuer`, `trusted_attestor`,
`trusted_authority_reference`, and `trust_anchor` (a `TrustAnchorReference`).

**Requirement flags (bool):** `require_signature_verification`,
`require_attestor_authority`, `require_active_lifecycle`,
`require_structural_validity`, `require_declared_purpose`,
`require_declared_jurisdiction`.

## Literal membership semantics for collection fields

A collection filter matches iff the policy's corresponding collection **contains that
exact value**. This uses current structural equality only — for enums, identity of
the enum member; for `trust_anchor`, `TrustAnchorReference` dataclass equality over
its opaque `anchor_id` + `anchor_type` (matching an opaque locator is **not** resolving
the anchor). Consistent with the Sprint 41 empty-vs-missing model, a policy whose
collection is **missing (`None`)** or **empty (`())`** contains nothing and never
matches a present membership filter. A requirement filter matches only when the policy
has a `TrustPolicyRequirementSet` whose flag equals the queried bool; a policy with
`requirements=None` never matches a present requirement filter.

## AND semantics for combined filters

All provided filters are combined with **AND**: a policy matches only if it satisfies
every set filter. An unset (`None`) filter is simply not applied.

## Ordering policy

Results preserve the **source's iteration order** (registry / list insertion order),
matching every other Runtime query engine. The engine snapshots its source at
construction and mutates nothing.

## Empty-query behavior

A `TrustPolicyQuery` with no fields set is the *empty query* (`is_empty()` is `True`)
and matches **every** snapshotted policy.

## No-match behavior

A query that matches nothing returns an **empty tuple**, never an error.

## Invalid-query behavior

An unsupported query field is a constructor `TypeError` (unexpected keyword). A
malformed value fails clearly: a non-string where a string is expected, an empty
string, a wrong enum type, a non-`TrustAnchorReference` `trust_anchor`, or a
non-bool requirement flag each raise from the constructor (`TypeError` /
`ValueError`). `run` raises `TypeError` on a non-`TrustPolicyQuery`; the engine raises
`TypeError` on a non-`TrustPolicy` source item.

## Why trust anchors are not resolved

Per the Sprint 41 CTO ruling, trust anchors and grant references are **opaque
locators**. The query matches the locator *value* structurally; it never dereferences
or resolves it. A `trust_anchor` match selects a candidate — it is not trust.

## Why accepted filters are not applied as trust gates here

An `accepted_*` collection is future evaluation input (a present value outside a
supplied filter will later yield `not_trusted`). This sprint only tests **membership**
— "does this policy list this accepted value?" — which is candidate selection, not
gating. Applying accepted filters as gates is the deferred evaluator's job.

## Why required-material rules are not evaluated here

A requirement filter tests only whether a policy **declares** a given `require_*`
flag value. It does not check whether any attestation *satisfies* the requirement —
that (missing → `indeterminate`, present-but-failing → `not_trusted`) is deferred.

## Why multi-policy composition is deferred

Composing multiple policies into one trust outcome is an RFC-0010 concern deferred to
a later sprint. The query returns each matching policy independently and combines
nothing.

## Why `TrustResultStatus` and `AttestationTrustStatus` are not unified here

`TrustResultStatus` remains the canonical RFC-0010 trust-layer vocabulary; the Sprint
39 `AttestationTrustStatus` remains an untouched attestation-scoped placeholder.
Unification is deferred to a later dedicated sprint (Sprint 41 CTO ruling). This query
sprint changes neither.

## How future trust-policy evaluators may consume query results

A future evaluator will retrieve candidate policies with this query (e.g. by
`declared_purpose` / `declared_jurisdiction`, or the empty query for all), then apply
the documented family semantics — closed filters → `not_trusted` on out-of-filter
values, absent grants → `indeterminate`, required material missing → `indeterminate`
/ failing → `not_trusted` — and combine per the RFC-0010 precedence. The query
supplies the candidates; it computes none of that.
