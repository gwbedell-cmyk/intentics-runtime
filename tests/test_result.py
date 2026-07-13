"""Tests for the Runtime result envelope.

Everything here consumes the envelope through the **public** Runtime API
(``intentics.runtime``), exactly as a future Runtime module or application
would. The tests prove that success and failure envelopes are constructible and
structurally validated, that errors are structured and serializable, and that
the envelope contains no decision, verification, scoring, or enforcement
behaviour.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timezone
from typing import Any

import pytest

from intentics.runtime import (
    ResultStatus,
    RuntimeErrorDetail,
    RuntimeResult,
)

TS = datetime(2026, 7, 5, 12, 0, 0, tzinfo=timezone.utc)


def _construct(cls: Any, **kwargs: Any) -> Any:
    """Construct ``cls`` with deliberately-typed-``Any`` kwargs.

    Routing intentionally-invalid inputs through an ``Any``-typed helper keeps
    the *runtime* validation under test without the static type checker (rightly)
    rejecting the bad values at the call site.
    """
    return cls(**kwargs)


def _error() -> RuntimeErrorDetail:
    return RuntimeErrorDetail(code="E_EXAMPLE", message="something failed")


# ---------------------------------------------------------------------------
# Valid construction — success and failure
# ---------------------------------------------------------------------------


def test_minimal_success_result() -> None:
    result = RuntimeResult(status=ResultStatus.SUCCESS, trace_id="t-1", created_at=TS)
    assert result.status is ResultStatus.SUCCESS
    assert result.payload is None
    assert result.error is None


def test_full_success_result() -> None:
    result = RuntimeResult(
        status=ResultStatus.SUCCESS,
        trace_id="t-1",
        created_at=TS,
        payload={"key": "value"},
        metadata={"source": "unit-test"},
    )
    assert result.payload == {"key": "value"}
    assert result.metadata == {"source": "unit-test"}


def test_minimal_failure_result() -> None:
    error = _error()
    result = RuntimeResult(
        status=ResultStatus.FAILURE, trace_id="t-2", created_at=TS, error=error
    )
    assert result.status is ResultStatus.FAILURE
    assert result.error == error


def test_error_detail_is_structured() -> None:
    error = RuntimeErrorDetail(
        code="E_VALIDATION",
        message="trace_id is required",
        details={"field": "trace_id"},
    )
    assert error.code == "E_VALIDATION"
    assert error.details == {"field": "trace_id"}


def test_result_status_has_exactly_two_members() -> None:
    assert {status.name for status in ResultStatus} == {"SUCCESS", "FAILURE"}
    assert {status.value for status in ResultStatus} == {"success", "failure"}


# ---------------------------------------------------------------------------
# Invalid structures fail clearly
# ---------------------------------------------------------------------------


def test_missing_trace_id_is_rejected() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        RuntimeResult(status=ResultStatus.SUCCESS, trace_id="", created_at=TS)


def test_non_status_is_rejected() -> None:
    with pytest.raises(TypeError, match="must be a ResultStatus"):
        _construct(RuntimeResult, status="success", trace_id="t", created_at=TS)


def test_naive_timestamp_is_rejected() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        RuntimeResult(
            status=ResultStatus.SUCCESS, trace_id="t", created_at=datetime(2026, 7, 5)
        )


def test_non_datetime_created_at_is_rejected() -> None:
    with pytest.raises(TypeError, match="created_at must be a datetime"):
        _construct(
            RuntimeResult, status=ResultStatus.SUCCESS, trace_id="t", created_at="today"
        )


def test_non_error_detail_is_rejected() -> None:
    with pytest.raises(TypeError, match="must be a RuntimeErrorDetail"):
        _construct(
            RuntimeResult,
            status=ResultStatus.FAILURE,
            trace_id="t",
            created_at=TS,
            error="boom",
        )


def test_bad_payload_type_is_rejected() -> None:
    with pytest.raises(TypeError, match="values must be str"):
        _construct(
            RuntimeResult,
            status=ResultStatus.SUCCESS,
            trace_id="t",
            created_at=TS,
            payload={"k": 1},
        )


def test_failure_requires_error() -> None:
    with pytest.raises(ValueError, match="FAILURE result must include an error"):
        RuntimeResult(status=ResultStatus.FAILURE, trace_id="t", created_at=TS)


def test_success_forbids_error() -> None:
    with pytest.raises(ValueError, match="SUCCESS result must not include an error"):
        RuntimeResult(
            status=ResultStatus.SUCCESS, trace_id="t", created_at=TS, error=_error()
        )


def test_error_detail_requires_code_and_message() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        RuntimeErrorDetail(code="", message="m")
    with pytest.raises(ValueError, match="non-empty"):
        RuntimeErrorDetail(code="c", message="")


# ---------------------------------------------------------------------------
# Serialization round-trips
# ---------------------------------------------------------------------------


def test_success_result_round_trips() -> None:
    result = RuntimeResult(
        status=ResultStatus.SUCCESS,
        trace_id="t-1",
        created_at=TS,
        payload={"key": "value"},
        metadata={"source": "unit-test"},
    )
    assert RuntimeResult.from_dict(result.to_dict()) == result


def test_failure_result_round_trips() -> None:
    result = RuntimeResult(
        status=ResultStatus.FAILURE,
        trace_id="t-2",
        created_at=TS,
        error=RuntimeErrorDetail(code="E_X", message="boom", details={"where": "here"}),
    )
    assert RuntimeResult.from_dict(result.to_dict()) == result


def test_error_detail_round_trips() -> None:
    error = _error()
    assert RuntimeErrorDetail.from_dict(error.to_dict()) == error


def test_to_dict_is_json_shaped() -> None:
    result = RuntimeResult(
        status=ResultStatus.FAILURE, trace_id="t", created_at=TS, error=_error()
    )
    data = result.to_dict()
    assert data["status"] == "failure"
    assert data["created_at"] == TS.isoformat()
    assert data["payload"] is None
    assert isinstance(data["error"], dict)


def test_from_dict_reports_missing_required_field() -> None:
    with pytest.raises(ValueError, match="requires field 'trace_id'"):
        RuntimeResult.from_dict({"status": "success", "created_at": TS.isoformat()})


def test_from_dict_rejects_invalid_status() -> None:
    with pytest.raises(ValueError, match="invalid status"):
        RuntimeResult.from_dict(
            {"status": "maybe", "trace_id": "t", "created_at": TS.isoformat()}
        )


def test_from_dict_rejects_invalid_timestamp() -> None:
    with pytest.raises(ValueError, match="invalid created_at"):
        RuntimeResult.from_dict(
            {"status": "success", "trace_id": "t", "created_at": "not-a-time"}
        )


def test_from_dict_rejects_non_mapping() -> None:
    with pytest.raises(TypeError, match="must be a mapping"):
        RuntimeResult.from_dict(["not", "a", "mapping"])  # type: ignore[arg-type]


def test_from_dict_accepts_already_parsed_values() -> None:
    """``from_dict`` tolerates a pre-parsed status enum and datetime."""
    result = RuntimeResult.from_dict(
        {"status": ResultStatus.SUCCESS, "trace_id": "t", "created_at": TS}
    )
    assert result.status is ResultStatus.SUCCESS
    assert result.created_at == TS


def test_from_dict_rejects_non_datetime_non_str_timestamp() -> None:
    with pytest.raises(TypeError, match="created_at must be a datetime or ISO 8601"):
        RuntimeResult.from_dict(
            {"status": "success", "trace_id": "t", "created_at": 123}
        )


# ---------------------------------------------------------------------------
# Immutability
# ---------------------------------------------------------------------------


def test_result_is_frozen() -> None:
    result = RuntimeResult(status=ResultStatus.SUCCESS, trace_id="t", created_at=TS)
    with pytest.raises(FrozenInstanceError):
        result.trace_id = "other"  # type: ignore[misc]


def test_metadata_is_read_only() -> None:
    result = RuntimeResult(
        status=ResultStatus.SUCCESS, trace_id="t", created_at=TS, metadata={"a": "b"}
    )
    with pytest.raises(TypeError):
        result.metadata["a"] = "c"  # type: ignore[index]


# ---------------------------------------------------------------------------
# The envelope is infrastructural, not decisive
# ---------------------------------------------------------------------------

ALLOWED_PUBLIC_METHODS = {"to_dict", "from_dict"}

FORBIDDEN_METHOD_NAMES = {
    "evaluate",
    "decide",
    "verify",
    "enforce",
    "score",
    "judge",
    "escalate",
    "testify",
    "is_allowed",
    "allow",
    "deny",
}


@pytest.mark.parametrize("cls", [RuntimeResult, RuntimeErrorDetail])
def test_no_forbidden_behavior_methods(cls: type) -> None:
    """Neither envelope object exposes decision/enforcement behaviour."""
    public_callables = {
        name
        for name in dir(cls)
        if not name.startswith("_") and callable(getattr(cls, name))
    }
    assert public_callables <= ALLOWED_PUBLIC_METHODS
    assert public_callables.isdisjoint(FORBIDDEN_METHOD_NAMES)
