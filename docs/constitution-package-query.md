# The Constitution Package Query

Sprint 52 adds the **Constitution Package Query**: deterministic candidate retrieval of
`ConstitutionPackage` objects (Sprints 49/51) by explicit fields. It is the RFC-0008
analogue of the trust policy query (Sprint 43), the attestation query (Sprint 36), and
the authority record query (Sprint 28). **Querying candidate packages is not validating
packages.**

## What it is

Two public types (`intentics.runtime`):

- **`ConstitutionPackageQuery`** — typed, immutable filter criteria (all fields
  optional).
- **`ConstitutionPackageQueryEngine`** — snapshots a source (`ConstitutionPackageRegistry`
  or any iterable of `ConstitutionPackage`) at construction and returns, via
  `run(query)`, the matching packages in source order.

## What it is not

It **evaluates** no package, **validates** no package authority, **resolves** no
reference (issuer, authority, attestation, trust-policy, signature, or
`crl_rule_set_reference`), **loads** and **evaluates** no CRL rule set, **canonicalizes**
no package, generates no digest / manifest / signature, verifies no signature, applies no
trust policy, validates no attestation, and infers no package *validity*, *applicability*,
*trust*, *authority*, or *authorization*. It changes nothing in
`DirectAttestationValidator`, `DirectTrustPolicyEvaluator`, the `TrustResultStatus`
unification, or `ConstitutionPackageRegistry`. There is no package evaluator,
canonicalizer, manifest, digest, or signature verifier — those are later,
separately-reviewed concerns.

## How it relates to `ConstitutionPackage` and `ConstitutionPackageRegistry`

The engine reads packages from a `ConstitutionPackageRegistry` (which iterates in
insertion order) or a plain iterable, takes a snapshot at construction, and filters them
by the query's explicit fields. It returns the exact stored `ConstitutionPackage` objects
— candidates for a *future* package validation / canonicalization / manifest / signature /
evaluation module to reason over.

## How it aligns with RFC-0008

RFC-0008 fixes the portable package carrier and its explicit, opaque references first, in
isolation. The query reads only those explicit fields — package identity
(`package_id` + `package_version`), declared purpose/jurisdiction, the required
descriptive fields (`issuer_reference`, `canonicalization`, `boundaries`, `constraints`),
the opaque authority / attestation / trust-policy / signature references, and the
at-least-one CRL material (embedded `crl_rule_set` and/or opaque `crl_rule_set_reference`)
— and tests equality or membership over them. It honours the Sprint 49–51 rulings exactly:
references are opaque and unresolved, authority records are never embedded, signature
material is detached/referenced only, and package existence is not package validity.

## Supported filters

**Scalar (exact-string equality on the package's own field):** `package_id`,
`package_version`, `declared_purpose`, `declared_jurisdiction`, `canonicalization`, and
`crl_rule_set_reference` (the package's own opaque reference string).

**Issuer identity:** `issuer_reference` matches the `principal_id` of the package's issuer
reference.

**Collection membership (a singular value equal to an item's stable identity sub-field):**
`authority_reference` (vs `authority_references[].authority_id`), `attestation_reference`
(vs `attestation_references[].attestation_id`), `trust_policy_reference` (vs
`trust_policy_references[].policy_id`), `signature_reference` (vs
`signature_references[].signature_id`), `boundary` (vs `boundaries[].identifier`),
`constraint` (vs `constraints[].identifier`).

**CRL material presence (bool):** `has_embedded_crl_rule_set`,
`has_crl_rule_set_reference`.

Metadata key/value filtering is **not** offered: no existing Runtime query filters by
metadata, so this query does not either.

## Identity / reference matching policy

Reference filters match by the referenced material's **stable identifier / locator**, not
by whole-object metadata (per the Sprint 51 ruling, a reference is a claim, not proof).
`issuer_reference` matches the issuer's `principal_id` and ignores its optional
`key_reference`; `signature_reference` matches a `signature_id` and ignores the optional
`signature_type`; the authority / attestation / trust-policy filters match the primary
id and ignore any optional version. Matching a locator is **never** resolving it.

## Collection-field membership policy

A collection filter matches iff some item in the package's corresponding collection has an
identity sub-field **equal to** the filter value. The package's reference collections and
`boundaries` / `constraints` default to empty tuples (Sprints 49/51), so an empty
collection contains nothing and never matches a present membership filter. `boundary` and
`constraint` match on the RFC-0003 `ConstitutionalBoundary` / `ConstitutionalConstraint`
`identifier` (their stable descriptor) — a package carries them but this query neither
enforces boundaries nor evaluates constraints.

## CRL material filters

`has_embedded_crl_rule_set = true` selects packages that carry an inline `crl_rule_set`;
`= false` selects those that do not. `has_crl_rule_set_reference = true` / `false`
likewise select on the presence of the opaque `crl_rule_set_reference`. The
`crl_rule_set_reference` scalar filter matches that opaque locator by literal equality.
These filters cover every RFC-0008-valid CRL material combination — embedded only,
reference only, and both — because the at-least-one rule guarantees at least one is
present. **Embedded CRL rule sets are never loaded or evaluated, and CRL rule-set
references are never resolved**; the filters read presence and the literal locator only.

## AND semantics for combined filters

All provided filters are combined with **AND**: a package matches only if it satisfies
every set filter. An unset (`None`) filter is simply not applied.

## Ordering policy

Results preserve the **source's iteration order** (registry / list insertion order),
matching every other Runtime query engine. The engine snapshots its source at construction
and mutates nothing.

## Empty-query behavior

A `ConstitutionPackageQuery` with no fields set is the *empty query* (`is_empty()` is
`True`) and matches **every** snapshotted package.

## No-match behavior

A query that matches nothing returns an **empty tuple**, never an error.

## Invalid-query behavior

An unsupported query field is a constructor `TypeError` (unexpected keyword). A malformed
value fails clearly: a non-string where a string is expected, an empty string, or a
non-bool presence flag each raise from the constructor (`TypeError` / `ValueError`). `run`
raises `TypeError` on a non-`ConstitutionPackageQuery`; the engine raises `TypeError` on a
non-`ConstitutionPackage` source item.

## Why querying candidate packages is not package validation

Selecting which packages *mention* a value is not deciding whether any package is valid.
The query reads explicit fields and tests equality or membership; drawing a
validity / trust / authority / authorization conclusion from those fields is the deferred
validation / evaluation modules' job.

## Why package references are not resolved

Every reference here (issuer, authority, attestation, trust-policy, signature, and the
`crl_rule_set_reference` string) is an **opaque locator** (RFC-0008 §35 / OQ-2). The query
matches the locator *value*; it never dereferences it — no network, filesystem, registry,
database, or external-service lookup. A reference match selects a candidate; it is not
resolution.

## Why CRL rule-set references are not loaded and embedded CRL rule sets are not evaluated

The embedded `crl_rule_set` is carried as inert data (RFC-0008 §13) and the
`crl_rule_set_reference` is an opaque external locator. This query reads only their
*presence* and the literal reference value. Loading a referenced rule set or evaluating an
embedded one is a deferred CRL-evaluation concern.

## Why issuer and authority references are not resolved

An `issuer_reference` / `authority_reference` match tests only that a package *names* that
principal / authority id. It resolves no `AuthorityRecord`, verifies no signature, and
computes no authority status — a declared issuer is not authority.

## Why attestation, trust-policy, and signature references are not validated / evaluated / verified

Matching an `attestation_reference`, `trust_policy_reference`, or `signature_reference`
tests only membership of a locator in the package's collection. No attestation is
validated, no trust policy is evaluated, and no signature is verified — reference presence
is not validity, trust, or authenticity.

## Why canonicalization, boundary, and constraint fields do not act

`canonicalization` names a policy but produces no canonical bytes and no digest / manifest
/ signature; the query only compares the field's string. `boundaries` are carried but not
enforced and `constraints` are carried but not evaluated; the query only tests membership
on their `identifier`. Matching these fields performs none of the behavior they describe.

## Why package query does not produce trust, authority, validity, or authorization

The query returns a plain tuple of candidate `ConstitutionPackage` objects, verbatim, with
no status attached. Package existence in a result carries no judgment: a matched package is
a candidate only — not validated, trusted, authoritative, or authorized.

## How future package validation / evaluation / canonicalization modules may consume query results

A future module will retrieve candidate packages with this query (e.g. by
`declared_purpose` / `declared_jurisdiction`, by an authority / attestation reference, by
CRL-material presence, or the empty query for all), then perform the deferred work over
them — structural validation (including the deferred RFC-0008 §32 duplicate-identifier
rule), canonicalization, manifest / digest / signature generation and verification,
reference resolution, and package evaluation — combining per the relevant RFC. The query
supplies the candidates; it computes none of that.
