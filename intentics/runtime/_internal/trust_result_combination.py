"""Private definition of pure RFC-0010 trust result status combination.

This module provides **pure, deterministic** helpers for combining and comparing
already-known :class:`TrustResultStatus` values under the RFC-0010 trust precedence:

```
not_trusted  ►  indeterminate  ►  trusted
```

It is the trust-layer analogue of the authority status combination (Sprint 27) and
the attestation lifecycle status combination (Sprint 37): a pairwise dominance
helper, an explicit comparator, and a sequence combiner, so a future
trust-evaluation or multi-policy-composition layer can fold per-policy trust statuses
into a single dominant status without re-deriving the precedence.

**Combination is not evaluation.** These helpers operate on trust status *values*
that a caller already holds. They do **not** evaluate a trust policy, apply accepted
filters, apply positive trust grants, apply required-material rules, resolve a trust
anchor, compose policies, validate an attestation, verify a signature, resolve
authority, evaluate a package, or make any decision. In particular they never derive
a status from a policy, a filter, a grant, a requirement, an anchor, an attestation,
a signature, or any external fact - the inputs are the statuses, and the output is
one of the same statuses. Nothing here inspects a :class:`TrustPolicy`,
``TrustEvaluationInput``, or ``TrustEvaluationResult``; the module imports no policy,
input, result, registry, or clock.

A combined ``trusted`` status is **not** authorization (trust answers *may this
material be trusted?*, not *is this actor permitted to act?*), and a combined
``not_trusted`` status is **not** an enforcement/denial decision. These helpers
return a :class:`TrustResultStatus`, never an allow/deny or authorization outcome.
They use ``TrustResultStatus`` (the canonical RFC-0010 vocabulary) and neither use
nor unify the Sprint 39 ``AttestationTrustStatus`` placeholder.

This is a private module. Consumers must import these helpers through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Sequence

from intentics.runtime._internal.trust_status import TrustResultStatus

# RFC-0010 trust precedence, as a dominance rank (higher dominates):
# not_trusted ► indeterminate ► trusted. A determinate negative dominates
# indeterminacy, and indeterminacy dominates a positive conclusion (trust is never
# concluded while any input is unresolved or negative).
_PRECEDENCE: dict[TrustResultStatus, int] = {
    TrustResultStatus.TRUSTED: 0,
    TrustResultStatus.INDETERMINATE: 1,
    TrustResultStatus.NOT_TRUSTED: 2,
}


def _require_status(value: object, context: str) -> TrustResultStatus:
    if not isinstance(value, TrustResultStatus):
        raise TypeError(
            f"{context} must be a TrustResultStatus, got {type(value).__name__}"
        )
    return value


def dominant_trust_result_status(
    first: TrustResultStatus, second: TrustResultStatus
) -> TrustResultStatus:
    """Return the dominant of two trust statuses by RFC-0010 precedence.

    The dominant status is the higher of the two in
    ``not_trusted ► indeterminate ► trusted``. This is a pure pairwise combination
    of two *already-known* status values; it consults no policy, anchor, or external
    fact.

    Raises:
        TypeError: if either argument is not a TrustResultStatus.
    """
    _require_status(first, "first")
    _require_status(second, "second")
    return first if _PRECEDENCE[first] >= _PRECEDENCE[second] else second


def compare_trust_result_statuses(
    first: TrustResultStatus, second: TrustResultStatus
) -> int:
    """Compare two trust statuses by RFC-0010 precedence.

    Returns a **positive** int if ``first`` dominates ``second`` (ranks higher in
    ``not_trusted ► indeterminate ► trusted``), a **negative** int if ``second``
    dominates ``first``, and ``0`` if they are the same status.

    This is a pure ordering of two *already-known* status values; it consults no
    policy, anchor, clock, or external fact.

    Raises:
        TypeError: if either argument is not a TrustResultStatus.
    """
    _require_status(first, "first")
    _require_status(second, "second")
    return (_PRECEDENCE[first] > _PRECEDENCE[second]) - (
        _PRECEDENCE[first] < _PRECEDENCE[second]
    )


def combine_trust_result_statuses(
    statuses: Sequence[TrustResultStatus],
) -> TrustResultStatus:
    """Combine a sequence of trust statuses into the single dominant one.

    The dominant status is the highest in the precedence order
    ``not_trusted ► indeterminate ► trusted`` - so any ``not_trusted`` dominates,
    and ``indeterminate`` dominates ``trusted`` (a trusted conclusion is never
    reached while any input is unresolved or negative).

    **Empty sequence -> ``indeterminate``.** With no statuses to combine there is
    nothing to determine trust from, so the honest result is ``indeterminate``
    (never a fabricated ``trusted``). RFC-0010 does not specify otherwise, and this
    matches the meaning of ``indeterminate`` and the never-guess doctrine.

    This is a pure combination of *already-known* statuses. It computes no status
    from policies, filters, grants, requirements, anchors, attestations, signatures,
    authority, or trust material; and it does not mutate ``statuses``.

    Raises:
        TypeError: if ``statuses`` is not a sequence, or any item is not a
            TrustResultStatus.
    """
    if isinstance(statuses, str) or not isinstance(statuses, Sequence):
        raise TypeError(
            "statuses must be a sequence of TrustResultStatus, "
            f"got {type(statuses).__name__}"
        )
    result = TrustResultStatus.INDETERMINATE
    seen = False
    for index, status in enumerate(statuses):
        _require_status(status, f"statuses[{index}]")
        result = status if not seen else dominant_trust_result_status(result, status)
        seen = True
    return result
