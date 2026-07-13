"""Tests for the constitutional evaluation recorder (Sprint 17).

Everything here consumes the recorder through the **public** Runtime API
(``intentics.runtime``). The tests prove the Sprint 17 doctrine: the recorder is a
single controlled construction path for audit records — it derives references from
the artifacts, enforces trace/result integrity, mints an operational record
id/timestamp when omitted, mutates nothing, and never interprets, aggregates,
persists, or decides.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalEvaluationRecord,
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


def _result(inp: Any, rule_ids: tuple[str, ...] = ("r1", "r2")) -> Any:
    rule_set = CRLRuleSet([_rule(rid) for rid in rule_ids])
    return CRLRuleSetEvaluator().evaluate(rule_set, inp)


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------


def test_recorder_creates_a_valid_record() -> None:
    inp = _input()
    result = _result(inp)
    record = ConstitutionalEvaluationRecorder().record(
        inp, result, record_id="rec-1", created_at=_NOW
    )
    assert isinstance(record, ConstitutionalEvaluationRecord)
    assert record.record_id == "rec-1"
    assert record.trace_id == "req-1"
    assert record.request_identifier == "req-1"
    assert record.evaluation_input_reference == "req-1"
    assert record.result is result
    assert record.created_at == _NOW


def test_derives_references_from_artifacts() -> None:
    # A custom request identifier flows into the record's references.
    inp = _input(identifier="req-custom-9")
    result = _result(inp)
    record = ConstitutionalEvaluationRecorder().record(inp, result)
    assert record.trace_id == "req-custom-9"
    assert record.request_identifier == "req-custom-9"
    assert record.evaluation_input_reference == "req-custom-9"


def test_optional_rule_set_reference_and_metadata() -> None:
    inp = _input()
    record = ConstitutionalEvaluationRecorder().record(
        inp, _result(inp), rule_set_reference="rs-1", metadata={"env": "test"}
    )
    assert record.rule_set_reference == "rs-1"
    assert dict(record.metadata) == {"env": "test"}


def test_defaults_rule_set_reference_and_metadata() -> None:
    inp = _input()
    record = ConstitutionalEvaluationRecorder().record(inp, _result(inp))
    assert record.rule_set_reference is None
    assert dict(record.metadata) == {}


# ---------------------------------------------------------------------------
# Record identifier policy — caller-supplied, else generated (uuid4)
# ---------------------------------------------------------------------------


def test_generates_record_id_when_omitted() -> None:
    inp = _input()
    result = _result(inp)
    recorder = ConstitutionalEvaluationRecorder()
    a = recorder.record(inp, result)
    b = recorder.record(inp, result)
    # A non-empty identifier is minted, and distinct records get distinct ids.
    assert a.record_id and b.record_id
    assert a.record_id != b.record_id


def test_caller_supplied_record_id_is_used_verbatim() -> None:
    inp = _input()
    record = ConstitutionalEvaluationRecorder().record(
        inp, _result(inp), record_id="my-own-id"
    )
    assert record.record_id == "my-own-id"


def test_empty_record_id_is_rejected() -> None:
    inp = _input()
    with pytest.raises(ValueError):
        ConstitutionalEvaluationRecorder().record(inp, _result(inp), record_id="")


# ---------------------------------------------------------------------------
# Timestamp policy — follows Sprint 16 (operational, aware); verdicts stay free
# ---------------------------------------------------------------------------


def test_generates_aware_timestamp_when_omitted() -> None:
    inp = _input()
    record = ConstitutionalEvaluationRecorder().record(inp, _result(inp))
    assert record.created_at.tzinfo is not None


def test_caller_supplied_timestamp_is_used_verbatim() -> None:
    inp = _input()
    record = ConstitutionalEvaluationRecorder().record(
        inp, _result(inp), created_at=_NOW
    )
    assert record.created_at == _NOW


def test_naive_timestamp_is_rejected() -> None:
    inp = _input()
    with pytest.raises((TypeError, ValueError)):
        ConstitutionalEvaluationRecorder().record(
            inp, _result(inp), created_at=datetime(2026, 7, 6, 12, 0, 0)
        )


def test_pure_crl_verdicts_remain_timestamp_free() -> None:
    inp = _input()
    record = ConstitutionalEvaluationRecorder().record(inp, _result(inp))
    assert not hasattr(record.result, "created_at")
    for outcome in record.result.outcomes:
        assert outcome.result is not None
        assert not hasattr(outcome.result, "created_at")


# ---------------------------------------------------------------------------
# Trace/result integrity
# ---------------------------------------------------------------------------


def test_trace_result_mismatch_fails_clearly() -> None:
    result_a = _result(_input(identifier="req-A"))
    input_b = _input(identifier="req-B")
    with pytest.raises(ValueError):
        ConstitutionalEvaluationRecorder().record(input_b, result_a)


def test_matching_trace_succeeds() -> None:
    inp = _input(identifier="req-match")
    result = _result(inp)
    record = ConstitutionalEvaluationRecorder().record(inp, result)
    assert record.trace_id == "req-match"


# ---------------------------------------------------------------------------
# Type validation
# ---------------------------------------------------------------------------


def test_rejects_non_input() -> None:
    inp = _input()
    with pytest.raises(TypeError):
        ConstitutionalEvaluationRecorder().record({"trace_id": "x"}, _result(inp))  # type: ignore[arg-type]


def test_rejects_non_result() -> None:
    inp = _input()
    with pytest.raises(TypeError):
        ConstitutionalEvaluationRecorder().record(inp, {"trace_id": "x"})  # type: ignore[arg-type]


def test_metadata_rejects_non_string_values() -> None:
    inp = _input()
    with pytest.raises((TypeError, ValueError)):
        ConstitutionalEvaluationRecorder().record(
            inp, _result(inp), metadata={"count": 3}  # type: ignore[dict-item]
        )


# ---------------------------------------------------------------------------
# Purity — no mutation
# ---------------------------------------------------------------------------


def test_does_not_mutate_result() -> None:
    inp = _input()
    result = _result(inp)
    before = result.to_dict()
    ConstitutionalEvaluationRecorder().record(inp, result)
    assert result.to_dict() == before


def test_does_not_mutate_evaluation_input() -> None:
    inp = _input()
    before = inp.to_dict()
    ConstitutionalEvaluationRecorder().record(inp, _result(inp))
    assert inp.to_dict() == before


def test_does_not_mutate_caller_metadata() -> None:
    inp = _input()
    caller_metadata = {"env": "test"}
    ConstitutionalEvaluationRecorder().record(
        inp, _result(inp), metadata=caller_metadata
    )
    assert caller_metadata == {"env": "test"}


# ---------------------------------------------------------------------------
# Boundaries — no interpretation, aggregation, or decision surface
# ---------------------------------------------------------------------------


def test_recorder_has_no_decision_or_persistence_surface() -> None:
    recorder = ConstitutionalEvaluationRecorder()
    for forbidden in (
        "verify",
        "persist",
        "save",
        "store",
        "hash",
        "sign",
        "attest",
        "interpret",
        "evaluate",
        "enforce",
        "decide",
        "summarize",
        "aggregate",
        "count",
        "score",
        "allow",
        "deny",
        "authorize",
    ):
        assert not hasattr(recorder, forbidden)


def test_recorded_record_has_no_aggregate_surface() -> None:
    inp = _input()
    record = ConstitutionalEvaluationRecorder().record(inp, _result(inp))
    for forbidden in (
        "verdict",
        "decision",
        "summary",
        "counts",
        "score",
        "legitimacy",
        "allowed",
        "denied",
        "authorized",
        "compliant",
        "enforce",
        "escalate",
    ):
        assert not hasattr(record, forbidden)
