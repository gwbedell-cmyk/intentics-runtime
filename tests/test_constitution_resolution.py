"""Tests for RFC-0002 trusted-Constitution resolution and integrity (Sprint 74a).

``TrustedConstitutionResolver`` implements the RFC-0002 §5 resolve-constitution
observation: it selects the referenced Constitution from a LegitimacyContext's
``trusted_constitutions``, verifies content integrity (OM-5/INV-5), and honors the
version pin - deterministically, from the supplied context only, evaluating nothing.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

import intentics.runtime._internal.constitution_resolution as module
from intentics.runtime import (
    Constitution,
    ConstitutionConstraint,
    ConstitutionContentAddresser,
    ConstitutionRequirement,
    ConstitutionResolution,
    ConstitutionResolutionReason,
    ConstitutionResolutionStatus,
    ConstitutionWeight,
    LegitimacyContext,
    NActConstitutionReference,
    TrustedConstitutionResolver,
)

_TIME = "2026-07-12T00:00:00Z"
_ADDRESSER = ConstitutionContentAddresser()


def _constitution(version: str = "2.0") -> Constitution:
    return Constitution(
        identifier="org.example.access",
        version=version,
        constraints=[
            ConstitutionConstraint(
                identifier="c1", rule="role == admin", weight=ConstitutionWeight(2)
            )
        ],
        requirements=[ConstitutionRequirement(evidence_type="kyc")],
        metadata={"a": "1"},
    )


def _other() -> Constitution:
    return Constitution(identifier="other.constitution", version="9")


def _address(constitution: Constitution) -> str:
    return _ADDRESSER.address(constitution).address


def _context(trusted: Mapping[str, Any]) -> LegitimacyContext:
    return LegitimacyContext(
        identifier="ctx-1",
        verification_time=_TIME,
        trusted_constitutions=trusted,
        issuer_keyring={},
    )


def _ref(hash_: str, version: str) -> NActConstitutionReference:
    return NActConstitutionReference(hash=hash_, version=version)


def _resolve(
    trusted: Mapping[str, Any], reference: NActConstitutionReference
) -> ConstitutionResolution:
    return TrustedConstitutionResolver().resolve(_context(trusted), reference)


# ---------------------------------------------------------------------------
# RESOLVED
# ---------------------------------------------------------------------------


def test_resolved_returns_the_integrity_verified_constitution() -> None:
    c = _constitution()
    addr = _address(c)
    result = _resolve({addr: c.to_dict()}, _ref(addr, "2.0"))
    assert result.status is ConstitutionResolutionStatus.RESOLVED
    assert result.resolved is True
    assert result.constitution == c
    assert result.reason is None
    assert result.reference_hash == addr
    assert result.reference_version == "2.0"


def test_resolution_is_deterministic() -> None:
    c = _constitution()
    addr = _address(c)
    trusted = {addr: c.to_dict()}
    ref = _ref(addr, "2.0")
    assert _resolve(trusted, ref).to_dict() == _resolve(trusted, ref).to_dict()


def test_resolution_does_not_mutate_the_context() -> None:
    c = _constitution()
    addr = _address(c)
    context = _context({addr: c.to_dict()})
    before = context.to_dict()
    TrustedConstitutionResolver().resolve(context, _ref(addr, "2.0"))
    assert context.to_dict() == before


# ---------------------------------------------------------------------------
# NOT_FOUND
# ---------------------------------------------------------------------------


def test_not_found_when_hash_absent() -> None:
    c = _constitution()
    result = _resolve({}, _ref(_address(c), "2.0"))
    assert result.status is ConstitutionResolutionStatus.NOT_FOUND
    assert result.resolved is False
    assert result.constitution is None
    assert result.reason is not None
    assert result.reason.code == "not_found"


def test_not_found_when_a_different_constitution_is_trusted() -> None:
    c = _constitution()
    other = _other()
    result = _resolve({_address(other): other.to_dict()}, _ref(_address(c), "2.0"))
    assert result.status is ConstitutionResolutionStatus.NOT_FOUND


# ---------------------------------------------------------------------------
# VERSION_MISMATCH
# ---------------------------------------------------------------------------


def test_version_mismatch_when_pin_differs() -> None:
    c = _constitution(version="2.0")
    addr = _address(c)
    result = _resolve({addr: c.to_dict()}, _ref(addr, "9.9"))
    assert result.status is ConstitutionResolutionStatus.VERSION_MISMATCH
    assert result.constitution is None
    assert result.reason is not None
    assert result.reason.details["resolved_version"] == "2.0"


# ---------------------------------------------------------------------------
# INTEGRITY_FAILURE (OM-5/INV-5)
# ---------------------------------------------------------------------------


def test_integrity_failure_when_artifact_keyed_under_wrong_address() -> None:
    c = _constitution()
    other = _other()
    # A valid constitution stored under c's address: it does not hash to that key.
    result = _resolve({_address(c): other.to_dict()}, _ref(_address(c), "2.0"))
    assert result.status is ConstitutionResolutionStatus.INTEGRITY_FAILURE
    assert result.constitution is None
    assert result.reason is not None
    assert result.reason.details["computed_address"] == _address(other)


# ---------------------------------------------------------------------------
# MALFORMED_ARTIFACT
# ---------------------------------------------------------------------------


def test_malformed_artifact_unknown_field() -> None:
    c = _constitution()
    addr = _address(c)
    result = _resolve({addr: {"garbage": 1}}, _ref(addr, "2.0"))
    assert result.status is ConstitutionResolutionStatus.MALFORMED_ARTIFACT
    assert result.constitution is None


def test_malformed_artifact_non_object() -> None:
    c = _constitution()
    addr = _address(c)
    result = _resolve({addr: [1, 2, 3]}, _ref(addr, "2.0"))
    assert result.status is ConstitutionResolutionStatus.MALFORMED_ARTIFACT


# ---------------------------------------------------------------------------
# Wrong-typed arguments fail closed
# ---------------------------------------------------------------------------


def test_wrong_context_type_rejected() -> None:
    c = _constitution()
    with pytest.raises(TypeError):
        TrustedConstitutionResolver().resolve("not a context", _ref(_address(c), "2.0"))  # type: ignore[arg-type]


def test_wrong_reference_type_rejected() -> None:
    with pytest.raises(TypeError):
        TrustedConstitutionResolver().resolve(_context({}), {"hash": "x"})  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# ConstitutionResolution model invariants
# ---------------------------------------------------------------------------


def test_resolution_to_dict_shape() -> None:
    c = _constitution()
    addr = _address(c)
    dumped = _resolve({addr: c.to_dict()}, _ref(addr, "2.0")).to_dict()
    assert set(dumped) == {
        "status",
        "reference_hash",
        "reference_version",
        "constitution",
        "reason",
    }
    assert dumped["status"] == "resolved"
    assert dumped["constitution"] == c.to_dict()
    assert dumped["reason"] is None


def test_resolved_requires_constitution_and_no_reason() -> None:
    with pytest.raises(ValueError):
        ConstitutionResolution(
            status=ConstitutionResolutionStatus.RESOLVED,
            reference_hash="h",
            reference_version="1",
        )  # missing constitution


def test_non_resolved_requires_reason_and_no_constitution() -> None:
    with pytest.raises(ValueError):
        ConstitutionResolution(
            status=ConstitutionResolutionStatus.NOT_FOUND,
            reference_hash="h",
            reference_version="1",
        )  # missing reason
    with pytest.raises(ValueError):
        ConstitutionResolution(
            status=ConstitutionResolutionStatus.NOT_FOUND,
            reference_hash="h",
            reference_version="1",
            constitution=_constitution(),
            reason=ConstitutionResolutionReason(code="x", message="y"),
        )  # must not carry a constitution


def test_every_resolution_status_value() -> None:
    assert {s.value for s in ConstitutionResolutionStatus} == {
        "resolved",
        "not_found",
        "malformed_artifact",
        "integrity_failure",
        "version_mismatch",
    }


# ---------------------------------------------------------------------------
# Closure / security: no external I/O or dynamic execution
# ---------------------------------------------------------------------------


def test_module_has_no_external_io_or_dynamic_execution() -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
    for forbidden in (
        "eval(",
        "exec(",
        "__import__",
        "importlib",
        "pickle",
        "subprocess",
        "socket",
        "urllib",
        "open(",
        "os.environ",
        "datetime.now",
        "time.time",
    ):
        assert forbidden not in source
