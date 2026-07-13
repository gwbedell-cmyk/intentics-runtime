# The Authority Coverage Matcher

Sprint 32 adds the **Authority Coverage Matcher**: a pure helper that implements
RFC-0007 purpose/scope/jurisdiction **coverage** semantics — wildcard purpose,
wildcard scope operations/resources, and global jurisdiction. It is a standalone
unit built **before** any resolver consumes it, and it **does not modify** the
Sprint 31 Direct Authority Resolver.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as two symbols:
`AuthorityCoverageMatcher` (a stateless matcher) and `AuthorityCoverageError` (a
structured error for malformed inputs).

```python
matcher = AuthorityCoverageMatcher()
matcher.covers_purpose(record.purposes, "purpose:onboarding")
matcher.covers_scope(record.scopes, required_scope)
matcher.covers_jurisdiction(record.jurisdiction, required_jurisdiction)
matcher.covers(record, "purpose:onboarding", required_scope, required_jurisdiction)
```

Every method is a pure function of its explicit arguments — no mutation, no clock,
no registry, no network or filesystem, and no authority-status inspection.

## What it is not, and why coverage is not resolution

Coverage asks one narrow question: *does this record's declared
purpose/scope/jurisdiction span the demanded one, under RFC-0007's wildcard rules?*
It is **not** authority resolution. It does **not** resolve authority, inspect or
combine `AuthorityStatus`, select a version, apply supersession, evaluate
delegation chains, check revocation, compute expiry, or apply trust policy. Whether
a covering grant is *active*, *trusted*, or *authorized* are separate questions
answered elsewhere; **coverage is neither trust nor authorization**. Coverage is a
building block a later coverage-aware resolver will call *after* it has already
matched the subject and *before* it reads status — it is one predicate, not a
decision.

## How it aligns with RFC-0007

### Purpose coverage (§13)

`covers_purpose(authority_purposes, required_purpose)`:

- **exact match** — `required_purpose` is literally listed → covered;
- **wildcard `*`** — `"*"` is listed → covers *any* required purpose;
- **missing/empty authority purposes** — an empty list covers nothing → `False`;
- **missing required purpose** — the demand always carries a purpose; a
  non-string or empty `required_purpose` is **malformed**, not a non-match.

### Scope coverage (§12)

`covers_scope(authority_scopes, required_scope)`. A record scope covers a required
`AuthorityScope` iff:

- its `domain` matches **exactly** (RFC-0007 defines **no** domain wildcard); **and**
- its `operations` cover the required operations; **and**
- its `resources` cover the required resources,

where a token list covers a demanded list iff it contains `"*"` (all) **or**
contains every demanded token. A record's *collection* of scopes covers the demand
iff **any** member scope covers it. Consequently a demand for *all* operations
(`operations=["*"]`) is covered only by an all-operations grant, never by a
concrete one.

- **missing authority scope** — an empty `scopes` list covers nothing → `False`;
- **missing required scope** — `None` means *no scope demand*: vacuously covered →
  `True`;
- a non-`AuthorityScope` `required_scope`, or an `authority_scopes` that is not a
  sequence of `AuthorityScope`, is **malformed**.

### Jurisdiction coverage (§15)

`covers_jurisdiction(authority_jurisdiction, required_jurisdiction)`:

- **exact match** → covered;
- **global `jur:global`** — an authority jurisdiction of `"jur:global"` covers any
  required jurisdiction;
- **missing authority jurisdiction** — `None` covers nothing against a present
  demand → `False` (absence is never read as coverage);
- **missing required jurisdiction** — `None` means *no jurisdiction demand*:
  vacuously covered → `True`;
- a present-but-non-string or empty jurisdiction value is **malformed**.

### Combined coverage — AND semantics (§12–§15)

`covers(record, required_purpose, required_scope=None, required_jurisdiction=None)`
returns the conjunction across the demanded dimensions:

- purpose **must** be covered;
- scope **must** be covered **if** `required_scope` is present;
- jurisdiction **must** be covered **if** `required_jurisdiction` is present.

It reads only the record's declared `purposes` / `scopes` / `jurisdiction` — never
its status. A non-`AuthorityRecord` argument is malformed.

## Missing-value policy

Two symmetric rules, and neither guesses:

- **Missing *demand*** (a `None` required scope or jurisdiction) → **vacuously
  covered** (`True`): there is nothing to cover on that dimension. This is exactly
  the "match *if present*" behaviour a resolver's AND needs.
- **Missing *authority-side* value** (empty purposes, empty scopes, `None`
  jurisdiction) → **covers nothing** (`False`) against a present demand: absence on
  the granting side is never inflated into coverage.

## Malformed-input policy

Malformed inputs raise `AuthorityCoverageError`, carrying a machine-readable `code`
(`malformed_required_purpose`, `malformed_authority_purposes`,
`malformed_required_scope`, `malformed_authority_scopes`,
`malformed_required_jurisdiction`, `malformed_authority_jurisdiction`,
`malformed_authority_record`) and a message. Malformed means *wrong type or empty
required value* — a well-formed input that simply does not cover the demand is
**not** an error; it returns `False`.

## Why this sprint does not modify the Direct Authority Resolver

The Sprint 31 resolver was ruled to be **direct literal resolution only**, with
coverage semantics explicitly deferred to a dedicated sprint. This sprint delivers
those semantics as an *isolated, independently reviewable* helper so the coverage
rules can be fixed and reviewed on their own. Wiring them into a resolver would
change resolution behaviour, which is out of scope here; the direct resolver's
literal semantics are unchanged.

## How a later resolver sprint may consume this matcher

A future **coverage-aware resolver** will consume the same closed
`AuthorityResolutionInput` and produce the same `AuthorityResolutionResult` as the
direct resolver, but replace literal purpose/scope/jurisdiction matching with
`AuthorityCoverageMatcher.covers(...)` — matching the subject directly, then
calling the matcher per candidate, then combining the matched records' statuses
with the Sprint 27 precedence helper exactly as today. Because coverage never reads
status, that composition keeps status combination and coverage cleanly separate.
