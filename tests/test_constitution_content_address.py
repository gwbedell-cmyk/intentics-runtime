"""Tests for the RFC-0003 Constitution content address.

The address is ``b`` + unpadded lowercase base32 of a SHA2-256 multihash over the RFC
8785 JCS canonical bytes (CTO ruling Q1c / Q2). The address and primitive vectors below
are authoritative fixtures - the vectors are the exact Step-2 rows ratified by the CTO
and must not be silently reconstructed. Public behavior is exercised through
``intentics.runtime``; the narrowly scoped private multihash / base32lower helpers are
verified directly against the ratified vectors.
"""

from __future__ import annotations

import base64
import hashlib

import pytest

from intentics.runtime import (
    Constitution,
    ConstitutionBoundary,
    ConstitutionCanonicalizer,
    ConstitutionConstraint,
    ConstitutionContentAddress,
    ConstitutionContentAddresser,
    ConstitutionContentAddressError,
    ConstitutionRequirement,
    ConstitutionWeight,
)
from intentics.runtime._internal.constitution_content_address import (
    _multibase_base32lower,
    _sha2_256_multihash,
)

# Authoritative address fixtures (computed once, locked).
_MIN_ADDRESS = "bciqcqj4guesyeeipon4qvwjvtklqdmgkkzwh4ags5uworp74yfjcmuq"
_FULL_ADDRESS = "bciqa4emozawuxsqknre4yvrwaaokh7zf7wai4yjdlhn2rlfknaonoga"

# The exact primitive vectors ratified in Step 2 (raw digest -> multihash -> b32lower).
_VECTOR_EMPTY = "bciqohmgeikmpyhautl57jsezn64sij5oihsgjg4tjssjlgi3pbjlqvi"
_VECTOR_INTENTICS = "bciqkjl6s5cdpn6e5p3ihoawtuo4lpuhmnenem5bx3aeavxfitpciu3q"

_BASE32_LOWER = set("abcdefghijklmnopqrstuvwxyz234567")


def _min() -> Constitution:
    return Constitution(identifier="c", version="1")


def _full() -> Constitution:
    # Must match the constitution the _FULL_ADDRESS fixture was computed from.
    return Constitution(
        identifier="org.example.access",
        version="2.0",
        constraints=[
            ConstitutionConstraint(
                identifier="c1",
                rule="role == admin",
                description="d",
                weight=ConstitutionWeight(2),
            )
        ],
        boundaries=[
            ConstitutionBoundary(
                identifier="b1", rule="scope <= team", weight=ConstitutionWeight(1, 2)
            )
        ],
        requirements=[
            ConstitutionRequirement(evidence_type="kyc", weight=ConstitutionWeight(1))
        ],
        metadata={"z": "26", "a": "1"},
    )


# ---------------------------------------------------------------------------
# Exact address fixtures
# ---------------------------------------------------------------------------


def test_minimal_constitution_exact_address() -> None:
    assert ConstitutionContentAddresser().address(_min()).address == _MIN_ADDRESS


def test_full_constitution_exact_address() -> None:
    assert ConstitutionContentAddresser().address(_full()).address == _FULL_ADDRESS


def test_primitive_vectors_match_ratified_step2_rows() -> None:
    assert (
        _multibase_base32lower(_sha2_256_multihash(hashlib.sha256(b"").digest()))
        == _VECTOR_EMPTY
    )
    assert (
        _multibase_base32lower(
            _sha2_256_multihash(hashlib.sha256(b"intentics").digest())
        )
        == _VECTOR_INTENTICS
    )


# ---------------------------------------------------------------------------
# Determinism and value semantics
# ---------------------------------------------------------------------------


def test_repeated_calls_are_identical() -> None:
    addr = ConstitutionContentAddresser()
    assert addr.address(_full()).address == addr.address(_full()).address


def test_equal_constitutions_address_identically() -> None:
    addr = ConstitutionContentAddresser()
    assert addr.address(_full()).address == addr.address(_full()).address


def test_semantically_different_constitutions_address_distinctly() -> None:
    addr = ConstitutionContentAddresser()
    other = Constitution(identifier="org.example.access", version="2.1")
    assert addr.address(_full()).address != addr.address(other).address


# ---------------------------------------------------------------------------
# Encoding shape (Q2): multibase b, lowercase base32, no padding, multihash payload
# ---------------------------------------------------------------------------


def test_address_is_multibase_base32lower_unpadded() -> None:
    address = ConstitutionContentAddresser().address(_full()).address
    assert address.startswith("b")
    payload = address[1:]
    assert payload  # non-empty
    assert "=" not in address
    assert address == address.lower()
    assert all(ch in _BASE32_LOWER for ch in payload)


def test_address_payload_decodes_to_sha2_256_multihash_of_canonical_bytes() -> None:
    constitution = _full()
    address = ConstitutionContentAddresser().address(constitution).address
    payload = address[1:]
    # Re-pad to a multiple of 8 for RFC 4648 base32 decoding.
    padded = payload.upper() + "=" * (-len(payload) % 8)
    raw = base64.b32decode(padded)
    assert raw[0] == 0x12  # SHA2-256 multihash code
    assert raw[1] == 0x20  # 32-byte digest length
    digest = raw[2:]
    assert len(digest) == 32
    canonical = ConstitutionCanonicalizer().canonicalize(constitution)
    assert digest == hashlib.sha256(canonical).digest()


def test_address_is_not_hexadecimal() -> None:
    constitution = _full()
    address = ConstitutionContentAddresser().address(constitution).address
    canonical = ConstitutionCanonicalizer().canonicalize(constitution)
    hex_digest = hashlib.sha256(canonical).hexdigest()
    assert address != hex_digest
    assert address != "b" + hex_digest


# ---------------------------------------------------------------------------
# Result object provenance
# ---------------------------------------------------------------------------


def test_address_result_carries_provenance() -> None:
    result = ConstitutionContentAddresser().address(_full())
    assert result.identifier == "org.example.access"
    assert result.version == "2.0"
    assert result.hash_algorithm == "sha2-256"
    assert result.multihash_code == 0x12
    assert result.digest_length == 32
    assert result.canonicalization == "jcs-rfc8785/1"


def test_address_result_to_dict_round_trips_fields() -> None:
    result = ConstitutionContentAddresser().address(_min())
    data = result.to_dict()
    assert data == {
        "identifier": "c",
        "version": "1",
        "address": _MIN_ADDRESS,
        "hash_algorithm": "sha2-256",
        "multihash_code": 0x12,
        "digest_length": 32,
        "canonicalization": "jcs-rfc8785/1",
    }


# ---------------------------------------------------------------------------
# Malformed inputs
# ---------------------------------------------------------------------------


def test_addresser_rejects_non_constitution() -> None:
    with pytest.raises(ConstitutionContentAddressError) as exc:
        ConstitutionContentAddresser().address(object())  # type: ignore[arg-type]
    assert exc.value.code == "invalid_constitution"
    assert exc.value.detail.code == "invalid_constitution"


@pytest.mark.parametrize(
    "address",
    [
        "xciqcqj4",  # wrong multibase prefix
        "bCIQCQJ4",  # uppercase base32
        "bciq====",  # padding present
        "b",  # empty payload
        "bciq0189",  # 0/1/8/9 are outside the base32 alphabet
    ],
)
def test_address_dataclass_rejects_malformed_address(address: str) -> None:
    with pytest.raises(ValueError):
        ConstitutionContentAddress(
            identifier="c",
            version="1",
            address=address,
            hash_algorithm="sha2-256",
            multihash_code=0x12,
            digest_length=32,
            canonicalization="jcs-rfc8785/1",
        )


@pytest.mark.parametrize("bad", [True, "18", 1.0])
def test_address_dataclass_rejects_non_int_multihash_code(bad: object) -> None:
    with pytest.raises(TypeError):
        ConstitutionContentAddress(
            identifier="c",
            version="1",
            address=_MIN_ADDRESS,
            hash_algorithm="sha2-256",
            multihash_code=bad,  # type: ignore[arg-type]
            digest_length=32,
            canonicalization="jcs-rfc8785/1",
        )


# ---------------------------------------------------------------------------
# Architectural boundaries
# ---------------------------------------------------------------------------


def test_addresser_exposes_no_evaluation_or_decision_surface() -> None:
    addr = ConstitutionContentAddresser()
    for forbidden in (
        "evaluate",
        "verdict",
        "score",
        "resolve",
        "sign",
        "manifest",
        "validate",
        "mu",
        "xi",
    ):
        assert not hasattr(addr, forbidden)


def test_address_is_constitution_scheme_not_nact_or_issuer() -> None:
    # Sprint 66 builds only the Constitution address; it must not emit the bespoke
    # NAct na1: or issuer ik1: schemes (those arrive with the NAct in Sprint 67).
    address = ConstitutionContentAddresser().address(_full()).address
    assert not address.startswith("na1:")
    assert not address.startswith("ik1:")
    assert address.startswith("b")


def test_cross_object_identifier_uniqueness_is_not_enforced() -> None:
    # Duplicate constraint identifiers still address successfully - addressing is not
    # validation (RFC-0003 INV-6 is a later layer's concern).
    constitution = Constitution(
        identifier="c",
        version="1",
        constraints=[
            ConstitutionConstraint(identifier="dup", rule="x"),
            ConstitutionConstraint(identifier="dup", rule="y"),
        ],
    )
    assert ConstitutionContentAddresser().address(constitution).address.startswith("b")


def test_opaque_rule_is_not_evaluated_during_addressing() -> None:
    # A syntactically meaningless rule addresses fine; nothing parses or evaluates it.
    constitution = Constitution(
        identifier="c",
        version="1",
        constraints=[ConstitutionConstraint(identifier="k", rule="))) not a rule (((")],
    )
    assert ConstitutionContentAddresser().address(constitution).address.startswith("b")


def test_module_imports_no_registry_resolver_evaluator_or_io() -> None:
    import intentics.runtime._internal.constitution_content_address as module

    for forbidden in (
        "ConstitutionPackageRegistry",
        "CRLRuleSetEvaluator",
        "EvaluationInputProjector",
        "DirectTrustPolicyEvaluator",
        "datetime",
        "socket",
        "urllib",
        "requests",
    ):
        assert forbidden not in vars(module)
