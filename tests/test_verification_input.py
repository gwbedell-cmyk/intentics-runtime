"""Tests for the RFC-0004 VerificationInput object model (Sprint 72).

VerificationInput aggregates the two arguments of ``verify(NAct, LegitimacyContext)``
into one immutable, represent-only supplied input. Per the CTO Option-A ruling it
carries exactly the ``nact`` and the ``legitimacy_context`` (the constitution is
resolved from the context by the future Verifier, not supplied separately). It performs
no verification: these tests pin its local structural invariants, its representational
fidelity for inconsistent inputs, and the absence of any premature verification.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

import intentics.runtime._internal.verification_input as module
from intentics.runtime import (
    Constitution,
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalRequest,
    LegitimacyContext,
    NAct,
    NActAuthorityDemand,
    NActConstitutionReference,
    NActSignature,
    VerificationInput,
)

_ID = "na1:poql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq"
_ISSUER = "ik1:xbfskyupqahdnesycgvcjkxsrspye4zt2lpzsb3cwxb2q3x7psnq"
_CHASH = "bciqoxgtwkdgvgk3bzkp6ydhyfesmpottsc74rghc2rn4az4wpomjzri"
_NONCE = "AAECAwQFBgcICQoLDA0ODw"
_CREATED = "2026-07-11T00:00:00Z"
_EXPIRES = "2026-07-12T00:00:00Z"
_TIME = "2026-07-12T00:00:00Z"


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
        "issuer": _ISSUER,
        "constitution_reference": NActConstitutionReference(hash=_CHASH, version="1"),
        "authority_demand": NActAuthorityDemand(),
        "action_specification": _request(),
        "nonce": _NONCE,
        "creation_time": _CREATED,
        "expiration_time": _EXPIRES,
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


def _input(**over: object) -> VerificationInput:
    kwargs: dict[str, object] = {"nact": _nact(), "legitimacy_context": _context()}
    kwargs.update(over)
    return VerificationInput(**kwargs)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Minimum valid input
# ---------------------------------------------------------------------------


def test_minimum_valid_input() -> None:
    nact, context = _nact(), _context()
    vi = VerificationInput(nact=nact, legitimacy_context=context)
    assert vi.nact is nact
    assert vi.legitimacy_context is context


def test_to_dict_shape() -> None:
    vi = _input()
    dumped = vi.to_dict()
    assert set(dumped) == {"nact", "legitimacy_context"}
    assert dumped["nact"] == vi.nact.to_dict()
    assert dumped["legitimacy_context"] == vi.legitimacy_context.to_dict()


def test_input_is_immutable() -> None:
    vi = _input()
    with pytest.raises(dataclasses.FrozenInstanceError):
        vi.nact = _nact()  # type: ignore[misc]


def test_equal_inputs_are_equal() -> None:
    assert VerificationInput(
        nact=_nact(), legitimacy_context=_context()
    ) == VerificationInput(nact=_nact(), legitimacy_context=_context())


def test_serialization_is_deterministic_and_jsonable() -> None:
    vi = _input()
    assert vi.to_dict() == vi.to_dict()
    assert json.loads(json.dumps(vi.to_dict()))["nact"]["id"] == _ID


def test_no_derived_status_or_verdict_surface() -> None:
    vi = _input()
    for forbidden in (
        "valid",
        "determination",
        "verdict",
        "legitimate",
        "status",
        "constitution",
        "trusted",
    ):
        assert not hasattr(vi, forbidden)
        assert forbidden not in vi.to_dict()


def test_construction_does_not_recompute_or_mutate_the_nact() -> None:
    nact = _nact()
    before = nact.to_dict()
    vi = VerificationInput(nact=nact, legitimacy_context=_context())
    assert vi.nact.id == _ID  # supplied id preserved verbatim, never re-derived
    assert nact.to_dict() == before


# ---------------------------------------------------------------------------
# Representational fidelity (cross-object checks deferred to the Verifier)
# ---------------------------------------------------------------------------


def test_nact_constitution_reference_absent_from_context_is_representable() -> None:
    # The NAct references a constitution the context does not carry: still valid input.
    vi = _input(legitimacy_context=_context(trusted_constitutions={}))
    assert vi.nact.constitution_reference.hash == _CHASH
    assert dict(vi.legitimacy_context.trusted_constitutions) == {}


def test_arbitrary_mismatched_nact_id_is_representable() -> None:
    other = "na1:" + "a" * 52
    vi = _input(nact=_nact(id=other))
    assert vi.nact.id == other  # no id re-derivation, no rejection


def test_mismatched_issuer_key_is_representable() -> None:
    # issuer does not match signature.public_key; the Verifier decides, not this input.
    vi = _input(
        nact=_nact(
            signature=NActSignature(alg="Ed25519", public_key="Zm9v", value="c2ln")
        )
    )
    assert vi.nact.issuer == _ISSUER
    assert vi.nact.signature.public_key == "Zm9v"


def test_empty_legitimacy_context_is_representable() -> None:
    vi = _input(
        legitimacy_context=_context(trusted_constitutions={}, issuer_keyring={})
    )
    assert dict(vi.legitimacy_context.issuer_keyring) == {}


# ---------------------------------------------------------------------------
# Invalid local structure
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad", [None, {}, "nact", 123, _request()])
def test_wrong_nact_type_rejected(bad: object) -> None:
    with pytest.raises(TypeError):
        VerificationInput(nact=bad, legitimacy_context=_context())  # type: ignore[arg-type]


@pytest.mark.parametrize("bad", [None, {}, "ctx", 123])
def test_wrong_legitimacy_context_type_rejected(bad: object) -> None:
    with pytest.raises(TypeError):
        VerificationInput(nact=_nact(), legitimacy_context=bad)  # type: ignore[arg-type]


def test_lookalike_constitution_as_context_rejected() -> None:
    # A Constitution is not a LegitimacyContext, even though both are domain objects.
    with pytest.raises(TypeError):
        VerificationInput(
            nact=_nact(),
            legitimacy_context=Constitution(identifier="c", version="1"),  # type: ignore[arg-type]
        )


def test_lookalike_context_as_nact_rejected() -> None:
    with pytest.raises(TypeError):
        VerificationInput(nact=_context(), legitimacy_context=_context())  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Existing type reuse
# ---------------------------------------------------------------------------


def test_exact_public_types_accepted_and_preserved_by_type() -> None:
    vi = _input()
    assert isinstance(vi.nact, NAct)
    assert isinstance(vi.legitimacy_context, LegitimacyContext)


def test_domain_objects_are_not_flattened() -> None:
    # The fields remain typed domain objects, not dicts.
    vi = _input()
    assert not isinstance(vi.nact, dict)
    assert not isinstance(vi.legitimacy_context, dict)


# ---------------------------------------------------------------------------
# No premature verification
# ---------------------------------------------------------------------------


def test_module_performs_no_verification_or_evaluation() -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
    for forbidden in (
        "NActIdentifierDeriver",
        "IssuerKeyIdentifierDeriver",
        "ConstitutionContentAddresser",
        "ConstitutionRuleBinder",
        "ConstitutionPredicateEvaluator",
        "hashlib",
        "sha256",
        "def verify",
        "def evaluate",
        "def resolve",
    ):
        assert forbidden not in source


def test_input_exposes_no_verification_surface() -> None:
    vi = _input()
    for forbidden in (
        "verify",
        "evaluate",
        "resolve",
        "adjudicate",
        "determination",
        "score",
        "mu",
        "xi",
    ):
        assert not hasattr(vi, forbidden)


# ---------------------------------------------------------------------------
# Security boundaries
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


def test_module_does_not_import_future_verifier_components() -> None:
    # The docstring legitimately cites the RFC-0004 signature (`-> VerificationResult`);
    # what must be absent is any *import* of the future Verifier / VerificationResult.
    source = Path(module.__file__).read_text(encoding="utf-8")
    import_lines = [
        line
        for line in source.splitlines()
        if line.startswith(("import ", "from ")) or " import " in line
    ]
    for forbidden in (
        "VerificationResult",
        "Verifier",
        "verifier",
        "verification_result",
    ):
        assert not any(forbidden in line for line in import_lines)
