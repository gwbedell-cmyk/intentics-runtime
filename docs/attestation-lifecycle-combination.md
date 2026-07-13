# Attestation Lifecycle Status Combination

Sprint 37 adds pure RFC-0009 **attestation lifecycle status combination**: helpers
that compare and combine *already-known* `AttestationLifecycleStatus` values under
the RFC-0009 precedence. It is the attestation-layer analogue of the authority
status combination helpers (Sprint 27).

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as two functions:

- `compare_attestation_lifecycle_statuses(first, second) -> int` — a three-way
  comparison by precedence (`+`, `-`, or `0`);
- `combine_attestation_lifecycle_statuses(statuses) -> AttestationLifecycleStatus`
  — folds a sequence into the single dominant status.

They complement the Sprint 34 pairwise helper
`dominant_attestation_lifecycle_status` (which combines two statuses) with a
sequence combiner and an explicit comparator.

```python
combine_attestation_lifecycle_statuses(
    [AttestationLifecycleStatus.ACTIVE, AttestationLifecycleStatus.WITHDRAWN]
)  # -> AttestationLifecycleStatus.WITHDRAWN
```

## What it is not

These helpers operate on lifecycle status *values* a caller already holds. They do
**not** compute lifecycle status, evaluate a validity window, process a withdrawal
or supersession claim, validate an attestation, verify a signature, resolve attestor
authority, apply trust policy, evaluate a package, or make any decision. Nothing
here inspects an `Attestation`; the module imports no attestation container, no
registry, and no clock.

## How it aligns with RFC-0009

RFC-0009 defines the lifecycle precedence:

```
withdrawn  ►  superseded  ►  expired  ►  indeterminate  ►  active
```

`withdrawn` is the strongest determinate ending, then `superseded`, then `expired`;
`indeterminate` outranks only `active`. Determinate endings dominate
`indeterminate` (a determinate "no longer live" outranks "cannot determine"), and
`indeterminate` dominates `active` (a live conclusion is never reached while any
input is unresolved). The `.precedence` ranks come from the Sprint 34
`AttestationLifecycleStatus`; these helpers only fold and order by them.

## Why lifecycle status combination is not lifecycle computation

*Computation* would derive a status from facts — a `validity_end` in the past, a
withdrawal attestation, a supersession attestation, the current time. This module
does none of that. Its inputs are lifecycle statuses and its output is one of the
same statuses. Combining known statuses answers "given these lifecycle values,
which one dominates?" — never "what is this attestation's lifecycle?"

## Why precedence does not validate attestations

Folding statuses by precedence makes no claim that any attestation is
*structurally valid*, correctly *signed*, made by an *authorized* attestor, or
*trusted*. Those are separate, later determinations. The combiner is a total order
over an enum, nothing more.

## Empty-sequence behavior

`combine_attestation_lifecycle_statuses([])` returns **`indeterminate`**. With no
statuses to combine there is nothing to determine a lifecycle from, so the honest
result is `indeterminate` — never a fabricated `active`. RFC-0009 does not specify
otherwise, and this matches the meaning of `indeterminate` and the never-guess
doctrine. It is consistent with the Sprint 27 authority combiner's empty-sequence
policy.

## Invalid-status behavior

A non-`AttestationLifecycleStatus` argument (to either helper), or a `statuses`
argument that is not a sequence (or contains a non-status item), raises a clear
`TypeError`. There is no silent coercion.

## Why `active` lifecycle status is not trust or authority

A combined `active` means "the dominant lifecycle status among these values is
active" — that the attestations are live in the lifecycle sense. It is **not** a
statement that they are *trusted* (a trust-policy concern) or *authoritative* (an
attestor-authority concern). The helpers return an `AttestationLifecycleStatus`,
never a trust or authority judgment.

## Why a `withdrawn` attestation is not authority revocation

`withdrawn` is a value of `AttestationLifecycleStatus` — the lifecycle of *an
attestation*. It is a distinct enum from `AuthorityStatus` (which has `revoked`).
An attestation being withdrawn says nothing about any authority's status; the two
never coincide, and this module never maps one onto the other.

## How future attestation validation modules may consume this helper

A later attestation-validation or trust module will *derive* per-attestation
lifecycle statuses (from validity windows, withdrawal/supersession attestations,
etc. — its own, separately reviewed work) and then use
`combine_attestation_lifecycle_statuses` to fold those derived statuses into a
single dominant lifecycle status, exactly as the authority resolvers use
`combine_authority_statuses`. This helper supplies the precedence fold so those
layers never re-derive it.
