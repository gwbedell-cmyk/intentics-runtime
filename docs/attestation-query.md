# The Attestation Query

Sprint 36 adds the **Attestation Query**: a deterministic way to filter stored
`Attestation` objects by explicit fields. It is the attestation-layer analogue of
the authority record query (Sprint 28) — candidate selection only.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as two symbols:

- `AttestationQuery` — typed, immutable filter criteria (every field optional);
- `AttestationQueryEngine` — runs a query over a snapshotted source and returns the
  matching attestations in source order.

```python
engine = AttestationQueryEngine(registry)          # or any iterable of Attestation
matches = engine.run(AttestationQuery(claim_type=AttestationClaimType.ISSUED_BY))
```

## What it is not, and why querying candidates is not validation

The query filters *explicit attestation fields* by literal equality and nothing
more. It does **not** validate an attestation, verify a signature, resolve
`attestor_authority_reference` or any reference, resolve attestor authority, infer
what a claim *means* or whether it is true, process an `authority_revoked` claim as
an actual revocation, compute lifecycle status from dates/records, apply trust
policy, or make any decision. Selecting a candidate is picking a row to look at
later — it makes no judgment about that row. A returned attestation is neither
*trusted* nor *authoritative*.

## How it relates to `Attestation` and `AttestationRegistry`

The engine takes a **snapshot** of its source at construction — an
`AttestationRegistry` (Sprint 35, iterating in insertion order) or any iterable of
`Attestation` (Sprint 34) — and preserves that order. It reads only the explicit
fields it filters on; it returns the very same `Attestation` instances, unmodified.

## Supported filters

String filters (exact-string match on the named field): `attestation_id`,
`attestation_version`, `attestor_authority_reference`, `claim_value`, `claim_scope`,
`declared_purpose`, `declared_jurisdiction`, `package_reference`,
`evaluation_record_reference`, `manifest_reference`.

Identity filters (exact-string match on an object field's identity sub-field,
mirroring the Sprint 28 convention of matching principal references by
`principal_id`):

- `attestor_principal_id` → `attestor_reference.principal_id`;
- `subject_reference_id` → `subject_reference.reference_id`;
- `signature_reference` → the opaque `signature_reference.reference` locator.

Enum filters (exact value, no precedence): `subject_type`, `claim_type`,
`lifecycle_status`.

An attestation whose optional field is absent (`None`) never matches a present
filter for that field.

## AND semantics for combined filters

All provided filters are combined with **AND**: an attestation matches only if it
satisfies every set filter. An unset (`None`) filter is skipped.

## Ordering policy

Results preserve the source's iteration order — registry (insertion order) or list
order. The query is a stable, order-preserving filter; it sorts nothing.

## Empty-query behavior

A query with no fields set is the *empty query* (`AttestationQuery().is_empty()` is
`True`) and matches **every** snapshotted attestation. This is the smallest policy
consistent with the Sprint 28 authority query — the empty query is a valid "no
constraints" request, not an error.

## No-match behavior

A query that matches nothing returns an **empty tuple**, never an error. "No
candidates" is a normal, expected result.

## Invalid-query behavior

- **Unsupported field** — a `TypeError` at construction (unexpected keyword), since
  `AttestationQuery` is a typed dataclass with a fixed field set.
- **Malformed value** — a `TypeError`/`ValueError` at construction: a string filter
  must be a non-empty `str`; an enum filter must be the correct enum type
  (`AttestationSubjectType` / `AttestationClaimType` / `AttestationLifecycleStatus`).
- **Non-query passed to `run`**, or a non-`Attestation` in the engine's source, is a
  `TypeError`.

## Why lifecycle computation is deferred

`lifecycle_status` filtering is **exact-value only** — no precedence is applied and
no status is derived. A `withdrawn` attestation is found only by an exact
`withdrawn` filter, never inferred from a validity window or a
withdrawal/supersession record. Deriving lifecycle status is a later, separately
reviewed concern; the query reads the stored value verbatim.

## Why `signature_reference` presence is not verification

The `signature_reference` filter matches the opaque signature *locator* string
(`signature_reference.reference`). Matching a locator is not checking or verifying a
signature — the query performs no cryptography and exposes no verification outcome.

## Why `authority_revoked` claims are descriptive only

`authority_revoked` is a value in the closed `claim_type` vocabulary. Filtering for
it selects attestations that *carry that claim* as candidates; it performs no
revocation, touches no authority status, and reaches no decision.

## How future attestation validation/trust modules may consume query results

Later modules will use the query to gather candidate attestations — e.g. all
`issued_by` attestations about a given subject, or all attestations from a given
attestor — and then, as separate reviewed steps, validate them, verify signatures,
resolve the attestor's authority (via `attestor_authority_reference`, reusing the
Sprint 25–33 authority layer), derive lifecycle status, and apply trust policy
(RFC-0010). Candidate selection first; validation, authority, and trust later.
