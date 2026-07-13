"""Tests for the NAct -> RFC-0006 evaluation-input projection (Sprint 74c-1).

``NActEvaluationInputProjector`` projects ``(NAct, LegitimacyContext)`` into a complete
RFC-0006 ``ConstitutionalEvaluationInput``: the full ``nact`` namespace (minus signature
and nonce) and the ``context`` namespace (verification_time plus testimony/evidence
presence-by-type over integrity-valid artifacts). It reads no clock and fabricates no
presence.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import intentics.runtime._internal.nact_evaluation_projection as module
from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalRequest,
    EpistemicArtifactContentAddresser,
    LegitimacyContext,
    NAct,
    NActAuthorityDemand,
    NActConstitutionReference,
    NActEvaluationInputProjector,
    NActEvaluationProjectionError,
    NActReference,
    NActSignature,
)

_CHASH = "bciqoxgtwkdgvgk3bzkp6ydhyfesmpottsc74rghc2rn4az4wpomjzri"
_ID = "na1:poql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq"
_IK1 = "ik1:xbfskyupqahdnesycgvcjkxsrspye4zt2lpzsb3cwxb2q3x7psnq"
_TIME = "2026-07-11T00:00:00Z"

_ADDR = EpistemicArtifactContentAddresser()
_PROJ = NActEvaluationInputProjector()


def _request() -> ConstitutionalRequest:
    return ConstitutionalRequest(
        identifier="req-1",
        actor=ConstitutionalActor(identifier="alice"),
        action=ConstitutionalAction(identifier="open-account"),
        context=ConstitutionalContext(identifier="ctx"),
    )


def _nact(**over: object) -> NAct:
    kwargs: dict[str, object] = {
        "id": _ID,
        "version": "1",
        "issuer": _IK1,
        "constitution_reference": NActConstitutionReference(hash=_CHASH, version="1"),
        "authority_demand": NActAuthorityDemand(),
        "action_specification": _request(),
        "nonce": "AAECAwQFBgcICQoLDA0ODw",
        "creation_time": "2026-07-11T00:00:00Z",
        "expiration_time": "2026-07-12T00:00:00Z",
        "signature": NActSignature(alg="Ed25519", public_key="cHVia2V5", value="c2ln"),
        "compiler_version": "compiler/1",
    }
    kwargs.update(over)
    return NAct(**kwargs)  # type: ignore[arg-type]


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
# nact namespace (RFC-0006 §4 / §6)
# ---------------------------------------------------------------------------


def test_nact_namespace_is_complete_minus_signature_and_nonce() -> None:
    projected = _PROJ.project(_nact(), _context())
    assert set(projected.nact) == {
        "id",
        "version",
        "issuer",
        "constitution_reference",
        "testimony_reference",
        "evidence_reference",
        "authority_demand",
        "action_specification",
        "creation_time",
        "expiration_time",
        "compiler_version",
    }
    assert "signature" not in projected.nact
    assert "nonce" not in projected.nact


def test_nact_namespace_values_are_faithful() -> None:
    projected = _PROJ.project(_nact(), _context())
    assert projected.nact["issuer"] == _IK1
    assert projected.nact["constitution_reference"]["hash"] == _CHASH
    assert projected.nact["action_specification"]["identifier"] == "req-1"


# ---------------------------------------------------------------------------
# context namespace (RFC-0006 §5) — presence-by-type
# ---------------------------------------------------------------------------


def test_context_carries_verification_time_and_empty_presence_maps() -> None:
    projected = _PROJ.project(_nact(), _context())
    assert projected.context["verification_time"] == _TIME
    assert projected.context["testimony"] == {}
    assert projected.context["evidence"] == {}


def test_integral_evidence_yields_presence_marker() -> None:
    artifact = {"kind": "kyc", "n": 1}
    address = _ADDR.address(artifact)
    nact = _nact(evidence_reference=[NActReference(hash=address, type="kyc")])
    context = _context(resolved_evidence={address: artifact})
    projected = _PROJ.project(nact, context)
    assert projected.context["evidence"] == {"kyc": True}
    assert projected.context["testimony"] == {}


def test_integral_testimony_yields_presence_marker() -> None:
    artifact = {"claim": "x"}
    address = _ADDR.address(artifact)
    nact = _nact(testimony_reference=[NActReference(hash=address, type="wit")])
    context = _context(resolved_testimony={address: artifact})
    assert _PROJ.project(nact, context).context["testimony"] == {"wit": True}


def test_absent_artifact_yields_no_marker() -> None:
    address = _ADDR.address({"a": 1})
    nact = _nact(evidence_reference=[NActReference(hash=address, type="kyc")])
    context = _context(resolved_evidence={})  # referenced but not supplied
    assert _PROJ.project(nact, context).context["evidence"] == {}


def test_tampered_artifact_yields_no_marker() -> None:
    address = _ADDR.address({"a": 1})
    nact = _nact(evidence_reference=[NActReference(hash=address, type="kyc")])
    context = _context(resolved_evidence={address: {"a": 999}})  # wrong content
    assert _PROJ.project(nact, context).context["evidence"] == {}


def test_presence_is_family_scoped() -> None:
    # An evidence reference whose artifact sits in resolved_testimony is not present:
    # the evidence family is resolved only against resolved_evidence.
    artifact = {"a": 1}
    address = _ADDR.address(artifact)
    nact = _nact(evidence_reference=[NActReference(hash=address, type="kyc")])
    context = _context(resolved_testimony={address: artifact})
    projected = _PROJ.project(nact, context)
    assert projected.context["evidence"] == {}
    assert projected.context["testimony"] == {}


def test_multiple_references_same_type_present_if_any_integral() -> None:
    good = {"a": 1}
    good_addr = _ADDR.address(good)
    bad_addr = _ADDR.address({"a": 2})
    nact = _nact(
        evidence_reference=[
            NActReference(hash=bad_addr, type="kyc"),  # not supplied
            NActReference(hash=good_addr, type="kyc"),  # integral
        ]
    )
    context = _context(resolved_evidence={good_addr: good})
    assert _PROJ.project(nact, context).context["evidence"] == {"kyc": True}


# ---------------------------------------------------------------------------
# Provenance and no-clock
# ---------------------------------------------------------------------------


def test_provenance_is_from_nact_and_context_not_a_clock() -> None:
    projected = _PROJ.project(_nact(), _context())
    assert projected.request_identifier == _ID
    assert projected.trace_id == "ctx-1"
    # created_at is the observed verification_time, never a wall clock (RFC-0004 INV-6).
    assert projected.created_at.isoformat() == "2026-07-11T00:00:00+00:00"


# ---------------------------------------------------------------------------
# Determinism, purity, fail-closed
# ---------------------------------------------------------------------------


def test_projection_is_deterministic() -> None:
    assert (
        _PROJ.project(_nact(), _context()).to_dict()
        == _PROJ.project(_nact(), _context()).to_dict()
    )


def test_projection_does_not_mutate_inputs() -> None:
    nact, context = _nact(), _context()
    before_nact, before_ctx = nact.to_dict(), context.to_dict()
    _PROJ.project(nact, context)
    assert nact.to_dict() == before_nact
    assert context.to_dict() == before_ctx


def test_wrong_nact_type_is_rejected() -> None:
    with pytest.raises(NActEvaluationProjectionError) as exc:
        _PROJ.project("nope", _context())  # type: ignore[arg-type]
    assert exc.value.code == "invalid_projection_input"


def test_wrong_context_type_is_rejected() -> None:
    with pytest.raises(NActEvaluationProjectionError):
        _PROJ.project(_nact(), "nope")  # type: ignore[arg-type]


def test_projector_is_stateless() -> None:
    with pytest.raises(AttributeError):
        _PROJ.x = 1  # type: ignore[attr-defined]


def test_module_has_no_clock_or_external_io() -> None:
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
