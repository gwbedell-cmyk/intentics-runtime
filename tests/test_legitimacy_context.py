"""Tests for the RFC-0002 LegitimacyContext object model (Sprint 71).

The model is the immutable, represent-only substrate of the observable constitutional
reality supplied to a future RFC-0004 verifier. Per CTO Decision D1 it records supplied
facts faithfully and evaluates nothing: it resolves no reference, recomputes no artifact
hash (OM-5 is the verifier's), reconciles no conflict, infers no fact, and derives no
aggregate status or verdict. These tests pin its local structural invariants and its
representational fidelity.
"""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

import pytest

import intentics.runtime._internal.legitimacy_context as module
from intentics.runtime import (
    IssuerKeyValidityWindow,
    IssuerTrustRecord,
    IssuerTrustStatus,
    LegitimacyContext,
    NonceLedger,
    RevocationFacts,
)

_TIME = "2026-07-12T00:00:00Z"


def _addr(seed: bytes) -> str:
    """A valid multibase base32lower SHA2-256-multihash content address."""
    multihash = bytes([0x12, 0x20]) + hashlib.sha256(seed).digest()
    return "b" + base64.b32encode(multihash).decode("ascii").rstrip("=").lower()


def _ea1(seed: bytes) -> str:
    """A well-formed RFC-0012 ``ea1:`` epistemic artifact content address."""
    payload = base64.b32encode(hashlib.sha256(seed).digest()).decode("ascii")
    return "ea1:" + payload.rstrip("=").lower()


def _na1(seed: bytes) -> str:
    payload = base64.b32encode(hashlib.sha256(seed).digest()).decode("ascii")
    return "na1:" + payload.rstrip("=").lower()


def _ik1(seed: bytes) -> str:
    payload = base64.b32encode(hashlib.sha256(seed).digest()).decode("ascii")
    return "ik1:" + payload.rstrip("=").lower()


def _nonce(seed: bytes) -> str:
    raw = hashlib.sha256(seed).digest()[:16]
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


_ADDR = _addr(b"c")
_IK1 = _ik1(b"issuer")
_NA1 = _na1(b"nact")
_NONCE = _nonce(b"nonce")


def _record(**over: object) -> IssuerTrustRecord:
    kwargs: dict[str, object] = {
        "status": IssuerTrustStatus.TRUSTED,
        "authorized_keys": ["cHVia2V5"],
    }
    kwargs.update(over)
    return IssuerTrustRecord(**kwargs)  # type: ignore[arg-type]


def _context(**over: object) -> LegitimacyContext:
    kwargs: dict[str, object] = {
        "identifier": "ctx-1",
        "verification_time": _TIME,
        "trusted_constitutions": {},
        "issuer_keyring": {},
    }
    kwargs.update(over)
    return LegitimacyContext(**kwargs)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Minimum valid context
# ---------------------------------------------------------------------------


def test_minimum_valid_context() -> None:
    ctx = _context()
    assert ctx.identifier == "ctx-1"
    assert ctx.verification_time == _TIME
    assert ctx.skew_tolerance == 0.0
    assert dict(ctx.trusted_constitutions) == {}
    assert dict(ctx.issuer_keyring) == {}
    assert ctx.revocation_facts is None
    assert ctx.nonce_ledger is None


def test_minimum_to_dict_shape() -> None:
    assert set(_context().to_dict()) == {
        "identifier",
        "verification_time",
        "skew_tolerance",
        "trusted_constitutions",
        "resolved_testimony",
        "resolved_evidence",
        "issuer_keyring",
        "revocation_facts",
        "nonce_ledger",
        "metadata",
    }


def test_context_is_immutable() -> None:
    import dataclasses

    ctx = _context()
    with pytest.raises(dataclasses.FrozenInstanceError):
        ctx.identifier = "other"  # type: ignore[misc]


def test_stored_collections_are_immutable() -> None:
    ctx = _context(trusted_constitutions={_ADDR: {"x": 1}})
    with pytest.raises(TypeError):
        ctx.trusted_constitutions[_ADDR] = {}  # type: ignore[index]
    with pytest.raises(TypeError):
        ctx.trusted_constitutions[_ADDR]["x"] = 2


def test_equal_contexts_are_equal() -> None:
    assert _context() == _context()


def test_no_aggregate_status_surface() -> None:
    ctx = _context()
    for forbidden in ("status", "valid", "legitimate", "verdict", "trusted", "ready"):
        assert not hasattr(ctx, forbidden)
        assert forbidden not in ctx.to_dict()


# ---------------------------------------------------------------------------
# Fully populated context
# ---------------------------------------------------------------------------


def _full_context() -> LegitimacyContext:
    return _context(
        skew_tolerance=30,
        trusted_constitutions={_ADDR: {"opaque": True}},
        resolved_testimony={_ea1(b"t"): {"kind": "testimony"}},
        resolved_evidence={_ea1(b"e"): {"kind": "evidence"}},
        issuer_keyring={
            _IK1: _record(
                validity_window=IssuerKeyValidityWindow(
                    not_before=_TIME, not_after="2026-08-01T00:00:00Z"
                )
            )
        },
        revocation_facts=RevocationFacts(authority="rev-auth", revoked=[_NA1]),
        nonce_ledger=NonceLedger(scope="global", consumed=[_NONCE]),
        metadata={"assembler": "test"},
    )


def test_fully_populated_preservation() -> None:
    ctx = _full_context()
    assert ctx.skew_tolerance == 30.0
    assert ctx.trusted_constitutions[_ADDR]["opaque"] is True
    assert list(ctx.resolved_testimony) == [_ea1(b"t")]
    assert list(ctx.resolved_evidence) == [_ea1(b"e")]
    assert ctx.issuer_keyring[_IK1].status is IssuerTrustStatus.TRUSTED
    assert ctx.issuer_keyring[_IK1].validity_window is not None
    assert ctx.revocation_facts is not None and list(ctx.revocation_facts.revoked) == [
        _NA1
    ]
    assert ctx.nonce_ledger is not None and list(ctx.nonce_ledger.consumed) == [_NONCE]
    assert dict(ctx.metadata) == {"assembler": "test"}


def test_full_context_serialization_is_deterministic_and_jsonable() -> None:
    ctx = _full_context()
    assert ctx.to_dict() == ctx.to_dict()
    assert json.loads(json.dumps(ctx.to_dict()))["revocation_facts"]["authority"] == (
        "rev-auth"
    )


def test_record_to_dict_shape() -> None:
    record = _record(
        validity_window=IssuerKeyValidityWindow(not_before=_TIME, not_after=None)
    )
    assert record.to_dict() == {
        "status": "trusted",
        "authorized_keys": ["cHVia2V5"],
        "validity_window": {"not_before": _TIME, "not_after": None},
    }


# ---------------------------------------------------------------------------
# Independent axes
# ---------------------------------------------------------------------------


def test_missing_optional_axes_are_absent_not_false() -> None:
    ctx = _context()
    assert ctx.revocation_facts is None
    assert ctx.nonce_ledger is None
    dumped = ctx.to_dict()
    assert dumped["revocation_facts"] is None
    assert dumped["nonce_ledger"] is None
    # Absent is null, never a fabricated false/empty verdict.
    assert dumped["revocation_facts"] is not False


def test_present_but_empty_revocation_differs_from_absent() -> None:
    absent = _context()
    present_empty = _context(revocation_facts=RevocationFacts(authority="a"))
    assert absent.to_dict()["revocation_facts"] is None
    assert present_empty.to_dict()["revocation_facts"] == {
        "authority": "a",
        "revoked": [],
    }


def test_distinct_trust_statuses_are_preserved_side_by_side() -> None:
    ctx = _context(
        issuer_keyring={
            _ik1(b"a"): _record(status=IssuerTrustStatus.TRUSTED),
            _ik1(b"b"): _record(status=IssuerTrustStatus.UNTRUSTED),
            _ik1(b"c"): _record(status=IssuerTrustStatus.REVOKED),
        }
    )
    statuses = {k: r.status for k, r in ctx.issuer_keyring.items()}
    assert set(statuses.values()) == {
        IssuerTrustStatus.TRUSTED,
        IssuerTrustStatus.UNTRUSTED,
        IssuerTrustStatus.REVOKED,
    }


def test_revoked_issuer_key_does_not_imply_nact_revocation() -> None:
    # Two independent axes: a revoked issuer record and empty revocation_facts coexist.
    ctx = _context(
        issuer_keyring={_IK1: _record(status=IssuerTrustStatus.REVOKED)},
        revocation_facts=RevocationFacts(authority="a"),
    )
    assert ctx.issuer_keyring[_IK1].status is IssuerTrustStatus.REVOKED
    assert ctx.revocation_facts is not None
    assert list(ctx.revocation_facts.revoked) == []


# ---------------------------------------------------------------------------
# Invalid local structure
# ---------------------------------------------------------------------------


def test_empty_identifier_rejected() -> None:
    with pytest.raises(ValueError):
        _context(identifier="")


def test_non_string_identifier_rejected() -> None:
    with pytest.raises(TypeError):
        _context(identifier=123)


def test_malformed_content_address_key_rejected() -> None:
    with pytest.raises(ValueError):
        _context(trusted_constitutions={"not-an-address": {}})


# ---------------------------------------------------------------------------
# RFC-0012 epistemic-artifact key grammar for resolved_testimony/resolved_evidence.
# These collections are keyed by ``ea1:`` addresses (a distinct, domain-separated
# grammar), NOT by the Constitution ``b…`` multibase/multihash address. A Constitution
# address used here is structurally invalid (normative defect correction, Sprint 74c-1).
# ---------------------------------------------------------------------------


def test_valid_ea1_testimony_key_accepted() -> None:
    ctx = _context(resolved_testimony={_ea1(b"t"): {"kind": "testimony"}})
    assert list(ctx.resolved_testimony) == [_ea1(b"t")]


def test_valid_ea1_evidence_key_accepted() -> None:
    ctx = _context(resolved_evidence={_ea1(b"e"): {"kind": "evidence"}})
    assert list(ctx.resolved_evidence) == [_ea1(b"e")]


def test_constitution_style_key_rejected_for_testimony() -> None:
    # A ``b…`` Constitution address is not an epistemic-artifact address.
    with pytest.raises(ValueError):
        _context(resolved_testimony={_ADDR: {"kind": "testimony"}})


def test_constitution_style_key_rejected_for_evidence() -> None:
    with pytest.raises(ValueError):
        _context(resolved_evidence={_ADDR: {"kind": "evidence"}})


@pytest.mark.parametrize(
    "bad_key",
    [
        "ea1:",  # empty payload
        "ea1:MFRGGZDF",  # uppercase base32
        "ea1:mfrggzdf======",  # padded
        "ea1:mfrggzdf!",  # non-base32 character
        "ea2:mfrggzdf",  # unsupported ea-family version
        "mfrggzdfmfrggzdf",  # no scheme / bare payload
        _ADDR,  # Constitution multibase/multihash address
    ],
)
def test_malformed_or_unsupported_epistemic_key_rejected(bad_key: str) -> None:
    with pytest.raises(ValueError):
        _context(resolved_testimony={bad_key: {"kind": "testimony"}})
    with pytest.raises(ValueError):
        _context(resolved_evidence={bad_key: {"kind": "evidence"}})


def test_malformed_issuer_keyring_key_rejected() -> None:
    with pytest.raises(ValueError):
        _context(issuer_keyring={"not-ik1": _record()})


def test_malformed_revoked_id_rejected() -> None:
    with pytest.raises(ValueError):
        RevocationFacts(authority="a", revoked=["not-na1"])


def test_malformed_nonce_rejected() -> None:
    with pytest.raises(ValueError):
        NonceLedger(scope="global", consumed=["!!!not-base64url"])


def test_invalid_trust_status_rejected() -> None:
    with pytest.raises(TypeError):
        IssuerTrustRecord(status="trusted", authorized_keys=[])  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "bad_time",
    ["2026-07-12T00:00:00", "2026-07-12T00:00:00+05:00", "not-a-time", "2026-07-12"],
)
def test_malformed_verification_time_rejected(bad_time: str) -> None:
    with pytest.raises(ValueError):
        _context(verification_time=bad_time)


def test_negative_skew_rejected() -> None:
    with pytest.raises(ValueError):
        _context(skew_tolerance=-1)


def test_boolean_skew_rejected() -> None:
    with pytest.raises(TypeError):
        _context(skew_tolerance=True)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_skew_rejected(bad: float) -> None:
    with pytest.raises(ValueError):
        _context(skew_tolerance=bad)


@pytest.mark.parametrize("bad", [float("nan"), float("inf")])
def test_non_finite_number_in_artifact_rejected(bad: float) -> None:
    with pytest.raises(ValueError):
        _context(trusted_constitutions={_ADDR: {"n": bad}})


def test_arbitrary_object_in_artifact_rejected() -> None:
    with pytest.raises(TypeError):
        _context(trusted_constitutions={_ADDR: {"bad": object()}})


def test_callable_in_artifact_rejected() -> None:
    with pytest.raises(TypeError):
        _context(trusted_constitutions={_ADDR: (lambda: 1)})


def test_non_string_artifact_object_key_rejected() -> None:
    with pytest.raises(TypeError):
        _context(trusted_constitutions={_ADDR: {1: "x"}})


def test_incompatible_lookalike_record_rejected() -> None:
    # A dict that "looks like" a record is not an IssuerTrustRecord.
    with pytest.raises(TypeError):
        _context(issuer_keyring={_IK1: {"status": "trusted"}})


# ---------------------------------------------------------------------------
# Representational fidelity
# ---------------------------------------------------------------------------


def test_duplicate_revoked_ids_preserved() -> None:
    facts = RevocationFacts(authority="a", revoked=[_NA1, _NA1])
    assert list(facts.revoked) == [_NA1, _NA1]


def test_supplied_revoked_order_preserved() -> None:
    a, b, c = _na1(b"1"), _na1(b"2"), _na1(b"3")
    facts = RevocationFacts(authority="a", revoked=[c, a, b])
    assert list(facts.revoked) == [c, a, b]


def test_supplied_nonce_order_and_duplicates_preserved() -> None:
    n1, n2 = _nonce(b"1"), _nonce(b"2")
    ledger = NonceLedger(scope="s", consumed=[n2, n1, n2])
    assert list(ledger.consumed) == [n2, n1, n2]


def test_construction_does_not_mutate_supplied_collections() -> None:
    source = {_ADDR: {"x": 1}}
    ctx = _context(trusted_constitutions=source)
    source[_addr(b"other")] = {"y": 2}
    source[_ADDR]["x"] = 999
    assert list(ctx.trusted_constitutions) == [_ADDR]
    assert ctx.trusted_constitutions[_ADDR]["x"] == 1


def test_status_is_stored_without_truth_assignment() -> None:
    # An untrusted record is preserved as untrusted; nothing is "evaluated" to trusted.
    ctx = _context(issuer_keyring={_IK1: _record(status=IssuerTrustStatus.UNTRUSTED)})
    assert ctx.issuer_keyring[_IK1].status is IssuerTrustStatus.UNTRUSTED


# ---------------------------------------------------------------------------
# Temporal behavior
# ---------------------------------------------------------------------------


def test_canonical_utc_z_timestamp_accepted_and_unchanged() -> None:
    ctx = _context(verification_time="2026-12-31T23:59:59Z")
    assert ctx.verification_time == "2026-12-31T23:59:59Z"


def test_validity_window_timestamps_validated() -> None:
    with pytest.raises(ValueError):
        IssuerKeyValidityWindow(not_before="2026-07-12T00:00:00")
    window = IssuerKeyValidityWindow(not_before=_TIME, not_after=None)
    assert window.not_before == _TIME
    assert window.not_after is None


def test_construction_reads_no_wall_clock() -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
    assert "datetime.now" not in source
    assert "time.time" not in source
    assert "utcnow" not in source


# ---------------------------------------------------------------------------
# Architectural boundaries and security
# ---------------------------------------------------------------------------


def test_module_contains_no_dynamic_execution_surface() -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
    for forbidden in (
        "eval(",
        "exec(",
        "__import__",
        "importlib",
        "compile(",
        "pickle",
        "yaml",
        "subprocess",
        "os.system",
        "socket",
        "urllib",
        "marshal",
    ):
        assert forbidden not in source


def test_module_introduces_no_verifier_or_evaluation_surface() -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
    for forbidden in (
        "VerificationResult",
        "Verifier",
        "ConstitutionPredicateEvaluator",
        "def evaluate",
        "def verify",
        "def resolve",
        "def mu",
        "def xi",
    ):
        assert forbidden not in source


def test_context_exposes_no_evaluation_methods() -> None:
    ctx = _context()
    for forbidden in (
        "evaluate",
        "verify",
        "resolve",
        "is_legitimate",
        "score",
        "aggregate",
    ):
        assert not hasattr(ctx, forbidden)
