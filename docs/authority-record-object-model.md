# The Authority Record Object Model

Sprint 25 opens **Phase 2 (the Authority + Attestation Layer)** by adding the
**Authority Record object model**: a typed, immutable representation of
constitutional *authority* under RFC-0007. It models authority as **data** — a
grant binding an issuer to a subject over scopes and purposes, within optional
boundaries, jurisdiction, and a temporal window. It performs **no** authority
resolution and makes **no** decision.

## What it is

Authority is a **first-class Runtime concept**: the standing of a subject to
perform a class of constitutional operations, conferred by an issuer under stated
limits (RFC-0007 §7). The Runtime exposes the model through the public API
(`intentics.runtime`) as eight symbols — the `AuthorityRecord`, its typed parts,
the status enum, and one pure ordering helper:

| Symbol | Role |
|---|---|
| `AuthorityRecord` | the immutable grant (RFC-0007 §9–§22) |
| `AuthorityStatus` | the closed status enum (RFC-0007 §20.1) |
| `AuthorityPrincipalReference` | a referenced principal — issuer/subject/delegate (§9) |
| `AuthorityScope` | a structured scope descriptor: `domain` / `operations` / `resources` (§12) |
| `AuthorityBoundary` | an additional condition: `context` / `purpose` / `jurisdiction` (§14) |
| `AuthorityEvidenceReference` | an opaque reference to supporting evidence (§21) |
| `AuthorityDelegationReference` | a link to a delegating/parent authority (§16–§17) |
| `dominant_authority_status` | a pure §20.3 precedence-ordering helper |

An `AuthorityRecord` carries:

| Field | Obligation | Meaning |
|---|---|---|
| `authority_id` | required | stable identifier naming the grant (§22) |
| `authority_version` | required | version string; a new version supersedes prior ones (§22) |
| `issuer_reference` | required | the conferring principal (§10) |
| `subject_reference` | required | the receiving principal (§11) |
| `status` | required | a caller-supplied `AuthorityStatus` (§20) |
| `scopes` | required, non-empty | what the grant covers (§12) |
| `purposes` | required, non-empty | why it may be exercised; `"*"` = any purpose (§13) |
| `boundaries` | optional | additional conditions (§14) |
| `jurisdiction` | optional | opaque jurisdiction token (§15) |
| `valid_from` / `valid_until` | optional | timezone-aware window bounds (§18) |
| `delegation_references` | optional | links to delegating/parent authorities (§16–§17) |
| `evidence_references` | optional | opaque references to supporting artifacts (§21) |
| `metadata` | optional | descriptive string-to-string metadata |

Each type is a frozen dataclass with `to_dict()` and structural validation only:
required fields must be present non-empty strings; `status` must be an
`AuthorityStatus`; `scopes`/`purposes` must be non-empty and well-formed;
`valid_until` must not be before `valid_from` when both are present; and metadata
must be a string-to-string map. Malformed input fails loudly at construction.

## What it is not

The record is a **representation**, not an operation, and authority is
deliberately none of the neighbouring concepts (RFC-0007 §23–§26):

- **Authority is not identity.** A principal is a name plus an optional
  `key_reference` (an opaque public-key locator, never key bytes and never a
  private key). Identity here is not authority.
- **Authority is not a signature.** A verified signature proves cryptographic
  possession or control of a key — nothing about empowerment. **Signature
  presence is not authority**; the model exposes no way to derive authority from
  a signature (§23).
- **Authority is not an attestation.** An attestation is a signed claim about a
  fact; it may later serve as *evidence*, but a claim is not the empowerment
  itself (§24).
- **Authority is not trust.** Which issuers/roots are *believed* is a trust-policy
  concern (RFC-0010). An `active` record is **not "trusted"** (§25).
- **Authority is not an authorization decision.** `active` means "the empowerment
  exists", not "allowed"; `indeterminate` means "could not be determined", not
  "denied". Producing an allow/deny/authorize outcome is a later phase (§26).

Concretely, the object model has **no** trust field, **no** allow/deny/authorize/
enforce/escalate/score method, and **no** resolve/evaluate/revoke/verify surface.
It confers nothing and decides nothing.

## Authority status states

`AuthorityStatus` is the closed RFC-0007 §20.1 set:

| Status | Meaning |
|---|---|
| `active` | the **only** status that affirms authority |
| `expired` | determinately past its effective window |
| `revoked` | determinately invalidated by an explicit revocation fact |
| `suspended` | determinately, temporarily inactive (or superseded) without being revoked |
| `indeterminate` | the Runtime **cannot determine** status from the admitted material |

`indeterminate` is an honest non-answer — it does **not** mean active, absent,
denied, or revoked.

## Status precedence

When multiple signals bear on a grant, statuses combine under a **fixed
precedence** (highest wins), RFC-0007 §20.3:

```
revoked  ►  suspended  ►  expired  ►  indeterminate  ►  active
```

- **Determinate negatives dominate `indeterminate`** — a determinate "no"
  outranks "cannot determine", so an `indeterminate` can never mask a revocation,
  suspension, or expiry.
- **`indeterminate` dominates `active`** — a positive conclusion is never reached
  while a required signal is unresolved (the authority-layer expression of the
  substrate's UNKNOWN-absorption doctrine).

`dominant_authority_status(first, second)` implements this ordering as a **pure**
combination of two *already-supplied* status values (e.g. `revoked` +
`indeterminate` = `revoked`; `indeterminate` + `active` = `indeterminate`). It
takes no record, no time, and no revocation material.

## Status is represented, not computed

This sprint represents authority status **structurally only**. The `status` field
is supplied by the caller; the Runtime never derives
`active`/`expired`/`revoked`/`suspended`/`indeterminate` from `valid_from` /
`valid_until`, from revocation material, from delegation chains, from signatures,
from trust policy, or from any external record. The temporal window is checked
only for **structural consistency** (`valid_until` not before `valid_from`); no
expiry is inferred from it. A record with a window entirely in the past but
`status=active` keeps `active` — deriving expiry is authority *resolution*, which
this sprint does not do.

## Why this sprint does not resolve authority

Resolving authority — locating a covering, valid, unrevoked, in-scope, in-purpose,
in-jurisdiction, in-time chain and combining link statuses — is a substantial,
separately-reviewed computation (RFC-0007 §8, §17, §27–§28). Building attestation,
trust policy, or decisioning before fixing the authority *representation* would
smuggle an implicit, unreviewed authority model into higher layers — the exact
anti-pattern the project's discipline exists to prevent. So Sprint 25 delivers
**only** the typed representation. The following remain deliberately absent and
belong to later, individually reviewed sprints/RFCs: authority resolution,
delegation-chain evaluation and attenuation, revocation and suspension lookup,
supersession resolution, trust-policy evaluation, attestation validation,
constitution-package evaluation, and constitutional decisioning.

## How future authority-resolution modules may consume it

A future resolver will take `AuthorityRecord` objects as **admitted authority
material** — together with an as-of time and explicitly supplied revocation/
suspension facts (never fetched) — and answer *"does some valid chain cover this
demand and is it `active`?"* It will:

- read a record's `scopes` / `purposes` / `jurisdiction` / window to test
  coverage against an authority *demand* (RFC-0007 §12–§15, §18);
- follow `delegation_references` to assemble and validate chains, enforcing
  attenuation and depth (§16–§17);
- apply explicit revocation/suspension facts and combine per-link statuses via
  `dominant_authority_status` under the §20.3 precedence;
- resolve `boundaries` against explicitly supplied satisfiers, treating an
  unestablished boundary as `indeterminate` (§14, §27);
- surface missing/conflicting authority as `indeterminate` for a later layer,
  never as a fabricated `active` (§27–§28).

Because the record is a plain, canonicalizable data object, it will also flow
through the Phase 1 pipeline (`record → canonical bytes → digest → manifest →
signature → verification`) unchanged — establishing a record's *authenticity*, not
its *authority* (§23, §29). None of that resolution or serialization behaviour
exists yet; this sprint fixes the representation the later modules will consume.
