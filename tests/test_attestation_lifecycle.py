"""Tests for attestation lifecycle status combination (Sprint 37).

These tests pin the *pure* RFC-0009 lifecycle precedence
``withdrawn > superseded > expired > indeterminate > active``: comparing and
combining *already-known* ``AttestationLifecycleStatus`` values. Combination is not
computation - the helpers derive no status from time, validity windows, withdrawal
or supersession claims, signatures, authority, or trust; a combined ``active`` is
neither trusted nor authoritative, and ``withdrawn`` is not authority revocation.

Consumers reach the helpers only through the public Runtime API; these tests import
them exactly as an application would.
"""

from __future__ import annotations

import pytest

from intentics.runtime import (
    AttestationLifecycleStatus,
    combine_attestation_lifecycle_statuses,
    compare_attestation_lifecycle_statuses,
)

_ACTIVE = AttestationLifecycleStatus.ACTIVE
_INDETERMINATE = AttestationLifecycleStatus.INDETERMINATE
_EXPIRED = AttestationLifecycleStatus.EXPIRED
_SUPERSEDED = AttestationLifecycleStatus.SUPERSEDED
_WITHDRAWN = AttestationLifecycleStatus.WITHDRAWN

# RFC-0009 precedence, lowest to highest.
_ASCENDING = [_ACTIVE, _INDETERMINATE, _EXPIRED, _SUPERSEDED, _WITHDRAWN]


# ---------------------------------------------------------------------------
# Precedence order
# ---------------------------------------------------------------------------


def test_precedence_order_matches_rfc_0009() -> None:
    ranks = [status.precedence for status in _ASCENDING]
    assert ranks == sorted(ranks)
    assert len(set(ranks)) == len(ranks)


@pytest.mark.parametrize(
    ("higher", "lower"),
    [
        (_WITHDRAWN, _SUPERSEDED),
        (_WITHDRAWN, _EXPIRED),
        (_WITHDRAWN, _INDETERMINATE),
        (_WITHDRAWN, _ACTIVE),
        (_SUPERSEDED, _EXPIRED),
        (_SUPERSEDED, _INDETERMINATE),
        (_SUPERSEDED, _ACTIVE),
        (_EXPIRED, _INDETERMINATE),
        (_EXPIRED, _ACTIVE),
        (_INDETERMINATE, _ACTIVE),
    ],
)
def test_dominance_pairs(
    higher: AttestationLifecycleStatus, lower: AttestationLifecycleStatus
) -> None:
    assert compare_attestation_lifecycle_statuses(higher, lower) > 0
    assert compare_attestation_lifecycle_statuses(lower, higher) < 0
    assert combine_attestation_lifecycle_statuses([lower, higher]) is higher
    assert combine_attestation_lifecycle_statuses([higher, lower]) is higher


# ---------------------------------------------------------------------------
# Compare
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", list(AttestationLifecycleStatus))
def test_compare_equal_statuses_is_zero(status: AttestationLifecycleStatus) -> None:
    assert compare_attestation_lifecycle_statuses(status, status) == 0


def test_compare_rejects_non_status() -> None:
    with pytest.raises(TypeError):
        compare_attestation_lifecycle_statuses(_ACTIVE, "withdrawn")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        compare_attestation_lifecycle_statuses(None, _ACTIVE)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Combine sequence
# ---------------------------------------------------------------------------


def test_active_combined_with_active_is_active() -> None:
    assert combine_attestation_lifecycle_statuses([_ACTIVE, _ACTIVE]) is _ACTIVE


def test_combine_sequence_returns_dominant() -> None:
    assert (
        combine_attestation_lifecycle_statuses(
            [_ACTIVE, _INDETERMINATE, _EXPIRED, _SUPERSEDED]
        )
        is _SUPERSEDED
    )
    assert (
        combine_attestation_lifecycle_statuses([_ACTIVE, _WITHDRAWN, _EXPIRED])
        is _WITHDRAWN
    )


def test_combine_single_status_returns_it() -> None:
    for status in AttestationLifecycleStatus:
        assert combine_attestation_lifecycle_statuses([status]) is status


def test_empty_sequence_is_indeterminate() -> None:
    assert combine_attestation_lifecycle_statuses([]) is _INDETERMINATE


def test_combine_accepts_tuple_and_preserves_input() -> None:
    statuses = (_ACTIVE, _EXPIRED)
    assert combine_attestation_lifecycle_statuses(statuses) is _EXPIRED
    # Input sequence is not mutated.
    assert statuses == (_ACTIVE, _EXPIRED)


def test_combine_rejects_invalid_status() -> None:
    with pytest.raises(TypeError):
        combine_attestation_lifecycle_statuses([_ACTIVE, "withdrawn"])  # type: ignore[list-item]
    with pytest.raises(TypeError):
        combine_attestation_lifecycle_statuses("active")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        combine_attestation_lifecycle_statuses([None])  # type: ignore[list-item]


# ---------------------------------------------------------------------------
# Purity and boundary: combination is not computation / trust / authority
# ---------------------------------------------------------------------------


def test_helpers_read_no_clock_registry_or_attestation() -> None:
    globals_ = combine_attestation_lifecycle_statuses.__globals__
    assert "datetime" not in globals_
    assert "AttestationRegistry" not in globals_
    assert "Attestation" not in globals_


def test_combination_is_not_trust_authority_or_decision() -> None:
    # The helpers return a lifecycle status value only - no trust/authority/decision
    # surface exists on the result.
    result = combine_attestation_lifecycle_statuses([_ACTIVE, _WITHDRAWN])
    assert isinstance(result, AttestationLifecycleStatus)
    assert result is _WITHDRAWN
    for attribute in ("is_trusted", "is_authoritative", "authorize", "revoke"):
        assert not hasattr(result, attribute)


def test_withdrawn_result_is_not_authority_revocation() -> None:
    # A withdrawn *attestation lifecycle* status is a lifecycle value, not an
    # AuthorityStatus.revoked - the two enums are distinct.
    result = combine_attestation_lifecycle_statuses([_WITHDRAWN, _ACTIVE])
    assert result is AttestationLifecycleStatus.WITHDRAWN
    assert result.value == "withdrawn"
    assert not hasattr(AttestationLifecycleStatus, "REVOKED")
