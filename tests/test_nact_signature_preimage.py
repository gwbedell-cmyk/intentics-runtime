"""Tests for the RFC-0001 §4.3 NAct signature preimage (Sprint 74c-1).

``NActSignaturePreimageDeriver`` builds the bytes an NAct's ``signature.value`` is
verified over: the RFC 8785 JCS canonical serialization of all fields **except
``signature``** (which includes ``id`` and ``nonce``). It is distinct from the id
preimage (``NActIdentifierDeriver``), which additionally excludes ``id``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import intentics.runtime._internal.nact_signature_preimage as module
from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalRequest,
    NAct,
    NActAuthorityDemand,
    NActConstitutionReference,
    NActIdentifierDeriver,
    NActSignature,
    NActSignaturePreimageDeriver,
    NActSignaturePreimageError,
)
from intentics.runtime._internal.jcs import canonicalize_jcs

_CHASH = "bciqoxgtwkdgvgk3bzkp6ydhyfesmpottsc74rghc2rn4az4wpomjzri"
_ID = "na1:poql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq"
_IK1 = "ik1:xbfskyupqahdnesycgvcjkxsrspye4zt2lpzsb3cwxb2q3x7psnq"

_DERIVER = NActSignaturePreimageDeriver()


def _request() -> ConstitutionalRequest:
    return ConstitutionalRequest(
        identifier="req-1",
        actor=ConstitutionalActor(identifier="alice"),
        action=ConstitutionalAction(identifier="open-account"),
        context=ConstitutionalContext(identifier="ctx"),
    )


def _sig(value: str = "c2ln") -> NActSignature:
    return NActSignature(alg="Ed25519", public_key="cHVia2V5", value=value)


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
        "signature": _sig(),
        "compiler_version": "compiler/1",
    }
    kwargs.update(over)
    return NAct(**kwargs)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Projection shape
# ---------------------------------------------------------------------------


def test_signature_projection_excludes_only_signature() -> None:
    projection = _DERIVER.signature_projection(_nact())
    assert "signature" not in projection
    assert "id" in projection  # unlike the id preimage
    assert "nonce" in projection
    assert set(projection) == {
        "id",
        "version",
        "issuer",
        "constitution_reference",
        "testimony_reference",
        "evidence_reference",
        "authority_demand",
        "action_specification",
        "nonce",
        "creation_time",
        "expiration_time",
        "compiler_version",
    }


# ---------------------------------------------------------------------------
# Preimage bytes
# ---------------------------------------------------------------------------


def test_preimage_is_jcs_of_fields_minus_signature() -> None:
    nact = _nact()
    expected_source = {k: v for k, v in nact.to_dict().items() if k != "signature"}
    assert _DERIVER.preimage(nact) == canonicalize_jcs(expected_source)


def test_preimage_includes_the_id() -> None:
    assert b'"id":' in _DERIVER.preimage(_nact())


def test_preimage_is_deterministic() -> None:
    assert _DERIVER.preimage(_nact()) == _DERIVER.preimage(_nact())


def test_signature_preimage_differs_from_id_preimage() -> None:
    # The id preimage excludes id; the signature preimage includes it, so they differ.
    nact = _nact()
    assert _DERIVER.preimage(nact) != NActIdentifierDeriver().canonical_preimage(nact)


def test_changing_signature_value_does_not_change_preimage() -> None:
    # signature is excluded from the preimage.
    a = _DERIVER.preimage(_nact(signature=_sig(value="c2ln")))
    b = _DERIVER.preimage(_nact(signature=_sig(value="b3RoZXI")))
    assert a == b


def test_changing_id_changes_the_signature_preimage() -> None:
    # id is included in the signature preimage (unlike the id preimage).
    other_id = "na1:aaql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq"
    assert _DERIVER.preimage(_nact()) != _DERIVER.preimage(_nact(id=other_id))


def test_changing_nonce_changes_the_preimage() -> None:
    assert _DERIVER.preimage(_nact()) != _DERIVER.preimage(
        _nact(nonce="EBESExQVFhcYGRobHB0eHw")
    )


def test_preimage_does_not_mutate_the_nact() -> None:
    nact = _nact()
    before = nact.to_dict()
    _DERIVER.preimage(nact)
    assert nact.to_dict() == before


# ---------------------------------------------------------------------------
# Fail-closed input validation
# ---------------------------------------------------------------------------


def test_wrong_type_is_rejected() -> None:
    with pytest.raises(NActSignaturePreimageError) as exc:
        _DERIVER.preimage("not a nact")  # type: ignore[arg-type]
    assert exc.value.code == "invalid_nact"


def test_deriver_is_stateless() -> None:
    with pytest.raises(AttributeError):
        _DERIVER.x = 1  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Security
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
