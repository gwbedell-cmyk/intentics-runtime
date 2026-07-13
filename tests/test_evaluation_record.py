"""Tests for the constitutional evaluation record (Sprint 16).

Everything here consumes the record through the **public** Runtime API
(``intentics.runtime``). The tests prove the Sprint 16 doctrine: the record is an
immutable audit binding that *preserves* a rule-set evaluation result without
aggregating it, carries an operational (record-level) timestamp while pure CRL
verdicts stay timestamp-free, mutates nothing, and exposes no decision surface.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalEvaluationRecord,
    ConstitutionalRequest,
    CRLExpression,
    CRLLiteral,
    CRLOperator,
    CRLRule,
    CRLRuleSet,
    CRLRuleSetEvaluationResult,
    CRLRuleSetEvaluator,
    CRLValueType,
    EvaluationInputProjector,
)

_META = "nact.action_specification.metadata"
_NOW = datetime(2026, 7, 6, 12, 0, 0, tzinfo=timezone.utc)


def _input(metadata: dict[str, str] | None = None) -> Any:
    request = ConstitutionalRequest(
        identifier="req-1",
        actor=ConstitutionalActor(identifier="alice"),
        action=ConstitutionalAction(identifier="act"),
        context=ConstitutionalContext(identifier="ctx"),
        metadata=metadata or {},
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


def _record(**overrides: Any) -> ConstitutionalEvaluationRecord:
    inp = overrides.pop("inp", None) or _input(metadata={"region": "EU"})
    result = overrides.pop("result", None)
    if result is None:
        result = _result(inp)
    kwargs: dict[str, Any] = {
        "record_id": "rec-1",
        # getattr fallback so a deliberately-wrong result (e.g. a dict) is caught
        # by the record constructor, not by this helper.
        "trace_id": getattr(result, "trace_id", "req-1"),
        "request_identifier": inp.request_identifier,
        "evaluation_input_reference": inp.trace_id,
        "result": result,
        "created_at": _NOW,
    }
    kwargs.update(overrides)
    return ConstitutionalEvaluationRecord(**kwargs)


# ---------------------------------------------------------------------------
# Construction and required fields
# ---------------------------------------------------------------------------


def test_valid_record_constructs() -> None:
    record = _record()
    assert record.record_id == "rec-1"
    assert record.trace_id == "req-1"
    assert record.request_identifier == "req-1"
    assert record.evaluation_input_reference == "req-1"
    assert isinstance(record.result, CRLRuleSetEvaluationResult)
    assert record.created_at == _NOW
    assert record.rule_set_reference is None
    assert dict(record.metadata) == {}


def test_optional_rule_set_reference_and_metadata() -> None:
    record = _record(rule_set_reference="onboarding-rules", metadata={"env": "test"})
    assert record.rule_set_reference == "onboarding-rules"
    assert dict(record.metadata) == {"env": "test"}


@pytest.mark.parametrize(
    "field",
    ["record_id", "trace_id", "request_identifier", "evaluation_input_reference"],
)
def test_required_identifiers_reject_empty(field: str) -> None:
    with pytest.raises(ValueError):
        _record(**{field: ""})


@pytest.mark.parametrize(
    "field",
    ["record_id", "trace_id", "request_identifier", "evaluation_input_reference"],
)
def test_required_identifiers_reject_non_str(field: str) -> None:
    with pytest.raises((TypeError, ValueError)):
        _record(**{field: 123})


def test_result_reference_is_required_and_typed() -> None:
    with pytest.raises(TypeError):
        _record(result={"not": "a result"})


def test_trace_id_must_match_embedded_result() -> None:
    with pytest.raises(ValueError):
        _record(trace_id="a-different-trace")


def test_rule_set_reference_when_present_must_be_non_empty() -> None:
    with pytest.raises(ValueError):
        _record(rule_set_reference="")


def test_metadata_rejects_non_string_values() -> None:
    with pytest.raises((TypeError, ValueError)):
        _record(metadata={"count": 3})


# ---------------------------------------------------------------------------
# Timestamp behaviour
# ---------------------------------------------------------------------------


def test_record_carries_an_aware_timestamp() -> None:
    record = _record(created_at=_NOW)
    assert record.created_at.tzinfo is not None


def test_record_rejects_naive_timestamp() -> None:
    with pytest.raises((TypeError, ValueError)):
        _record(created_at=datetime(2026, 7, 6, 12, 0, 0))  # no tzinfo


def test_record_accepts_non_utc_timezone() -> None:
    aware = datetime(2026, 7, 6, 12, 0, 0, tzinfo=timezone(timedelta(hours=2)))
    record = _record(created_at=aware)
    assert record.created_at == aware


def test_pure_crl_verdicts_remain_timestamp_free() -> None:
    # The record's timestamp is operational; the embedded CRL results have none.
    record = _record()
    assert not hasattr(record.result, "created_at")
    assert not hasattr(record.result, "timestamp")
    for outcome in record.result.outcomes:
        assert outcome.result is not None
        assert not hasattr(outcome.result, "created_at")
        assert not hasattr(outcome.result, "timestamp")


# ---------------------------------------------------------------------------
# Preservation without aggregation; no decision surface
# ---------------------------------------------------------------------------


def test_record_preserves_result_without_aggregating() -> None:
    inp = _input(metadata={"region": "EU"})
    result = _result(inp, rule_ids=("a", "b", "c"))
    record = _record(inp=inp, result=result)
    # The very same result object, ordered outcomes intact.
    assert record.result is result
    assert [o.rule_id for o in record.result.outcomes] == ["a", "b", "c"]


def test_record_has_no_aggregate_or_decision_surface() -> None:
    record = _record()
    for forbidden in (
        "verdict",
        "decision",
        "summary",
        "counts",
        "count",
        "score",
        "rank",
        "risk",
        "legitimacy",
        "allow",
        "allowed",
        "deny",
        "denied",
        "authorize",
        "authorized",
        "compliant",
        "enforce",
        "escalate",
        "outcome",  # singular aggregate
    ):
        assert not hasattr(record, forbidden)


# ---------------------------------------------------------------------------
# Purity — no mutation of input or outcomes
# ---------------------------------------------------------------------------


def test_record_does_not_mutate_evaluation_input() -> None:
    inp = _input(metadata={"region": "EU"})
    before = inp.to_dict()
    _record(inp=inp, result=_result(inp))
    assert inp.to_dict() == before


def test_record_does_not_mutate_result_outcomes() -> None:
    inp = _input(metadata={"region": "EU"})
    result = _result(inp)
    before = result.to_dict()
    _record(inp=inp, result=result)
    assert result.to_dict() == before


def test_record_is_frozen() -> None:
    record = _record()
    with pytest.raises((AttributeError, TypeError)):
        record.record_id = "changed"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------


def test_to_dict_serializes_all_fields() -> None:
    record = _record(rule_set_reference="rs-1", metadata={"env": "test"})
    data = record.to_dict()
    assert data["record_id"] == "rec-1"
    assert data["trace_id"] == "req-1"
    assert data["request_identifier"] == "req-1"
    assert data["evaluation_input_reference"] == "req-1"
    assert data["rule_set_reference"] == "rs-1"
    assert data["created_at"] == _NOW.isoformat()
    assert data["metadata"] == {"env": "test"}
    # The embedded result is preserved, not aggregated.
    assert [o["rule_id"] for o in data["result"]["outcomes"]] == ["r1", "r2"]
    assert "verdict" not in data
    assert "decision" not in data


def test_to_dict_null_rule_set_reference_when_absent() -> None:
    data = _record().to_dict()
    assert data["rule_set_reference"] is None
