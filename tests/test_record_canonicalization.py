"""Tests for canonical evaluation-record serialization (Sprint 18).

Everything here consumes the canonicalizer through the **public** Runtime API
(``intentics.runtime``). The tests prove the Sprint 18 doctrine: the canonical
form is deterministic (sorted object keys, stable separators, UTF-8), equivalent
records serialize identically, metadata ordering is irrelevant, the record's
operational timestamp is preserved while CRL verdicts stay timestamp-free, nothing
is mutated, and no hash/signature/attestation/verifier/decision surface is added.
"""

from __future__ import annotations

import json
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
    EvaluationRecordCanonicalizationError,
    EvaluationRecordCanonicalizer,
)

_META = "nact.action_specification.metadata"
_NOW = datetime(2026, 7, 6, 12, 0, 0, tzinfo=timezone.utc)


def _input(identifier: str = "req-1", metadata: dict[str, str] | None = None) -> Any:
    request = ConstitutionalRequest(
        identifier=identifier,
        actor=ConstitutionalActor(identifier="alice"),
        action=ConstitutionalAction(identifier="act"),
        context=ConstitutionalContext(identifier="ctx"),
        metadata=metadata or {"region": "EU"},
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


def _canon(record: Any) -> bytes:
    return EvaluationRecordCanonicalizer().canonicalize(record)


# ---------------------------------------------------------------------------
# Basic canonicalization
# ---------------------------------------------------------------------------


def test_canonicalizes_a_valid_record_to_bytes() -> None:
    out = _canon(_record())
    assert isinstance(out, bytes)
    # Round-trips to the record's own dict content.
    assert json.loads(out.decode("utf-8")) == _record().to_dict()


def test_output_is_valid_utf8_json() -> None:
    out = _canon(_record(metadata={"note": "café ☕"}))
    decoded = json.loads(out.decode("utf-8"))
    assert decoded["metadata"]["note"] == "café ☕"


# ---------------------------------------------------------------------------
# Determinism and canonical policy
# ---------------------------------------------------------------------------


def test_deterministic_across_repeated_calls() -> None:
    record = _record()
    assert _canon(record) == _canon(record)


def test_object_keys_are_sorted() -> None:
    out = _canon(_record(metadata={"z": "1", "a": "2"}))
    # Re-canonicalizing the parsed structure with sorted keys is a no-op.
    reference = json.dumps(
        json.loads(out.decode("utf-8")),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    assert out == reference


def test_no_whitespace_separators() -> None:
    out = _canon(_record()).decode("utf-8")
    assert ", " not in out
    assert '": ' not in out


def test_equivalent_records_produce_identical_output() -> None:
    assert _canon(_record()) == _canon(_record())


def test_different_content_produces_different_output() -> None:
    assert _canon(_record(record_id="rec-1")) != _canon(_record(record_id="rec-2"))


def test_metadata_ordering_does_not_affect_output() -> None:
    a = _record(metadata={"a": "1", "b": "2", "c": "3"})
    b = _record(metadata={"c": "3", "b": "2", "a": "1"})
    assert _canon(a) == _canon(b)


def test_optional_rule_set_reference_is_deterministic() -> None:
    absent = _canon(_record(rule_set_reference=None))
    present1 = _canon(_record(rule_set_reference="rs-1"))
    present2 = _canon(_record(rule_set_reference="rs-1"))
    assert present1 == present2
    assert absent != present1
    # Absent reference is represented explicitly as null.
    assert json.loads(absent.decode("utf-8"))["rule_set_reference"] is None


# ---------------------------------------------------------------------------
# Timestamp handling
# ---------------------------------------------------------------------------


def test_timestamp_is_preserved_in_canonical_form() -> None:
    data = json.loads(_canon(_record(created_at=_NOW)).decode("utf-8"))
    assert data["created_at"] == _NOW.isoformat()


def test_records_differing_only_by_timestamp_differ() -> None:
    later = datetime(2026, 7, 6, 13, 0, 0, tzinfo=timezone.utc)
    assert _canon(_record(created_at=_NOW)) != _canon(_record(created_at=later))


def test_pure_crl_verdicts_remain_timestamp_free_in_canonical_form() -> None:
    data = json.loads(_canon(_record()).decode("utf-8"))
    # The record carries created_at; the embedded result/outcomes do not.
    assert "created_at" in data
    assert "created_at" not in data["result"]
    for outcome in data["result"]["outcomes"]:
        assert outcome["result"] is None or "created_at" not in outcome["result"]


# ---------------------------------------------------------------------------
# Structured errors
# ---------------------------------------------------------------------------


def test_invalid_record_input_fails_clearly() -> None:
    with pytest.raises(EvaluationRecordCanonicalizationError) as exc:
        EvaluationRecordCanonicalizer().canonicalize({"not": "a record"})  # type: ignore[arg-type]
    assert exc.value.code == "invalid_record"


def test_unserializable_metadata_fails_clearly() -> None:
    record = _record()
    # Force non-serializable content past the record's own validation.
    object.__setattr__(record, "metadata", {"bad": object()})
    with pytest.raises(EvaluationRecordCanonicalizationError) as exc:
        EvaluationRecordCanonicalizer().canonicalize(record)
    assert exc.value.code == "unserializable_record"


def test_error_carries_structured_detail() -> None:
    try:
        EvaluationRecordCanonicalizer().canonicalize(None)  # type: ignore[arg-type]
    except EvaluationRecordCanonicalizationError as exc:
        assert exc.detail.code == "invalid_record"
        assert exc.detail.message
    else:  # pragma: no cover
        pytest.fail("expected EvaluationRecordCanonicalizationError")


# ---------------------------------------------------------------------------
# Purity — no mutation
# ---------------------------------------------------------------------------


def test_does_not_mutate_the_record() -> None:
    record = _record(metadata={"env": "test"})
    before = record.to_dict()
    _canon(record)
    assert record.to_dict() == before


def test_does_not_mutate_embedded_result() -> None:
    record = _record()
    before = record.result.to_dict()
    _canon(record)
    assert record.result.to_dict() == before


# ---------------------------------------------------------------------------
# Boundaries — no proof/verifier/decision/aggregate surface
# ---------------------------------------------------------------------------


def test_canonical_output_adds_no_proof_or_decision_fields() -> None:
    text = _canon(_record()).decode("utf-8")
    for forbidden in (
        "hash",
        "signature",
        "attestation",
        "verifier",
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
        assert forbidden not in text


def test_canonicalizer_has_no_proof_or_decision_surface() -> None:
    canon = EvaluationRecordCanonicalizer()
    for forbidden in (
        "hash",
        "sign",
        "attest",
        "verify",
        "persist",
        "save",
        "decide",
        "interpret",
        "evaluate",
        "summarize",
        "aggregate",
        "score",
    ):
        assert not hasattr(canon, forbidden)
