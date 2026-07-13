# Trust Status Vocabulary Unification

Sprint 48 makes **`TrustResultStatus` the single canonical RFC-0010 trust-status
vocabulary** across the whole Runtime. It resolves the deliberate, temporary
duplication introduced in Sprint 39.

## What unification is

There is exactly **one** trust-status vocabulary — three members:

- `trusted`
- `not_trusted`
- `indeterminate`

That vocabulary is `TrustResultStatus`. Every place in the Runtime that names a trust
status now uses this one type: the trust layer (`TrustEvaluationResult`, the trust
result status combination helpers, `DirectTrustPolicyEvaluator`) and the attestation
layer (`AttestationValidationResult.trust_status`, `DirectAttestationValidator`).

## Why Sprint 39 introduced `AttestationTrustStatus` temporarily

Sprint 39 built `AttestationValidationResult` — which carries a trust axis — *before*
the RFC-0010 trust module existed. To keep the four attestation-judgment axes typed
without inventing the whole trust layer prematurely, Sprint 39 introduced a minimal
attestation-scoped placeholder enum, `AttestationTrustStatus`, with the same three
members. The CTO explicitly recorded this as a temporary placeholder and deferred
unification until the RFC-0010 trust evaluator surface was clear.

## Why `TrustResultStatus` is now canonical

Sprint 41 introduced `TrustResultStatus` as the canonical RFC-0010 trust-layer
vocabulary; Sprints 45–47 built the trust evaluation result, the status combiner, and
the direct trust policy evaluator on top of it. The trust evaluator surface is now
clear, so the placeholder has served its purpose. Keeping two independent enums with
identical members would be a latent source of type confusion (a status from one layer
silently unusable in the other). Unifying to one canonical type removes that hazard.

## Where the canonical type lives

`TrustResultStatus` now lives in a small, dependency-free foundational module,
`intentics/runtime/_internal/trust_status.py`. Both the trust layer and the attestation
layer import it from there. This keeps the attestation layer from depending on the
trust-*policy* module merely to name a status, and makes the single canonical
definition explicit.

## What changed in `AttestationValidationResult`

Its `trust_status` field is now typed `TrustResultStatus` (previously
`AttestationTrustStatus`). The runtime type check now requires a `TrustResultStatus`.
Nothing else changed: the four axes remain separate, no precedence is applied, no trust
is computed, and the object is still representation-only.

## What changed in `DirectAttestationValidator`

It now emits `TrustResultStatus.INDETERMINATE` for the trust axis (previously the
placeholder member). Its **behavior is unchanged**: the trust axis is still always
`indeterminate` — the direct validator applies no trust policy. Only the *type* of the
emitted status changed.

## Compatibility policy for `AttestationTrustStatus`

`AttestationTrustStatus` is **retained only as a compatibility alias** to
`TrustResultStatus`:

```python
AttestationTrustStatus = TrustResultStatus
```

It is **not** a separate independent enum. Because it is an alias:

- `AttestationTrustStatus is TrustResultStatus` is `True`;
- `AttestationTrustStatus.TRUSTED is TrustResultStatus.TRUSTED` (and likewise for every
  member);
- passing the legacy name anywhere the canonical type is required works, because it *is*
  the canonical type.

Both names remain exported from the public API, but they denote exactly one underlying
enum object — the public API does **not** expose two independent trust vocabularies.
**New code should use `TrustResultStatus`.** The alias exists for a clean transition and
may be retired in a later, named sprint.

## Why this sprint does not change trust evaluation semantics

This is a **representation-only** unification. It changes the *type* used to name trust
outcomes, never *what* is trusted, not_trusted, or indeterminate. The combiner
precedence (`not_trusted > indeterminate > trusted`) and its empty-sequence behavior
(`indeterminate`) are unchanged; the direct evaluator's mapping is unchanged; the direct
validator's trust axis is still always `indeterminate`.

## Why this sprint does not apply trust policy inside attestation validation

Attestation validation and trust evaluation remain separate concerns (RFC-0009 vs
RFC-0010). `AttestationValidationResult` still carries the trust axis as data it does not
compute, and `DirectAttestationValidator` still applies no trust policy. Unifying the
*vocabulary* does not merge the *layers*.

## Why `trusted` is not authorization and `not_trusted` is not enforcement

A `trusted` status is a trust-layer judgment, not an authorization grant; a
`not_trusted` status is a trust-layer judgment, not an enforcement denial. No Runtime
component turns a trust status into an allow/deny/authorize/enforce/escalate outcome.
Constitutional decisioning is a separate, later concern.

## Why structural validity, active lifecycle, active authority, and signature presence do not imply trust

Each attestation axis answers a different question. A structurally valid attestation, an
active lifecycle, an active attestor authority, and a present signature result are all
**necessary context** a trust evaluator may consider — but none of them *is* trust, and
none implies `trusted`. The direct validator demonstrates this: given a structurally
valid, actively-lived attestation with active attestor authority and a present signature,
its trust axis is still `indeterminate`, because no trust policy was applied.

## How future modules should use `TrustResultStatus`

Future modules — multi-policy composition, trust anchor resolution, deny lists, distrust
records, and constitutional decisioning — should consume and produce `TrustResultStatus`
directly, and should reconcile multiple statuses with the existing combination helpers
(`combine_trust_result_statuses` and friends) under the RFC-0010 precedence. They should
not reintroduce a second trust vocabulary, and should treat `AttestationTrustStatus`
purely as a legacy alias.
