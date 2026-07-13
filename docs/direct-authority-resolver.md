# The Direct Authority Resolver

Sprint 31 adds the **Direct Authority Resolver**: the first authority *resolver
behavior*. It consumes one closed `AuthorityResolutionInput` (Sprint 29) and
returns one `AuthorityResolutionResult` (Sprint 30) using **only direct matches**
over the candidate records already present in that input. It performs no chain
evaluation, no revocation lookup, no trust, and no decision.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as one symbol,
`DirectAuthorityResolver`, a stateless resolver with a single method:

```python
result = DirectAuthorityResolver().resolve(resolution_input)
```

It reads **only** its input. It never touches an `AuthorityRecordRegistry`, a query
of a registry, a clock, files, the network, the environment, or application state.

## How it relates to the input and result

The resolver is the function that turns the Sprint 29 *question* into the Sprint 30
*answer*: `AuthorityResolutionInput → AuthorityResolutionResult`. It echoes the
demand fields onto the result (`resolution_id`, `trace_id`, `subject_principal_id`,
`required_purpose`, `required_scope`, `required_jurisdiction`) and fills in the
answer (`resolved_status`, `matched_authority_records`, `unresolved_reasons`).

## Direct match semantics

A candidate record is a **direct match** iff — using the same **literal** semantics
as the Sprint 28 query (no wildcard/coverage expansion):

- its `subject_reference.principal_id` equals the input's `subject_principal_id`;
  **and**
- its `purposes` literally contain the input's `required_purpose`; **and**
- if `required_scope` is present, its `scopes` literally contain that exact
  `AuthorityScope`; **and**
- if `required_jurisdiction` is present, its `jurisdiction` equals it exactly.

A candidate's `status` is taken **as explicitly stored** on the record. The
resolver never computes `active`/`expired`/`revoked`/`suspended`/`indeterminate`
from validity dates or any other signal.

Internally, direct matching reuses the Sprint 28 `AuthorityRecordQuery` /
`AuthorityRecordQueryEngine` over the input's candidate records — which is exactly
this literal, AND-combined, order-preserving predicate — so the semantics are
shared and consistent across the query and the resolver.

## Status combination behavior

When one or more candidates directly match, the resolved status is the RFC-0007
§20.3 **dominant** status across all matched records, computed with the Sprint 27
`combine_authority_statuses` helper:

```
revoked  ►  suspended  ►  expired  ►  indeterminate  ►  active
```

So a single `revoked`/`suspended`/`expired`/`indeterminate` match dominates any
number of `active` matches; only when every match is `active` is the result
`active`. Statuses are read verbatim from the records; none is derived.

## No-match behavior

If no candidate directly matches, the result is **`indeterminate`** with a
structured `AuthorityResolutionReason`:

- **no candidate records at all** → reason code `no_candidate_records`;
- **candidates exist but none match** subject/purpose/scope/jurisdiction → reason
  code `no_matching_authority`.

A no-match is an **honest non-answer**, never "not authorized", "denied", or
"revoked" (RFC-0007 §27; §26). The absence of a covering grant is `indeterminate`,
carried forward for a later layer to interpret.

## Version policy

No latest-version selection and no supersession. **All** directly matching
versions of an `authority_id` remain matched, preserved in input order, and their
statuses are combined by precedence. If an older `active` version and a newer
`revoked` version both match, the result is `revoked` **by precedence** — not
because the newer version was selected. Choosing a governing version (RFC-0007 §22
supersession) is deferred to a later resolver.

## Matched-record policy

The Sprint 30 coherence invariant holds by construction: a **determinate** resolved
status is combined from one or more matched records, so it always cites ≥1 matched
record; the **indeterminate** no-match result carries none. (A matched set whose
statuses combine to `indeterminate` still carries its matched records — an
indeterminate result *may* have matches; only a no-match has none.)

## What it is not, and why

- **Why no delegation-chain evaluation.** This resolver matches *direct* grants
  only. Assembling and validating chains (linkage, attenuation, depth — RFC-0007
  §16–§17) is a substantial, separately reviewed step; it is deferred so the direct
  behavior can be fixed and reviewed first.
- **Why no revocation lookup.** Revocation is an explicit, supplied signal
  (RFC-0007 §19), and the revocation-discovery policy is itself deferred to RFC-0011.
  This resolver reads a record's **stored** status only; it performs no revocation
  discovery or recomputation.
- **Why no trust policy.** Which issuers/roots are *believed* is a trust-policy
  determination (RFC-0007 §25, RFC-0010), orthogonal to whether a grant exists and
  currently holds. This resolver reports authority status; it applies no trust.
- **Why active authority is not trust or authorization.** A resolved `active`
  status means "a matching grant exists and is marked active" — not that it is
  *trusted* (§25) and not that anything is *authorized* (§26). Authorization
  composes authority with the constitution's verdict, integrity, and trust in a
  later, separately reviewed decision phase. The resolver returns an
  `AuthorityResolutionResult` and nothing decision-shaped.

## How future authority-resolution modules extend it

Later resolvers will consume the same closed `AuthorityResolutionInput` and produce
the same `AuthorityResolutionResult`, adding — as separate, reviewed steps — chain
assembly and attenuation (§16–§17), supersession/version selection (§22), explicit
revocation/suspension handling (§19), and (per RFC-0011) a revocation-discovery
policy. Each will reuse the Sprint 27 precedence combination and the Sprint 30
result shape, so the direct resolver is the base case those layers generalize.
