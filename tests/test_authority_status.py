"""Tests for pure RFC-0007 authority status combination (Sprint 27).

These tests pin the *combination semantics only*: comparing and combining
already-known ``AuthorityStatus`` values under the RFC-0007 §20.3 precedence
(``revoked ► suspended ► expired ► indeterminate ► active``), the documented
empty-sequence and invalid-status behavior, and — crucially — that the helpers
resolve, look up, and decide **nothing**. Combining status is not resolving
authority; a combined ``active`` is neither trusted nor authorized.

Consumers reach the helpers only through the public Runtime API; these tests
import them exactly as an application would.
"""

from __future__ import annotations

import pytest

# Consume the helpers exactly as an application must: through the public Runtime
# API, never from intentics.runtime._internal.*.
from intentics.runtime import (
    AuthorityStatus,
    combine_authority_statuses,
    compare_authority_statuses,
    dominant_authority_status,
)

# The RFC-0007 §20.3 precedence, most-dominant first.
_PRECEDENCE_HIGH_TO_LOW = [
    AuthorityStatus.REVOKED,
    AuthorityStatus.SUSPENDED,
    AuthorityStatus.EXPIRED,
    AuthorityStatus.INDETERMINATE,
    AuthorityStatus.ACTIVE,
]


# ---------------------------------------------------------------------------
# Precedence order matches RFC-0007 exactly
# ---------------------------------------------------------------------------


def test_precedence_order_matches_rfc_0007_exactly() -> None:
    ranks = [status.precedence for status in _PRECEDENCE_HIGH_TO_LOW]
    # Strictly decreasing from revoked down to active, and total.
    assert ranks == sorted(ranks, reverse=True)
    assert len(set(ranks)) == len(ranks)


@pytest.mark.parametrize(
    ("higher", "lower"),
    [
        (AuthorityStatus.REVOKED, AuthorityStatus.SUSPENDED),
        (AuthorityStatus.REVOKED, AuthorityStatus.EXPIRED),
        (AuthorityStatus.REVOKED, AuthorityStatus.INDETERMINATE),
        (AuthorityStatus.REVOKED, AuthorityStatus.ACTIVE),
        (AuthorityStatus.SUSPENDED, AuthorityStatus.EXPIRED),
        (AuthorityStatus.SUSPENDED, AuthorityStatus.INDETERMINATE),
        (AuthorityStatus.SUSPENDED, AuthorityStatus.ACTIVE),
        (AuthorityStatus.EXPIRED, AuthorityStatus.INDETERMINATE),
        (AuthorityStatus.EXPIRED, AuthorityStatus.ACTIVE),
        (AuthorityStatus.INDETERMINATE, AuthorityStatus.ACTIVE),
    ],
)
def test_each_dominance_pair(higher: AuthorityStatus, lower: AuthorityStatus) -> None:
    # Combining the two yields the more-dominant one, either order.
    assert combine_authority_statuses([higher, lower]) is higher
    assert combine_authority_statuses([lower, higher]) is higher
    # And it agrees with the pairwise Sprint 25 helper.
    assert dominant_authority_status(higher, lower) is higher
    # Compare orders them: higher dominates (positive), lower is dominated.
    assert compare_authority_statuses(higher, lower) > 0
    assert compare_authority_statuses(lower, higher) < 0


def test_active_combined_with_active_returns_active() -> None:
    assert (
        combine_authority_statuses([AuthorityStatus.ACTIVE, AuthorityStatus.ACTIVE])
        is AuthorityStatus.ACTIVE
    )


def test_same_status_compares_equal() -> None:
    for status in AuthorityStatus:
        assert compare_authority_statuses(status, status) == 0


# ---------------------------------------------------------------------------
# Combining sequences
# ---------------------------------------------------------------------------


def test_combining_a_sequence_returns_the_dominant_status() -> None:
    assert (
        combine_authority_statuses(
            [
                AuthorityStatus.ACTIVE,
                AuthorityStatus.INDETERMINATE,
                AuthorityStatus.EXPIRED,
                AuthorityStatus.ACTIVE,
            ]
        )
        is AuthorityStatus.EXPIRED
    )
    # A revocation anywhere dominates everything else.
    assert (
        combine_authority_statuses(
            [
                AuthorityStatus.ACTIVE,
                AuthorityStatus.SUSPENDED,
                AuthorityStatus.REVOKED,
                AuthorityStatus.EXPIRED,
            ]
        )
        is AuthorityStatus.REVOKED
    )


def test_single_element_sequence_returns_that_status() -> None:
    for status in AuthorityStatus:
        assert combine_authority_statuses([status]) is status


def test_all_active_sequence_returns_active() -> None:
    assert (
        combine_authority_statuses([AuthorityStatus.ACTIVE] * 5)
        is AuthorityStatus.ACTIVE
    )


def test_indeterminate_dominates_a_field_of_active() -> None:
    # A single unresolved signal prevents a positive conclusion.
    statuses = [AuthorityStatus.ACTIVE] * 4 + [AuthorityStatus.INDETERMINATE]
    assert combine_authority_statuses(statuses) is AuthorityStatus.INDETERMINATE


def test_combine_accepts_a_tuple() -> None:
    assert (
        combine_authority_statuses((AuthorityStatus.EXPIRED, AuthorityStatus.ACTIVE))
        is AuthorityStatus.EXPIRED
    )


# ---------------------------------------------------------------------------
# Empty-sequence behavior (documented: indeterminate)
# ---------------------------------------------------------------------------


def test_empty_sequence_returns_indeterminate() -> None:
    assert combine_authority_statuses([]) is AuthorityStatus.INDETERMINATE
    assert combine_authority_statuses(()) is AuthorityStatus.INDETERMINATE


# ---------------------------------------------------------------------------
# Invalid-status behavior (documented: fail clearly)
# ---------------------------------------------------------------------------


def test_invalid_status_in_sequence_fails_clearly() -> None:
    with pytest.raises(TypeError):
        combine_authority_statuses([AuthorityStatus.ACTIVE, "revoked"])  # type: ignore[list-item]
    with pytest.raises(TypeError):
        combine_authority_statuses(["active"])  # type: ignore[list-item]


def test_non_sequence_input_fails_clearly() -> None:
    with pytest.raises(TypeError):
        combine_authority_statuses(AuthorityStatus.ACTIVE)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        combine_authority_statuses(None)  # type: ignore[arg-type]
    # A bare string is not a sequence of AuthorityStatus.
    with pytest.raises(TypeError):
        combine_authority_statuses("revoked")  # type: ignore[arg-type]


def test_compare_rejects_non_status_values() -> None:
    with pytest.raises(TypeError):
        compare_authority_statuses("revoked", AuthorityStatus.ACTIVE)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        compare_authority_statuses(AuthorityStatus.ACTIVE, 1)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Purity: no mutation, no clock, no registry, no record inspection
# ---------------------------------------------------------------------------


def test_helper_does_not_mutate_input_sequence() -> None:
    statuses = [
        AuthorityStatus.ACTIVE,
        AuthorityStatus.REVOKED,
        AuthorityStatus.EXPIRED,
    ]
    snapshot = list(statuses)
    combine_authority_statuses(statuses)
    assert statuses == snapshot


def test_helper_is_deterministic() -> None:
    statuses = [AuthorityStatus.INDETERMINATE, AuthorityStatus.ACTIVE]
    first = combine_authority_statuses(statuses)
    second = combine_authority_statuses(statuses)
    assert first is second is AuthorityStatus.INDETERMINATE


def test_helpers_do_not_access_clock_registry_or_records() -> None:
    # The helpers' defining module imports no clock, no registry, and no record
    # class, so it cannot read time, look up a registry, or inspect a record.
    for helper in (combine_authority_statuses, compare_authority_statuses):
        globals_ = helper.__globals__
        assert "datetime" not in globals_
        assert "time" not in globals_
        assert "AuthorityRecord" not in globals_
        assert "AuthorityRecordRegistry" not in globals_


def test_helpers_return_status_not_trust_or_authorization() -> None:
    # Combining statuses yields an AuthorityStatus — never a bool, a trust
    # judgment, or an allow/deny decision.
    result = combine_authority_statuses([AuthorityStatus.ACTIVE])
    assert isinstance(result, AuthorityStatus)
    assert not isinstance(result, bool)


def test_combine_operates_on_statuses_not_records() -> None:
    # The helper's only input is status values; it exposes no record/registry
    # parameter and needs none.
    import inspect

    parameters = list(inspect.signature(combine_authority_statuses).parameters)
    assert parameters == ["statuses"]
