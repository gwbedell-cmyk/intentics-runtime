"""Tests for the RFC-0001 NAct object model.

Everything is imported through the public Runtime API, exactly as an application
would; a few boundary tests inspect the private module to prove what it does *not*
contain. Per the CTO Option-A ruling the model is representational only: it validates
field-local structure but derives no identity, verifies no signature, and resolves
nothing.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalRequest,
    NAct,
    NActAuthorityDemand,
    NActConstitutionReference,
    NActReference,
    NActSignature,
)

# Valid, concrete fixture values (structurally correct; NOT derived from content).
_ID = "na1:poql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq"
_ISSUER = "ik1:xbfskyupqahdnesycgvcjkxsrspye4zt2lpzsb3cwxb2q3x7psnq"
_CHASH = "bciqoxgtwkdgvgk3bzkp6ydhyfesmpottsc74rghc2rn4az4wpomjzri"
_NONCE = "AAECAwQFBgcICQoLDA0ODw"
_CREATED = "2026-07-11T00:00:00Z"
_EXPIRES = "2026-07-12T00:00:00Z"


def _request() -> ConstitutionalRequest:
    return ConstitutionalRequest(
        identifier="req-1",
        actor=ConstitutionalActor(identifier="alice"),
        action=ConstitutionalAction(identifier="open-account"),
        context=ConstitutionalContext(identifier="ctx"),
    )


def _sig() -> NActSignature:
    return NActSignature(alg="Ed25519", public_key="cHVia2V5", value="c2ln")


def _cref() -> NActConstitutionReference:
    return NActConstitutionReference(hash=_CHASH, version="1")


def _minimal(**over: object) -> NAct:
    kwargs: dict[str, object] = {
        "id": _ID,
        "version": "1",
        "issuer": _ISSUER,
        "constitution_reference": _cref(),
        "authority_demand": NActAuthorityDemand(),
        "action_specification": _request(),
        "nonce": _NONCE,
        "creation_time": _CREATED,
        "expiration_time": _EXPIRES,
        "signature": _sig(),
        "compiler_version": "compiler/1",
    }
    kwargs.update(over)
    return NAct(**kwargs)  # type: ignore[arg-type]


def _full() -> NAct:
    return _minimal(
        authority_demand=NActAuthorityDemand(
            constraint_identifiers=("c1", "c2"), boundary_identifiers=("b1",)
        ),
        testimony_reference=[
            NActReference(hash="th1", type="kyc"),
            NActReference(hash="th2", type="kyc"),
        ],
        evidence_reference=[NActReference(hash="eh1", type="doc")],
    )


# ---------------------------------------------------------------------------
# Valid construction
# ---------------------------------------------------------------------------


def test_minimal_construction_preserves_fields() -> None:
    nact = _minimal()
    assert nact.id == _ID
    assert nact.version == "1"
    assert nact.issuer == _ISSUER
    assert nact.constitution_reference == _cref()
    assert nact.authority_demand == NActAuthorityDemand()
    assert nact.action_specification == _request()
    assert nact.nonce == _NONCE
    assert nact.creation_time == _CREATED
    assert nact.expiration_time == _EXPIRES
    assert nact.signature == _sig()
    assert nact.compiler_version == "compiler/1"
    assert nact.testimony_reference == ()
    assert nact.evidence_reference == ()


def test_full_construction_preserves_all_fields() -> None:
    nact = _full()
    assert nact.authority_demand.constraint_identifiers == ("c1", "c2")
    assert nact.authority_demand.boundary_identifiers == ("b1",)
    assert [r.hash for r in nact.testimony_reference] == ["th1", "th2"]
    assert [r.type for r in nact.evidence_reference] == ["doc"]


def test_to_dict_shape() -> None:
    data = _minimal().to_dict()
    assert set(data) == {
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
        "signature",
        "compiler_version",
    }
    assert data["constitution_reference"] == {"hash": _CHASH, "version": "1"}
    assert data["signature"] == {
        "alg": "Ed25519",
        "public_key": "cHVia2V5",
        "value": "c2ln",
    }
    assert data["authority_demand"] == {
        "constraint_identifiers": [],
        "boundary_identifiers": [],
    }
    assert data["action_specification"] == _request().to_dict()


def test_embedded_action_specification_is_the_request() -> None:
    nact = _minimal()
    assert isinstance(nact.action_specification, ConstitutionalRequest)
    assert nact.action_specification.identifier == "req-1"


def test_reference_collections_are_immutable_tuples_in_order() -> None:
    nact = _full()
    assert isinstance(nact.testimony_reference, tuple)
    assert isinstance(nact.evidence_reference, tuple)
    assert [r.hash for r in nact.testimony_reference] == ["th1", "th2"]


def test_authority_demand_preserves_order_and_duplicates() -> None:
    demand = NActAuthorityDemand(
        constraint_identifiers=("dup", "a", "dup"), boundary_identifiers=()
    )
    # No dedup, no sort, no merge.
    assert demand.constraint_identifiers == ("dup", "a", "dup")


def test_deterministic_equality() -> None:
    assert _minimal() == _minimal()
    assert _minimal() != _minimal(version="2")


def test_is_immutable() -> None:
    nact = _minimal()
    with pytest.raises(FrozenInstanceError):
        nact.version = "2"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Identity: structural validation only (no derivation/verification)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad_id",
    [
        "poql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq",  # no na1: prefix
        "ik1:poql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq",  # wrong prefix
        "na1:POQL4CPVVS4GBPUOZ7RYOHXEQMX5NFEUNFHAHBSIFUKOHDC3JSYQ",  # uppercase
        "na1:abc",  # decodes to too few bytes
        "na1:poql4cpv=s4g",  # padding / bad char
        "na1:",  # empty payload
    ],
)
def test_id_rejects_malformed_na1(bad_id: str) -> None:
    with pytest.raises(ValueError):
        _minimal(id=bad_id)


@pytest.mark.parametrize(
    "bad_issuer",
    [
        "na1:xbfskyupqahdnesycgvcjkxsrspye4zt2lpzsb3cwxb2q3x7psnq",  # wrong prefix
        "ik1:XBFSKYUP",  # uppercase + too short
        "ik1:",  # empty payload
        "notanissuer",  # no prefix
    ],
)
def test_issuer_rejects_malformed_ik1(bad_issuer: str) -> None:
    with pytest.raises(ValueError):
        _minimal(issuer=bad_issuer)


@pytest.mark.parametrize(
    "bad_hash",
    [
        "poql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq",  # no 'b' prefix
        "bpoql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq",  # raw digest
        "bCIQOXGTWKDGVGK3",  # uppercase
    ],
)
def test_constitution_reference_hash_rejects_non_multihash(bad_hash: str) -> None:
    with pytest.raises(ValueError):
        NActConstitutionReference(hash=bad_hash, version="1")


def test_structural_validity_does_not_imply_derivational_correctness() -> None:
    # The id/issuer/constitution-hash are structurally valid but are NOT the content
    # hashes of this NAct; the signature is bogus; the referenced Constitution does not
    # exist. Construction accepts all of it - derivation and verification are the
    # Verifier's job, not this model's.
    nact = _minimal(
        signature=NActSignature(alg="Ed25519", public_key="Zm9v", value="YmFy"),
    )
    assert nact.id == _ID  # accepted without recomputation
    assert nact.signature.value == "YmFy"  # accepted without cryptographic checking


def test_construction_does_not_import_canonicalizer_or_hash() -> None:
    import intentics.runtime._internal.nact as module

    # No hashing and no JCS canonicalization happen when building an NAct.
    for forbidden in (
        "hashlib",
        "ConstitutionCanonicalizer",
        "ConstitutionContentAddresser",
        "ConstitutionPackageCanonicalizer",
    ):
        assert forbidden not in vars(module)


# ---------------------------------------------------------------------------
# Invalid construction
# ---------------------------------------------------------------------------


def test_missing_required_field_raises() -> None:
    kwargs = {
        "id": _ID,
        "version": "1",
        "issuer": _ISSUER,
        "constitution_reference": _cref(),
        "authority_demand": NActAuthorityDemand(),
        "action_specification": _request(),
        "nonce": _NONCE,
        "creation_time": _CREATED,
        "expiration_time": _EXPIRES,
        "signature": _sig(),
        # compiler_version omitted
    }
    with pytest.raises(TypeError):
        NAct(**kwargs)  # type: ignore[arg-type]


def test_unknown_field_rejected() -> None:
    with pytest.raises(TypeError):
        _minimal(unexpected="x")


@pytest.mark.parametrize("empty", ["", 0, None])
def test_empty_or_nonstring_version_rejected(empty: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        _minimal(version=empty)


@pytest.mark.parametrize(
    "bad_nonce",
    ["AAEC", "AAECAwQFBgcICQoLDA0OD", "not+base64url/", "AAECAwQFBgcICQoLDA0ODw=="],
)
def test_nonce_must_decode_to_16_bytes_base64url(bad_nonce: str) -> None:
    with pytest.raises(ValueError):
        _minimal(nonce=bad_nonce)


@pytest.mark.parametrize(
    "bad_time",
    [
        "2026-07-11T00:00:00",  # timezone-less
        "2026-07-11T00:00:00+05:00",  # non-Z offset
        "2026-07-11",  # date only
        "not-a-time",
    ],
)
def test_malformed_timestamps_rejected(bad_time: str) -> None:
    with pytest.raises(ValueError):
        _minimal(creation_time=bad_time)


def test_creation_must_be_strictly_before_expiration() -> None:
    with pytest.raises(ValueError):
        _minimal(creation_time=_EXPIRES, expiration_time=_EXPIRES)
    with pytest.raises(ValueError):
        _minimal(creation_time=_EXPIRES, expiration_time=_CREATED)


@pytest.mark.parametrize(
    "field,value",
    [
        ("constitution_reference", object()),
        ("authority_demand", object()),
        ("action_specification", object()),
        ("signature", object()),
    ],
)
def test_wrong_value_object_type_rejected(field: str, value: object) -> None:
    with pytest.raises(TypeError):
        _minimal(**{field: value})


def test_reference_value_objects_require_non_empty_strings() -> None:
    with pytest.raises((TypeError, ValueError)):
        NActReference(hash="", type="kyc")
    with pytest.raises((TypeError, ValueError)):
        NActSignature(alg="Ed25519", public_key="", value="v")


# ---------------------------------------------------------------------------
# Architectural boundaries
# ---------------------------------------------------------------------------


def test_nact_exposes_no_evaluation_or_decision_surface() -> None:
    nact = _minimal()
    for forbidden in (
        "evaluate",
        "verify",
        "verdict",
        "score",
        "resolve",
        "legitimacy",
        "mu",
        "xi",
        "sign",
        "canonicalize",
        "address",
    ):
        assert not hasattr(nact, forbidden)


def test_module_imports_no_verifier_evaluator_resolver_or_io() -> None:
    import intentics.runtime._internal.nact as module

    for forbidden in (
        "CRLRuleSetEvaluator",
        "EvaluationInputProjector",
        "DirectAuthorityResolver",
        "DirectTrustPolicyEvaluator",
        "DirectAttestationValidator",
        "datetime_now",
        "socket",
        "urllib",
        "requests",
    ):
        assert forbidden not in vars(module)


def test_reference_to_nonexistent_constitution_is_accepted() -> None:
    # A well-formed constitution reference does not imply the Constitution exists,
    # matches the hash, or is valid - resolution is a later concern.
    nact = _minimal(
        constitution_reference=NActConstitutionReference(hash=_CHASH, version="999")
    )
    assert nact.constitution_reference.version == "999"
