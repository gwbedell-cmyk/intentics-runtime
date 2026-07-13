# The Trust Policy Registry

Sprint 42 adds the **Trust Policy Registry**: a controlled Runtime collection for
storing, deduplicating, retrieving, and listing `TrustPolicy` objects (Sprint 41).
It is **infrastructural storage only** — it holds policy material; it does not
determine whether anything is trusted.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as `TrustPolicyRegistry`
plus its error types. It supports:

- `add(policy)` / `add_all(policies)` — store one or many policies.
- `get(policy_id, policy_version)` — retrieve by identity.
- `contains(policy_id, policy_version)` and `("id", "ver") in registry` — existence.
- `policies()` / `identities()` — list stored policies / identity pairs, in order.
- `len(registry)` and iteration.

## What it is not

The registry evaluates **no** trust policy, applies **no** RFC-0010 precedence,
resolves **no** trust anchor and **no** `trusted_issuers` / `trusted_attestors` /
`trusted_authority_references` (opaque strings, v1), validates no attestation,
resolves no authority, verifies no signature, evaluates no package, and makes no
decision. **Storing a policy is not evaluating it.**

## How it relates to `TrustPolicy`

It is the trust-layer analogue of the attestation registry (Sprint 35) and the
authority record registry (Sprint 26): a typed, in-memory container of the Sprint 41
`TrustPolicy` object model. It holds policies verbatim and returns the exact stored
object; it never reshapes or interprets them.

## How it aligns with RFC-0010

RFC-0010 keeps trust a separate, later-evaluated layer. The registry is the storage
substrate a *future* trust-policy evaluator will read; it embodies the RFC-0010
ruling that **nothing is trusted by default** by producing no trust result at all.
`TrustResultStatus` remains the canonical trust vocabulary; the registry produces
none of its values.

## Policy identity

Identity is the pair `(policy_id, policy_version)` — the same composite identity
`TrustPolicy.identity` exposes. `policy_id` names a policy; `policy_version`
distinguishes revisions, which coexist. Both parts must be non-empty strings for
lookup.

## Ordering policy

**Insertion order**, matching every other Runtime registry. `policies()` and
`identities()` return their contents in the order policies were added; different
versions of one `policy_id` are stored and listed independently.

## Duplicate policy behavior

Adding a policy whose `(policy_id, policy_version)` is already present raises
`DuplicateTrustPolicyError` (a `TrustPolicyRegistryError`), carrying the offending
`policy_id` / `policy_version`. Adding a *different* version of the same `policy_id`
is **not** a duplicate. The registry is append-only — there is intentionally no
removal — and `add_all` is sequential, not transactional (items before a failing one
remain added).

## Missing lookup behavior

`get` on an absent identity raises `TrustPolicyNotFoundError` (a
`TrustPolicyRegistryError`) with the requested identity. A non-string `policy_id` /
`policy_version` raises `TypeError`. `contains` returns `False` for an absent
identity (and `TypeError` for non-string arguments).

## Why storing policies is not evaluating them

The registry understands only that a policy is a named, immutable object to be held
and looked up. It never reads a policy's filters, grants, anchors, or requirements to
draw a conclusion — that is the future evaluator's job. Holding configuration is not
applying it.

## Why presence is not trust

Per the Sprint 41 CTO rulings, **presence produces no trust**: policy existence,
grant presence, a `trusted_issuer` / `trusted_attestor` / `trusted_authority_reference`,
or a `trust_anchor` presence is not a computed trust result, and a structurally valid
stored policy is not thereby *trusted*. The registry's existence checks return
booleans about *storage*, never trust verdicts. Trust anchors and grant references
are opaque locators; the registry resolves none of them.

## Why `TrustResultStatus` and `AttestationTrustStatus` are not unified here

`TrustResultStatus` is the canonical RFC-0010 trust-layer vocabulary; the Sprint 39
`AttestationTrustStatus` remains an untouched attestation-scoped placeholder.
Unification is deferred to a later dedicated sprint once the trust-evaluator surface
is clearer (Sprint 41 CTO ruling). This storage sprint changes neither, and touches
neither `DirectAttestationValidator` nor `AttestationValidationResult`.

## How future trust-policy evaluators may consume the registry

A future evaluator will retrieve the applicable `TrustPolicy` (by identity, or by
listing) and apply the documented family semantics — closed filters →
`not_trusted` on out-of-filter values, absent grants → `indeterminate`, required
material missing → `indeterminate` / failing → `not_trusted` — combining per the
RFC-0010 precedence. The registry supplies the policies; it computes none of that.
