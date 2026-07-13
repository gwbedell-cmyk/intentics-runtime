"""Tests for the evaluation-record digest (Sprint 19).

Everything here consumes the digestor through the **public** Runtime API
(``intentics.runtime``). The tests prove the Sprint 19 doctrine: the digest is a
deterministic SHA-256 fingerprint over the Sprint 18 canonical bytes — equivalent
records digest identically, different records differ, nothing is mutated, and the
result is a fingerprint only (no signature / attestation / verifier / decision
surface).
"""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalEvaluationRecorder,
    ConstitutionalRequest,
    CRLExpression,
    CRLLiteral,
    CRLOperator,
    CRLRule,
    CRLRuleSet,
    CRLRuleSetEvaluator,
    CRLValueType,
    EvaluationInputProjector,
    EvaluationRecordCanonicalizer,
    EvaluationRecordDigest,
    EvaluationRecordDigestError,
    EvaluationRecordDigestor,
)

_META = "nact.action_specification.metadata"
_NOW = datetime(2026, 7, 6, 12, 0, 0, tzinfo=timezone.utc)
_HEX64 = re.compile(r"\A[0-9a-f]{64}\Z")


def _input(identifier: str = "req-1") -> Any:
    request = ConstitutionalRequest(
        identifier=identifier,
        actor=ConstitutionalActor(identifier="alice"),
        action=ConstitutionalAction(identifier="act"),
        context=ConstitutionalContext(identifier="ctx"),
        metadata={"region": "EU"},
    )
    return EvaluationInputProjector().project(request)


def _rule(rule_id: str = "r1") -> CRLRule:
    return CRLRule(
        crl_version="1",
        rule_id=rule_id,
        rule_version="1",
        expression=CRLExpression(
            operator=CRLOperator.EQUALS,
            field=f"{_META}.region",
            value=CRLLiteral(CRLValueType.STRING, "EU"),
        ),
    )


def _record(
    *,
    identifier: str = "req-1",
    record_id: str = "rec-1",
    created_at: datetime = _NOW,
    rule_set_reference: str | None = None,
    metadata: dict[str, str] | None = None,
    rule_ids: tuple[str, ...] = ("r1", "r2"),
) -> Any:
    inp = _input(identifier=identifier)
    rule_set = CRLRuleSet([_rule(rid) for rid in rule_ids])
    result = CRLRuleSetEvaluator().evaluate(rule_set, inp)
    return ConstitutionalEvaluationRecorder().record(
        inp,
        result,
        record_id=record_id,
        created_at=created_at,
        rule_set_reference=rule_set_reference,
        metadata=metadata,
    )


def _digest(record: Any) -> EvaluationRecordDigest:
    return EvaluationRecordDigestor().digest(record)


# ---------------------------------------------------------------------------
# Basic digesting
# ---------------------------------------------------------------------------


def test_digests_a_valid_record() -> None:
    digest = _digest(_record())
    assert isinstance(digest, EvaluationRecordDigest)
    assert digest.record_id == "rec-1"
    assert digest.trace_id == "req-1"
    assert digest.algorithm == "sha-256"
    assert digest.canonicalization == "intentics-canonical-json/1"
    assert _HEX64.match(digest.value)


def test_digest_matches_sha256_of_canonical_bytes() -> None:
    record = _record()
    canonical = EvaluationRecordCanonicalizer().canonicalize(record)
    expected = hashlib.sha256(canonical).hexdigest()
    assert _digest(record).value == expected


# ---------------------------------------------------------------------------
# Determinism
# ---------------------------------------------------------------------------


def test_deterministic_across_repeated_calls() -> None:
    record = _record()
    assert _digest(record).value == _digest(record).value


def test_equivalent_records_produce_identical_digests() -> None:
    assert _digest(_record()).value == _digest(_record()).value


def test_metadata_ordering_does_not_change_digest() -> None:
    a = _record(metadata={"a": "1", "b": "2", "c": "3"})
    b = _record(metadata={"c": "3", "b": "2", "a": "1"})
    assert _digest(a).value == _digest(b).value


def test_different_record_content_produces_different_digest() -> None:
    assert (
        _digest(_record(record_id="rec-1")).value
        != _digest(_record(record_id="rec-2")).value
    )


def test_different_timestamp_changes_digest() -> None:
    later = datetime(2026, 7, 6, 13, 0, 0, tzinfo=timezone.utc)
    assert (
        _digest(_record(created_at=_NOW)).value
        != _digest(_record(created_at=later)).value
    )


# ---------------------------------------------------------------------------
# Value format
# ---------------------------------------------------------------------------


def test_value_is_lowercase_hex_of_length_64() -> None:
    value = _digest(_record()).value
    assert len(value) == 64
    assert value == value.lower()
    assert _HEX64.match(value)


def test_digest_to_dict_serializes_all_fields() -> None:
    data = _digest(_record()).to_dict()
    assert set(data) == {
        "record_id",
        "trace_id",
        "algorithm",
        "value",
        "canonicalization",
    }
    assert data["algorithm"] == "sha-256"


# ---------------------------------------------------------------------------
# Structured errors
# ---------------------------------------------------------------------------


def test_invalid_record_input_fails_clearly() -> None:
    with pytest.raises(EvaluationRecordDigestError) as exc:
        EvaluationRecordDigestor().digest({"not": "a record"})  # type: ignore[arg-type]
    assert exc.value.code == "invalid_record"


def test_canonicalization_failure_fails_clearly() -> None:
    record = _record()
    # Force non-serializable content past the record's own validation.
    object.__setattr__(record, "metadata", {"bad": object()})
    with pytest.raises(EvaluationRecordDigestError) as exc:
        EvaluationRecordDigestor().digest(record)
    assert exc.value.code == "canonicalization_failed"
    assert exc.value.detail.details.get("cause") == "unserializable_record"


def test_error_carries_structured_detail() -> None:
    try:
        EvaluationRecordDigestor().digest(None)  # type: ignore[arg-type]
    except EvaluationRecordDigestError as exc:
        assert exc.detail.code == "invalid_record"
        assert exc.detail.message
    else:  # pragma: no cover
        pytest.fail("expected EvaluationRecordDigestError")


# ---------------------------------------------------------------------------
# Purity — no mutation
# ---------------------------------------------------------------------------


def test_does_not_mutate_the_record() -> None:
    record = _record(metadata={"env": "test"})
    before = record.to_dict()
    _digest(record)
    assert record.to_dict() == before


def test_does_not_mutate_embedded_result() -> None:
    record = _record()
    before = record.result.to_dict()
    _digest(record)
    assert record.result.to_dict() == before


# ---------------------------------------------------------------------------
# Boundaries — fingerprint only, no signature/attestation/verifier/decision
# ---------------------------------------------------------------------------


def test_digest_has_no_signature_or_attestation_fields() -> None:
    digest = _digest(_record())
    for forbidden in (
        "signature",
        "signer",
        "public_key",
        "publickey",
        "attestation",
        "verifier",
        "verification",
    ):
        assert not hasattr(digest, forbidden)


def test_digest_has_no_decision_or_aggregate_surface() -> None:
    digest = _digest(_record())
    for forbidden in (
        "verdict",
        "decision",
        "summary",
        "counts",
        "score",
        "allowed",
        "denied",
        "authorize",
        "compliant",
        "legitimacy",
        "enforce",
        "escalate",
    ):
        assert not hasattr(digest, forbidden)


def test_digest_to_dict_adds_no_signature_or_decision_fields() -> None:
    data = _digest(_record()).to_dict()
    for forbidden in (
        "signature",
        "signer",
        "public_key",
        "attestation",
        "verifier",
        "verdict",
        "decision",
        "summary",
        "counts",
        "score",
    ):
        assert forbidden not in data


def test_digestor_has_no_sign_or_verify_surface() -> None:
    digestor = EvaluationRecordDigestor()
    for forbidden in (
        "sign",
        "attest",
        "verify",
        "persist",
        "save",
        "decide",
        "interpret",
        "evaluate",
    ):
        assert not hasattr(digestor, forbidden)
