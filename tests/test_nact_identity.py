"""Tests for RFC-0001 NAct canonical identity and issuer-key binding.

The vectors below are **repository-owned implementation vectors under the current CTO
interpretation** - RFC-0001 publishes no D-3/D-4 conformance vectors. They are computed
once and locked; a change to them is a change to every derived identifier.
"""

from __future__ import annotations

import hashlib

import pytest

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalRequest,
    IssuerKeyIdentifierDeriver,
    IssuerKeyIdentifierMatch,
    NAct,
    NActAuthorityDemand,
    NActConstitutionReference,
    NActIdentifierDeriver,
    NActIdentifierMatch,
    NActIdentityError,
    NActSignature,
)

_CHASH = "bciqoxgtwkdgvgk3bzkp6ydhyfesmpottsc74rghc2rn4az4wpomjzri"
_ARBITRARY_ID = "na1:poql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq"

# --- Locked NAct na1: vector (for the minimal NAct below) ---
_NA1_PREIMAGE = (
    b'{"action_specification":{"action":{"description":"","identifier":'
    b'"open-account","parameters":{}},"actor":{"attributes":{},"identifier":'
    b'"alice","roles":[]},"boundaries":[],"constraints":[],"context":'
    b'{"attributes":{},"identifier":"ctx"},"identifier":"req-1","metadata":{}},'
    b'"authority_demand":{"boundary_identifiers":[],"constraint_identifiers":[]},'
    b'"compiler_version":"compiler/1","constitution_reference":'
    b'{"hash":"bciqoxgtwkdgvgk3bzkp6ydhyfesmpottsc74rghc2rn4az4wpomjzri",'
    b'"version":"1"},"creation_time":"2026-07-11T00:00:00Z","evidence_reference":'
    b'[],"expiration_time":"2026-07-12T00:00:00Z","issuer":'
    b'"ik1:xbfskyupqahdnesycgvcjkxsrspye4zt2lpzsb3cwxb2q3x7psnq","nonce":'
    b'"AAECAwQFBgcICQoLDA0ODw","testimony_reference":[],"version":"1"}'
)
_NA1_SHA256 = "6cf3fe0ca0b39c22194f1d163400f3bd54b01219dfb5517fc68d8f19799737aa"
_NA1_BASE32 = "ntz74dfawoocegkpduldiahtxvklaeqz362vc76grwhrs6mxg6va"
_NA1_DERIVED = "na1:ntz74dfawoocegkpduldiahtxvklaeqz362vc76grwhrs6mxg6va"

# --- Locked ik1: vector: public_key "cHVia2V5" == base64url(b"pubkey") ---
_IK1_PUBLIC_KEY = "cHVia2V5"
_IK1_SHA256 = "b84b25628f800e36925811aa24aaf28c9f827333d2df990762b5c3a86eff7c9b"
_IK1_BASE32 = "xbfskyupqahdnesycgvcjkxsrspye4zt2lpzsb3cwxb2q3x7psnq"
_IK1_DERIVED = "ik1:xbfskyupqahdnesycgvcjkxsrspye4zt2lpzsb3cwxb2q3x7psnq"


def _request() -> ConstitutionalRequest:
    return ConstitutionalRequest(
        identifier="req-1",
        actor=ConstitutionalActor(identifier="alice"),
        action=ConstitutionalAction(identifier="open-account"),
        context=ConstitutionalContext(identifier="ctx"),
    )


def _sig(public_key: str = _IK1_PUBLIC_KEY, value: str = "c2ln") -> NActSignature:
    return NActSignature(alg="Ed25519", public_key=public_key, value=value)


def _nact(**over: object) -> NAct:
    kwargs: dict[str, object] = {
        "id": _ARBITRARY_ID,
        "version": "1",
        "issuer": _IK1_DERIVED,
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
# NAct na1: derivation
# ---------------------------------------------------------------------------


def test_identity_projection_excludes_id_and_signature() -> None:
    projection = NActIdentifierDeriver().identity_projection(_nact())
    assert "id" not in projection
    assert "signature" not in projection
    assert set(projection) == {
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


def test_canonical_preimage_exact_bytes() -> None:
    assert NActIdentifierDeriver().canonical_preimage(_nact()) == _NA1_PREIMAGE


def test_na1_digest_and_payload_and_identifier() -> None:
    deriver = NActIdentifierDeriver()
    preimage = deriver.canonical_preimage(_nact())
    assert hashlib.sha256(preimage).hexdigest() == _NA1_SHA256
    assert deriver.derive(_nact()) == _NA1_DERIVED
    assert _NA1_DERIVED == "na1:" + _NA1_BASE32


def test_na1_derivation_is_deterministic() -> None:
    deriver = NActIdentifierDeriver()
    assert deriver.derive(_nact()) == deriver.derive(_nact())


def test_id_and_signature_do_not_change_derived_identity() -> None:
    # Excluded fields: changing the supplied id or signature must not change na1:.
    deriver = NActIdentifierDeriver()
    changed = _nact(id=_NA1_DERIVED, signature=_sig(public_key="Zm9v", value="ZGlmZg"))
    assert deriver.derive(changed) == _NA1_DERIVED


def test_material_change_changes_derived_identity() -> None:
    deriver = NActIdentifierDeriver()
    other = _nact(nonce="________________________AAAA"[:22])
    assert deriver.derive(other) != _NA1_DERIVED


def test_input_is_not_mutated() -> None:
    nact = _nact()
    before = nact.to_dict()
    NActIdentifierDeriver().derive(nact)
    assert nact.to_dict() == before


def test_matches_true_when_supplied_id_equals_derived() -> None:
    result = NActIdentifierDeriver().matches(_nact(id=_NA1_DERIVED))
    assert isinstance(result, NActIdentifierMatch)
    assert result.matches is True
    assert result.supplied == _NA1_DERIVED == result.derived


def test_matches_false_when_supplied_id_differs() -> None:
    result = NActIdentifierDeriver().matches(_nact(id=_ARBITRARY_ID))
    assert result.matches is False
    assert result.supplied == _ARBITRARY_ID
    assert result.derived == _NA1_DERIVED


def test_derive_rejects_non_nact() -> None:
    with pytest.raises(NActIdentityError) as exc:
        NActIdentifierDeriver().derive(object())  # type: ignore[arg-type]
    assert exc.value.code == "invalid_nact"


# ---------------------------------------------------------------------------
# na1: validation
# ---------------------------------------------------------------------------


def test_valid_na1_accepted() -> None:
    assert NActIdentifierDeriver().validate_identifier(_NA1_DERIVED) == _NA1_DERIVED


@pytest.mark.parametrize(
    "bad",
    [
        _NA1_DERIVED.upper(),  # uppercase
        _NA1_DERIVED + "===",  # padding
        "b" + _NA1_BASE32,  # multibase b, wrong prefix
        "na1:6cf3fe0ca0b39c22194f1d163400f3bd",  # hexadecimal-ish / wrong length
        "nax:" + _NA1_BASE32,  # malformed prefix
        "na1:" + _NA1_BASE32 + "aa",  # wrong payload length
        "na1: " + _NA1_BASE32,  # whitespace
        "na1:189",  # invalid alphabet (0/1/8/9)
    ],
)
def test_invalid_na1_rejected(bad: str) -> None:
    with pytest.raises(NActIdentityError) as exc:
        NActIdentifierDeriver().validate_identifier(bad)
    assert exc.value.code == "invalid_nact_identifier"


# ---------------------------------------------------------------------------
# ik1: derivation
# ---------------------------------------------------------------------------


def test_ik1_digest_and_payload_and_identifier() -> None:
    deriver = IssuerKeyIdentifierDeriver()
    raw = b"pubkey"  # base64url("cHVia2V5")
    assert hashlib.sha256(raw).hexdigest() == _IK1_SHA256
    assert deriver.derive(_IK1_PUBLIC_KEY) == _IK1_DERIVED
    assert _IK1_DERIVED == "ik1:" + _IK1_BASE32


def test_ik1_derivation_is_deterministic() -> None:
    deriver = IssuerKeyIdentifierDeriver()
    assert deriver.derive(_IK1_PUBLIC_KEY) == deriver.derive(_IK1_PUBLIC_KEY)


def test_different_key_material_derives_different_identifier() -> None:
    deriver = IssuerKeyIdentifierDeriver()
    assert deriver.derive("Zm9v") != _IK1_DERIVED


def test_ik1_matches_true_for_consistent_issuer_and_key() -> None:
    result = IssuerKeyIdentifierDeriver().matches_nact(_nact())
    assert isinstance(result, IssuerKeyIdentifierMatch)
    assert result.matches is True
    assert result.derived == _IK1_DERIVED


def test_ik1_matches_false_for_inconsistent_issuer() -> None:
    other_issuer = "ik1:" + "a" * 52
    result = IssuerKeyIdentifierDeriver().matches(other_issuer, _IK1_PUBLIC_KEY)
    assert result.matches is False
    assert result.derived == _IK1_DERIVED


def test_invalid_issuer_key_material_rejected() -> None:
    for bad in ["not base64url!!", "", "AAAA=="]:
        with pytest.raises(NActIdentityError) as exc:
            IssuerKeyIdentifierDeriver().derive(bad)
        assert exc.value.code == "invalid_issuer_key_material"


def test_no_private_key_or_signing_surface() -> None:
    deriver = IssuerKeyIdentifierDeriver()
    for forbidden in ("sign", "private_key", "verify", "signature", "keypair"):
        assert not hasattr(deriver, forbidden)


# ---------------------------------------------------------------------------
# ik1: validation
# ---------------------------------------------------------------------------


def test_valid_ik1_accepted() -> None:
    deriver = IssuerKeyIdentifierDeriver()
    assert deriver.validate_identifier(_IK1_DERIVED) == _IK1_DERIVED


@pytest.mark.parametrize(
    "bad",
    [
        _IK1_DERIVED.upper(),
        _IK1_DERIVED + "==",
        "b" + _IK1_BASE32,
        "ikx:" + _IK1_BASE32,
        "ik1:" + _IK1_BASE32 + "aa",
        "ik1: " + _IK1_BASE32,
        "ik1:189",
    ],
)
def test_invalid_ik1_rejected(bad: str) -> None:
    with pytest.raises(NActIdentityError) as exc:
        IssuerKeyIdentifierDeriver().validate_identifier(bad)
    assert exc.value.code == "invalid_issuer_key_identifier"


# ---------------------------------------------------------------------------
# Canonicalization separation and architectural boundaries
# ---------------------------------------------------------------------------


def test_identity_reuses_shared_jcs_not_intentics_canonical_json() -> None:
    import intentics.runtime._internal.nact_identity as module

    # The shared RFC 8785 foundation is reused; no reimplemented serializer and no
    # intentics-canonical-json/1 usage.
    assert "canonicalize_jcs" in vars(module)
    assert "_serialize" not in vars(module)
    for forbidden in (
        "ConstitutionPackageCanonicalizer",
        "EvaluationRecordCanonicalizer",
    ):
        assert forbidden not in vars(module)


def test_constitution_address_remains_distinct_multibase_multihash() -> None:
    # Sprint 66 Constitution addressing is unchanged and distinct from na1:/ik1:.
    from intentics.runtime import Constitution, ConstitutionContentAddresser

    address = (
        ConstitutionContentAddresser()
        .address(Constitution(identifier="c", version="1"))
        .address
    )
    assert address.startswith("b")
    assert not address.startswith("na1:")


def test_module_imports_no_verifier_trust_or_resolver() -> None:
    import intentics.runtime._internal.nact_identity as module

    for forbidden in (
        "CRLRuleSetEvaluator",
        "DirectAuthorityResolver",
        "DirectTrustPolicyEvaluator",
        "EvaluationInputProjector",
        "socket",
        "urllib",
        "requests",
    ):
        assert forbidden not in vars(module)
