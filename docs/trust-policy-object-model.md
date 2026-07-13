# The Trust Policy Object Model

Sprint 41 opens the RFC-0010 **trust layer** with its object model: typed,
structurally validated structures for representing **trust policies** as descriptive
constitutional inputs. It models policy data only — it **evaluates nothing**.

## What it is

Four public types (`intentics.runtime`):

- **`TrustPolicy`** — a descriptive trust policy: an identity, a required purpose,
  and three families of optional constraints.
- **`TrustPolicyRequirementSet`** — the six `require_*` flags (required material).
- **`TrustAnchorReference`** — an opaque reference to a root of trust.
- **`TrustResultStatus`** — the RFC-0010 result vocabulary (`trusted` /
  `not_trusted` / `indeterminate`), **represented only**.

## What it is not

It computes no `trusted` / `not_trusted` / `indeterminate`, combines no trust
results, applies **no** trust precedence, resolves no trust anchor, validates no
attestation, resolves no authority, verifies no signature, evaluates no package, and
makes no decision. There is no trust-policy evaluator yet. Policy *existence* — even
of a structurally valid policy — is **not** trust.

## How it aligns with RFC-0010

- **Nothing is trusted by default.** A policy is descriptive input, never a verdict.
- **Trust result states** are `trusted`, `not_trusted`, `indeterminate`
  (`TrustResultStatus`).
- **Trust precedence** is `not_trusted > indeterminate > trusted` — **documented
  here only**; no comparison or combination helper exists this sprint.
- **Filters and grants are asymmetric** (see below), per RFC-0010.

## Why trust policy is a separate layer

- **Separate from authority.** Authority (RFC-0007) says *who may act*; trust says
  *what material may be trusted*. A policy resolves no authority and reads no
  authority registry.
- **Separate from attestation validation.** Validation (RFC-0009, Sprint 40) reports
  the four axes of one attestation; a trust policy is standing configuration a future
  evaluator consults. `DirectAttestationValidator` is unchanged by this sprint.
- **Separate from signature verification.** A policy may *require* signature
  verification, but verifies nothing; `TrustAnchorReference` is an opaque locator,
  never a key or a verification.
- **Not authorization.** Trust is not allow/deny/authorize. Even a `trusted` result
  (once some future evaluator can produce one) is not authorization.

## The three constraint families

### Closed accepted filters (optional)

`accepted_purposes`, `accepted_jurisdictions`, `accepted_subject_types`,
`accepted_claim_types`, `accepted_scopes`. Subject/claim types use the RFC-0009
vocabularies (`AttestationSubjectType` / `AttestationClaimType`); the rest are
structurally validated strings. **Future evaluation semantics:** a *present* value
outside a supplied filter yields `not_trusted`.

### Positive trust grants (optional)

`trusted_issuers`, `trusted_attestors`, `trusted_authority_references` (structurally
validated identifier strings), and `trust_anchors` (`TrustAnchorReference`). **Future
evaluation semantics:** the *absence* of a positive grant yields `indeterminate`
(never `not_trusted`) — grants and filters are asymmetric.

### Required material (optional)

A `TrustPolicyRequirementSet` of six flags: `require_signature_verification`,
`require_attestor_authority`, `require_active_lifecycle`,
`require_structural_validity`, `require_declared_purpose`,
`require_declared_jurisdiction` (all default `False`). **Future evaluation
semantics:** required-but-missing/unresolved material yields `indeterminate`;
required-but-present-and-failing material yields `not_trusted`. None of this is
evaluated in Sprint 41.

## Empty vs. missing optional collections

This distinction is preserved structurally (and documented for a future evaluator —
not evaluated here):

- **Missing (`None`)** — the policy does **not constrain** that filter, or asserts
  **no grant** from that category.
- **Empty (`()`)** — supplied but with no members: for an accepted filter, "no
  accepted values"; for a positive grant, "no grants in this category".

`None` is never coerced to `()`; the two round-trip distinctly through `to_dict()`
(`None` vs `[]`).

## Policy identity

Identity is `(policy_id, policy_version)`, exposed as the `identity` property — the
same composite-identity discipline used by the Runtime's registries. Both parts are
required, non-empty strings.

## Why negative trust anchors and multi-policy composition are deferred

RFC-0010 defers negative trust anchors, deny lists, explicit distrust records, and
multi-policy composition. Sprint 41 models **positive** constraints only; none of the
negative or compositional features are represented, and no policy *lifecycle* status
is modeled (a structurally valid policy is neither "active" nor "trusted"). These are
later, individually reviewed concerns.

## How a future trust-policy evaluator may consume `TrustPolicy`

A future evaluator will take admitted attestation material plus a `TrustPolicy` and
produce a `TrustResultStatus` by applying the semantics documented above — closed
filters → `not_trusted` on out-of-filter values, absent grants → `indeterminate`,
required material missing → `indeterminate` / failing → `not_trusted` — and then
combine per the RFC-0010 precedence. That evaluator, its result shape, its trust
status combination, and the eventual unification of the Sprint 39
`AttestationTrustStatus` placeholder with `TrustResultStatus` are all deferred to
later sprints. This sprint provides only the policy the evaluator will read.
