# The Authority Record Registry

Sprint 26 adds the **Authority Record Registry**: a typed, in-memory collection
that stores, deduplicates, retrieves, and lists RFC-0007 `AuthorityRecord`
objects (Sprint 25). It is the authority-layer analogue of the constitutional
constraint registry (Sprint 5) and the CRL rule set (Sprint 11) — **controlled
storage only**. It performs **no** authority resolution and makes **no** decision.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as four symbols:

| Symbol | Role |
|---|---|
| `AuthorityRecordRegistry` | the typed collection of `AuthorityRecord` objects |
| `AuthorityRecordRegistryError` | base class for registry errors |
| `DuplicateAuthorityRecordError` | raised on a duplicate identity |
| `AuthorityRecordNotFoundError` | raised on a missing lookup |

The registry preserves insertion order, is append-only (there is intentionally
no removal), and supports:

| Operation | Method |
|---|---|
| add one record | `add(record)` |
| add multiple records | `add_all(records)` / constructor `AuthorityRecordRegistry(records)` |
| retrieve by identity | `get(authority_id, authority_version)` |
| list all records | `records()` (also `iter(registry)`) |
| list all identities | `identities()` → `(authority_id, authority_version)` pairs |
| existence check | `contains(authority_id, authority_version)` / `(id, version) in registry` |
| count | `len(registry)` |

## Authority identity policy

**Identity is the pair `(authority_id, authority_version)`** (RFC-0007 §22).

`authority_id` names a grant; `authority_version` distinguishes its revisions.
RFC-0007 §22 defines a newer version as *superseding* an older one — which means
versions are meant to **coexist and be distinguishable**, with version *selection*
("resolution uses the highest applicable version") left to a later resolution
layer. Two consequences follow:

- Keying by `authority_id` **alone** would force a supersession/eviction decision
  (only one version could be held at a time) — that is authority *resolution*,
  which this sprint must not do.
- Keying by the `(authority_id, authority_version)` **pair** is therefore both
  the **smallest-assumption** policy and the one consistent with RFC-0007 and the
  Sprint 25 model: the registry stores exactly the revisions it is given, rejects
  only *true identity* duplicates, and selects nothing.

So adding a second record with an already-present `(authority_id,
authority_version)` is a **duplicate** and is rejected; adding a *different
version* of the same `authority_id` is **not** a duplicate — both are stored, and
a future resolver can enumerate them via `identities()` and choose.

## What it is not

Storing authority is **not resolving authority**. The registry never:

- **resolves authority** against a demand, or tests scope/purpose/jurisdiction
  coverage (RFC-0007 §8, §27);
- **evaluates delegation chains**, attenuation, or depth (§16–§17);
- **checks revocation or suspension**, or applies revocation facts (§19);
- **selects a superseding version** (§22) — it holds all versions, choosing none;
- applies **trust policy** (RFC-0010), validates **attestations** (RFC-0009), or
  evaluates **constitution packages** (RFC-0008);
- verifies **signatures**, scores, escalates, enforces, or produces any
  allow/deny/authorize/decision outcome.

Concretely, the registry class has **no** resolve/evaluate/chain/revoke method,
**no** trust or authorize surface, and **no** verify surface. It does not
recompute a record's `status`: whatever Sprint 25 stored is returned verbatim.

## Why active authority is not trust or authorization

Holding an `active` `AuthorityRecord` says only *"this grant, as recorded, is
marked active."* It does **not** mean the record is **trusted** — which issuers or
roots are believed is a trust-policy determination (RFC-0007 §25, RFC-0010). And
it does **not** mean anything is **authorized** — producing an allow/deny/
authorize outcome from authority (plus a constitution's verdict, integrity, and
trust) is a later decisioning phase (RFC-0007 §26). The registry is a shelf, not
a judge: it makes neither determination, and exposes no method that could.

## How it relates to the Sprint 25 AuthorityRecord

The registry is a pure *consumer* of the Sprint 25 object model. It accepts only
`AuthorityRecord` instances (a non-record argument raises `TypeError`); each
record has already self-validated its structure at construction, so the registry
adds no field validation of its own beyond record type and identifier-string
types. It reads only the record's `authority_id` and `authority_version` to form
the identity key — it interprets nothing else.

## How future authority-resolution modules may consume it

A future resolver (RFC-0007 §8 layer 3; RFC-0011) will treat a populated registry
as its **admitted authority material**. Given an authority *demand* and an as-of
time plus explicitly supplied revocation/suspension facts (never fetched), it
will:

- enumerate candidate records via `records()` / `identities()`, filtering by
  `authority_id` and choosing among versions per RFC-0007 §22 supersession —
  *selection the registry deliberately leaves to it*;
- follow each record's `delegation_references` to assemble and validate chains,
  looking up parents in the same registry by identity;
- combine per-link statuses under the RFC-0007 §20.3 precedence
  (`revoked ► suspended ► expired ► indeterminate ► active`), using the
  Sprint 25 `dominant_authority_status` helper;
- surface missing/conflicting authority as `indeterminate`, never as a fabricated
  `active` (§27–§28).

Because the registry stores plain, canonicalizable records, each held record also
remains individually digestible/manifestable/signable through the Phase 1 pipeline
— establishing a record's *authenticity*, not its *authority*. None of that
resolution or verification behaviour exists yet; Sprint 26 fixes only the
controlled collection the later modules will read.
