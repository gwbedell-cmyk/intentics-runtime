"""Private definition of pure RFC-0009 attestation lifecycle status combination.

This module provides **pure, deterministic** helpers for combining and comparing
already-known :class:`AttestationLifecycleStatus` values under the RFC-0009
lifecycle precedence:

```
withdrawn  ►  superseded  ►  expired  ►  indeterminate  ►  active
```

It complements the Sprint 34 pairwise helper
``dominant_attestation_lifecycle_status`` (which combines two statuses) with a
sequence combiner and an explicit comparator, so a future attestation-validation
layer can fold per-attestation lifecycle statuses into a single dominant status
without re-deriving the precedence.

**Combination is not computation.** These helpers operate on lifecycle status
*values* that a caller already holds. They do **not** compute lifecycle status,
evaluate a validity window, process a withdrawal or supersession claim, validate an
attestation, verify a signature, resolve attestor authority, apply trust policy,
evaluate a package, or make any decision. In particular they never derive a status
from a clock, a validity_end, a withdrawal/supersession attestation, a signature,
or any external fact - the inputs are the statuses, and the output is one of the
same statuses. Nothing here inspects an ``Attestation``; the module imports no
attestation container, no registry, and no clock.

A held ``active`` status is not "trusted" (a trust-policy concern) and not
"authoritative" (an attestor-authority concern), and a ``withdrawn`` lifecycle
status is not an authority revocation. These helpers return an
:class:`AttestationLifecycleStatus`, never a trust, authority, or decision outcome.

This is a private module. Consumers must import these helpers through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Sequence

from intentics.runtime._internal.attestation import (
    AttestationLifecycleStatus,
    dominant_attestation_lifecycle_status,
)


def _require_status(value: object, context: str) -> AttestationLifecycleStatus:
    if not isinstance(value, AttestationLifecycleStatus):
        raise TypeError(
            f"{context} must be an AttestationLifecycleStatus, "
            f"got {type(value).__name__}"
        )
    return value


def compare_attestation_lifecycle_statuses(
    first: AttestationLifecycleStatus, second: AttestationLifecycleStatus
) -> int:
    """Compare two lifecycle statuses by RFC-0009 precedence.

    Returns a **positive** int if ``first`` dominates ``second`` (ranks higher in
    ``withdrawn ► superseded ► expired ► indeterminate ► active``), a **negative**
    int if ``second`` dominates ``first``, and ``0`` if they are the same status.

    This is a pure ordering of two *already-known* status values; it consults no
    attestation, clock, or external fact.
    """
    _require_status(first, "first")
    _require_status(second, "second")
    return (first.precedence > second.precedence) - (
        first.precedence < second.precedence
    )


def combine_attestation_lifecycle_statuses(
    statuses: Sequence[AttestationLifecycleStatus],
) -> AttestationLifecycleStatus:
    """Combine a sequence of lifecycle statuses into the single dominant one.

    The dominant status is the highest in the precedence order
    ``withdrawn ► superseded ► expired ► indeterminate ► active`` - so any
    determinate ending dominates ``indeterminate``, and ``indeterminate`` dominates
    ``active`` (a live conclusion is never reached while any input is unresolved).

    **Empty sequence -> ``indeterminate``.** With no statuses to combine there is
    nothing to determine a lifecycle from, so the honest result is ``indeterminate``
    (never a fabricated ``active``). RFC-0009 does not specify otherwise, and this
    matches the meaning of ``indeterminate`` and the never-guess doctrine.

    This is a pure combination of *already-known* statuses. It computes no status
    from time, validity windows, withdrawal/supersession claims, signatures, or
    trust; and it does not mutate ``statuses``.

    Raises:
        TypeError: if ``statuses`` is not a sequence, or any item is not an
            AttestationLifecycleStatus.
    """
    if isinstance(statuses, str) or not isinstance(statuses, Sequence):
        raise TypeError(
            "statuses must be a sequence of AttestationLifecycleStatus, "
            f"got {type(statuses).__name__}"
        )
    result = AttestationLifecycleStatus.INDETERMINATE
    seen = False
    for index, status in enumerate(statuses):
        _require_status(status, f"statuses[{index}]")
        result = (
            status
            if not seen
            else dominant_attestation_lifecycle_status(result, status)
        )
        seen = True
    return result
