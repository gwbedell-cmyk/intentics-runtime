"""Tests for the RFC-0006 evaluation input projection (Sprint 12).

Everything here consumes the projection through the **public** Runtime API
(``intentics.runtime``). The tests prove that an admitted request projects into a
closed ``nact``/``context`` input, that admitted observations are included
structurally, that missing data stays missing (never inferred), that the original
request is never mutated, that invalid input fails clearly, and that the
projection evaluates and decides nothing.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalEvaluationInput,
    ConstitutionalRequest,
    EvaluationInputProjector,
)


def _construct(cls: Any, **kwargs: Any) -> Any:
    return cls(**kwargs)


def _request(identifier: str = "req-1") -> ConstitutionalRequest:
    return ConstitutionalRequest(
        identifier=identifier,
        actor=ConstitutionalActor(identifier="alice", attributes={"age": "21"}),
        action=ConstitutionalAction(identifier="deploy"),
        context=ConstitutionalContext(identifier="ctx-prod"),
        metadata={"subject_age": "21"},
    )


# ---------------------------------------------------------------------------
# Projecting a request into a closed input
# ---------------------------------------------------------------------------


def test_request_projects_into_closed_input() -> None:
    result = EvaluationInputProjector().project(_request())
    assert isinstance(result, ConstitutionalEvaluationInput)
    assert result.request_identifier == "req-1"
    # nact.action_specification is the canonical request serialization (RFC-0006 §4.1)
    assert result.to_dict()["nact"]["action_specification"] == _request().to_dict()


def test_input_has_exactly_the_two_namespaces_and_provenance() -> None:
    result = EvaluationInputProjector().project(_request())
    serialized = result.to_dict()
    assert set(serialized) == {
        "nact",
        "context",
        "request_identifier",
        "trace_id",
        "created_at",
        "metadata",
    }


def test_trace_id_defaults_to_request_identifier() -> None:
    result = EvaluationInputProjector().project(_request("req-9"))
    assert result.trace_id == "req-9"


def test_explicit_trace_created_and_metadata_are_carried() -> None:
    ts = datetime(2026, 7, 5, 12, 0, tzinfo=timezone.utc)
    result = EvaluationInputProjector().project(
        _request(),
        trace_id="trace-7",
        created_at=ts,
        metadata={"projector": "test"},
    )
    assert result.trace_id == "trace-7"
    assert result.created_at == ts
    assert result.metadata == {"projector": "test"}


def test_created_at_defaults_to_aware_now() -> None:
    result = EvaluationInputProjector().project(_request())
    assert result.created_at.tzinfo is not None


# ---------------------------------------------------------------------------
# Admitted observations (RFC-0006 §5)
# ---------------------------------------------------------------------------


def test_admitted_observations_are_included_structurally() -> None:
    result = EvaluationInputProjector().project(
        _request(),
        observations={
            "verification_time": "2026-07-05T12:00:00Z",
            "testimony": {"identity": True},
            "evidence": {"kyc": True},
        },
    )
    assert result.context["verification_time"] == "2026-07-05T12:00:00Z"
    assert result.context["testimony"] == {"identity": True}
    assert result.context["evidence"] == {"kyc": True}


def test_context_open_maps_exist_even_without_observations() -> None:
    result = EvaluationInputProjector().project(_request())
    # testimony/evidence are open maps that always exist (RFC-0006 §7.3);
    # unlisted types are missing keys within them, not a missing namespace.
    assert result.context["testimony"] == {}
    assert result.context["evidence"] == {}


# ---------------------------------------------------------------------------
# Missing data stays missing; nothing is inferred
# ---------------------------------------------------------------------------


def test_missing_verification_time_stays_missing() -> None:
    result = EvaluationInputProjector().project(_request())
    assert "verification_time" not in result.context


def test_unpopulated_nact_fields_stay_missing_not_fabricated() -> None:
    # Only action_specification is grounded; NAct-only fields have no source yet
    # and must be absent (missing), never guessed.
    result = EvaluationInputProjector().project(_request())
    assert set(result.nact) == {"action_specification"}
    for absent in ("issuer", "signature", "nonce", "authority_demand"):
        assert absent not in result.nact


def test_projection_does_not_infer_unlisted_evidence() -> None:
    result = EvaluationInputProjector().project(
        _request(), observations={"evidence": {"kyc": True}}
    )
    # aml was never admitted; it is simply absent, not fabricated as present/absent.
    assert "aml" not in result.context["evidence"]


# ---------------------------------------------------------------------------
# Closure: no mutation of the original request
# ---------------------------------------------------------------------------


def test_projection_does_not_mutate_request() -> None:
    request = _request()
    before = request.to_dict()
    EvaluationInputProjector().project(request)
    assert request.to_dict() == before


def test_input_is_immutable() -> None:
    result = EvaluationInputProjector().project(_request())
    with pytest.raises(TypeError):
        result.nact["action_specification"] = {}  # type: ignore[index]


def test_nact_is_not_aliased_to_request() -> None:
    request = _request()
    result = EvaluationInputProjector().project(request)
    # Serialized form matches the request, but the stored namespace is a frozen
    # copy (not a plain dict), so it cannot alias or mutate the request.
    assert result.to_dict()["nact"]["action_specification"] == request.to_dict()
    assert not isinstance(result.nact["action_specification"], dict)


# ---------------------------------------------------------------------------
# Structured validation failures
# ---------------------------------------------------------------------------


def test_invalid_request_input_fails_clearly() -> None:
    with pytest.raises(TypeError, match="request must be a ConstitutionalRequest"):
        EvaluationInputProjector().project("not-a-request")  # type: ignore[arg-type]


def test_unknown_observation_field_fails_clearly() -> None:
    with pytest.raises(ValueError, match="unknown field"):
        EvaluationInputProjector().project(
            _request(), observations={"issuer_keyring": {}}
        )


def test_non_true_presence_marker_fails_clearly() -> None:
    with pytest.raises(ValueError, match="presence marker"):
        EvaluationInputProjector().project(
            _request(), observations={"evidence": {"kyc": False}}
        )


def test_non_mapping_observations_section_fails_clearly() -> None:
    with pytest.raises(TypeError, match="'evidence' must be a mapping"):
        EvaluationInputProjector().project(
            _request(), observations={"evidence": ["kyc"]}
        )


def test_invalid_verification_time_fails_clearly() -> None:
    with pytest.raises(ValueError, match="verification_time must be a non-empty str"):
        EvaluationInputProjector().project(
            _request(), observations={"verification_time": ""}
        )


def test_invalid_metadata_fails_clearly() -> None:
    with pytest.raises(TypeError, match="values must be str"):
        EvaluationInputProjector().project(_request(), metadata={"k": 1})  # type: ignore[dict-item]


def test_invalid_trace_id_fails_clearly() -> None:
    with pytest.raises(ValueError, match="trace_id must be a non-empty str"):
        EvaluationInputProjector().project(_request(), trace_id="")


def test_naive_created_at_fails_clearly() -> None:
    with pytest.raises(ValueError, match="created_at must be timezone-aware"):
        EvaluationInputProjector().project(
            _request(), created_at=datetime(2026, 7, 5, 12, 0)
        )


def test_null_in_input_is_rejected() -> None:
    with pytest.raises(ValueError, match="must not be null"):
        _construct(
            ConstitutionalEvaluationInput,
            nact={"action_specification": {"x": None}},
            context={},
            request_identifier="req-1",
            trace_id="req-1",
            created_at=datetime(2026, 7, 5, tzinfo=timezone.utc),
        )


# ---------------------------------------------------------------------------
# Serialization round-trip
# ---------------------------------------------------------------------------


def test_round_trip() -> None:
    result = EvaluationInputProjector().project(
        _request(),
        observations={"evidence": {"kyc": True}},
        trace_id="trace-1",
        created_at=datetime(2026, 7, 5, 12, 0, tzinfo=timezone.utc),
    )
    assert ConstitutionalEvaluationInput.from_dict(result.to_dict()) == result


# ---------------------------------------------------------------------------
# The projection is not evaluation: it decides nothing
# ---------------------------------------------------------------------------

FORBIDDEN_METHOD_NAMES = {
    "compile",
    "evaluate",
    "verify",
    "resolve",
    "execute",
    "score",
    "judge",
    "enforce",
    "escalate",
    "allow",
    "deny",
    "grant",
    "decide",
}


def test_projector_exposes_only_projection() -> None:
    public_callables = {
        name
        for name in dir(EvaluationInputProjector)
        if not name.startswith("_")
        and callable(getattr(EvaluationInputProjector, name))
    }
    assert public_callables == {"project"}
    assert public_callables.isdisjoint(FORBIDDEN_METHOD_NAMES)


def test_input_exposes_no_evaluation_behavior() -> None:
    public_callables = {
        name
        for name in dir(ConstitutionalEvaluationInput)
        if not name.startswith("_")
        and callable(getattr(ConstitutionalEvaluationInput, name))
    }
    assert public_callables <= {"to_dict", "from_dict"}
    assert public_callables.isdisjoint(FORBIDDEN_METHOD_NAMES)


def test_input_holds_no_result() -> None:
    result = EvaluationInputProjector().project(_request())
    for attr in ("result", "decision", "granted", "outcome", "label"):
        assert not hasattr(result, attr)
