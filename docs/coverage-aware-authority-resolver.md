# The Coverage-Aware Authority Resolver

Sprint 33 adds the **Coverage-Aware Authority Resolver**: a *second* authority
resolver behavior. It consumes one closed `AuthorityResolutionInput` (Sprint 29)
and returns one `AuthorityResolutionResult` (Sprint 30), but decides
purpose/scope/jurisdiction applicability with the Sprint 32
`AuthorityCoverageMatcher` (RFC-0007 coverage semantics) instead of the literal
matching used by the Sprint 31 `DirectAuthorityResolver`.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as one symbol,
`CoverageAwareAuthorityResolver`, a stateless resolver with a single method:

```python
result = CoverageAwareAuthorityResolver().resolve(resolution_input)
```

It reads **only** its input. It never touches an `AuthorityRecordRegistry`, a query
engine, a clock, files, the network, the environment, or application state.

## How it relates to the Direct Authority Resolver

This is a **new class**, not a change to Sprint 31. The `DirectAuthorityResolver`
and its literal semantics are **unchanged**. The two resolvers are identical in
every respect except one: how purpose/scope/jurisdiction applicability is decided.

- **Direct** (Sprint 31): literal matching — `required_purpose ∈ purposes`,
  exact `AuthorityScope` membership, exact jurisdiction equality.
- **Coverage-aware** (Sprint 33): RFC-0007 coverage — wildcard purpose, wildcard
  scope operations/resources, global jurisdiction.

They agree on exact matches; they differ where coverage widens applicability (a
`"*"` purpose grant matches under coverage but not under the literal resolver).
Subject matching, status handling, status combination, and the no-match, version,
and matched-record policies are the same in both.

## How it uses the coverage matcher

For each candidate the resolver first checks the subject by exact principal id,
then delegates the rest to `AuthorityCoverageMatcher.covers(record,
required_purpose, required_scope, required_jurisdiction)` — the Sprint 32 AND across
the demanded dimensions. It constructs the matcher itself and passes only values
drawn from the closed input; the matcher reads a record's declared
`purposes`/`scopes`/`jurisdiction` and **never its status**.

## Coverage-aware direct match semantics

A candidate record is a match iff:

- its `subject_reference.principal_id` equals the input's `subject_principal_id`
  (exact — coverage applies to purpose/scope/jurisdiction, not subject); **and**
- its declared `purposes` **cover** the required purpose (exact or authority-side
  `"*"`); **and**
- if `required_scope` is present, one of its declared `scopes` **covers** it
  (exact operation/resource, or authority-side `"*"` operation/resource, over an
  **exact domain** — there is no domain wildcard); **and**
- if `required_jurisdiction` is present, its declared `jurisdiction` **covers** it
  (exact, or authority-side `"jur:global"`).

Jurisdiction coverage is **asymmetric**: an authority-side `"jur:global"` covers a
concrete demand, but a concrete grant never covers a `"jur:global"` demand. A
candidate's `status` is taken **as stored**; it is never computed from validity
dates or `evaluation_time`.

## Status combination behavior

When one or more candidates match, the resolved status is the RFC-0007 §20.3
**dominant** status across all matched records, via the Sprint 27
`combine_authority_statuses` helper:

```
revoked  ►  suspended  ►  expired  ►  indeterminate  ►  active
```

A single `revoked`/`suspended`/`expired`/`indeterminate` match dominates any number
of `active` matches; only when every match is `active` is the result `active`.
Statuses are read verbatim; none is derived.

## No-match behavior

If no candidate matches, the result is **`indeterminate`** with a structured
`AuthorityResolutionReason`:

- **no candidate records at all** → reason code `no_candidate_records`;
- **candidates exist but none cover** subject/purpose/scope/jurisdiction → reason
  code `no_matching_authority`.

A no-match is an **honest non-answer** — never "not authorized", "denied",
"revoked", or "not_trusted" (RFC-0007 §26–§27).

## Version policy

No latest-version selection and no supersession. **All** coverage-matching versions
remain matched, preserved in input order, and their statuses are combined by
precedence. If an older `active` version and a newer `revoked` version both cover
the demand, the result is `revoked` **by precedence** — not by version selection.

## Matched-record policy

The Sprint 30 coherence invariant holds by construction: a **determinate** resolved
status is combined from one or more matched records, so it always cites ≥1; the
**indeterminate** no-match result carries none.

## What it is not, and why

- **Why no delegation-chain evaluation.** This resolver matches *direct* grants
  only (now with coverage). Chain assembly and attenuation (RFC-0007 §16–§17) is a
  separate, later, separately-reviewed step.
- **Why no revocation lookup.** Revocation is an explicit, supplied signal
  (RFC-0007 §19); this resolver reads a record's **stored** status only and performs
  no revocation discovery or recomputation.
- **Why no trust policy.** Which issuers/roots are *believed* is a trust-policy
  determination (RFC-0007 §25, RFC-0010), orthogonal to whether a covering grant
  exists and currently holds. This resolver applies no trust.
- **Why coverage is not trust or authorization.** Coverage answers only *does this
  grant's declared purpose/scope/jurisdiction span the demand?* It says nothing
  about whether the grant is believed or whether an action is permitted.
- **Why active authority is not trust or authorization.** A resolved `active`
  status means "a covering grant exists and is marked active" — not that it is
  *trusted* (§25) and not that anything is *authorized* (§26). Authorization
  composes authority with the constitution's verdict, integrity, and trust in a
  later, separately-reviewed decision phase.

## How later resolvers extend this

A future resolver will consume the same closed input and produce the same result
shape, adding — as separate, reviewed steps — delegation-chain assembly and
attenuation (§16–§17), supersession/version selection (§22), and explicit
revocation/suspension handling (§19), reusing this coverage matching and the
Sprint 27 precedence combination unchanged.
