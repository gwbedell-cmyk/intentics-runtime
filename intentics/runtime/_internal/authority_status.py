"""Private definition of pure RFC-0007 authority status combination.

This module provides **pure, deterministic** helpers for combining and comparing
already-known :class:`AuthorityStatus` values under the RFC-0007 §20.3 precedence:

```
revoked  ►  suspended  ►  expired  ►  indeterminate  ►  active
```

It complements the Sprint 25 pairwise helper ``dominant_authority_status`` (which
combines two statuses) with a sequence combiner and an explicit comparator, so a
future authority-resolution layer can fold per-link/per-record statuses into a
single dominant status without re-deriving the precedence.

**Combination is not resolution.** These helpers operate on status *values* that a
caller already holds. They do **not** resolve authority, select a version, build
or evaluate a delegation chain, look up revocation/suspension, apply trust policy,
validate attestations, evaluate packages, or make any decision. In particular they
never compute a status from a record, a clock, a validity window, revocation
material, a signature, or any external fact — the inputs are the statuses, and the
output is one of the same statuses. Nothing here inspects an ``AuthorityRecord``;
the module imports no record type, no registry, and no clock.

A held ``active`` status is not "trusted" (a trust-policy concern, RFC-0007 §25 /
RFC-0010) and not "authorized" (a decisioning concern, §26). These helpers return
an :class:`AuthorityStatus`, never a trust judgment or an allow/deny outcome.

This is a private module. Consumers must import these helpers through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Sequence

from intentics.runtime._internal.authority import (
    AuthorityStatus,
    dominant_authority_status,
)


def _require_status(value: object, context: str) -> AuthorityStatus:
    if not isinstance(value, AuthorityStatus):
        raise TypeError(
            f"{context} must be an AuthorityStatus, got {type(value).__name__}"
        )
    return value


def compare_authority_statuses(first: AuthorityStatus, second: AuthorityStatus) -> int:
    """Compare two statuses by RFC-0007 §20.3 precedence.

    Returns a **positive** int if ``first`` dominates ``second`` (ranks higher in
    ``revoked ► suspended ► expired ► indeterminate ► active``), a **negative**
    int if ``second`` dominates ``first``, and ``0`` if they are the same status.

    This is a pure ordering of two *already-known* status values; it consults no
    record, clock, or external fact.
    """
    _require_status(first, "first")
    _require_status(second, "second")
    return (first.precedence > second.precedence) - (
        first.precedence < second.precedence
    )


def combine_authority_statuses(
    statuses: Sequence[AuthorityStatus],
) -> AuthorityStatus:
    """Combine a sequence of statuses into the single dominant one (§20.3).

    The dominant status is the highest in the precedence order
    ``revoked ► suspended ► expired ► indeterminate ► active`` — so any
    determinate negative dominates ``indeterminate``, and ``indeterminate``
    dominates ``active`` (a positive conclusion is never reached while any input
    is unresolved).

    **Empty sequence → ``indeterminate``.** With no statuses to combine there is
    nothing to determine authority from, so the honest result is ``indeterminate``
    (never a fabricated ``active``). RFC-0007 does not specify otherwise, and this
    matches the §20.1 meaning of ``indeterminate`` and the never-guess doctrine.

    This is a pure combination of *already-known* statuses. It computes no status
    from time, revocation material, delegation chains, records, signatures, or
    trust; it selects no version; and it does not mutate ``statuses``.

    Raises:
        TypeError: if ``statuses`` is not a sequence, or any item is not an
            AuthorityStatus.
    """
    if isinstance(statuses, str) or not isinstance(statuses, Sequence):
        raise TypeError(
            "statuses must be a sequence of AuthorityStatus, "
            f"got {type(statuses).__name__}"
        )
    result = AuthorityStatus.INDETERMINATE
    seen = False
    for index, status in enumerate(statuses):
        _require_status(status, f"statuses[{index}]")
        result = status if not seen else dominant_authority_status(result, status)
        seen = True
    return result
