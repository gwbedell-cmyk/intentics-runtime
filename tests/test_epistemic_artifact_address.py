"""Tests for the RFC-0012 opaque epistemic artifact content address (Sprint 74b-2).

``EpistemicArtifactContentAddresser`` computes the ``ea1:`` content address of an opaque
JSON artifact value: RFC 8785 JCS canonical bytes -> domain-separated preimage
(``intentics:epistemic-artifact:v1\\0`` || jcs) -> SHA-256 -> lowercase unpadded
RFC 4648 base32 -> ``ea1:`` prefix. The address is deterministic, JCS-order-independent,
and domain-separated from the Constitution and ``na1:``/``ik1:`` grammars.
domain-separated from the Constitution and ``na1:``/``ik1:`` grammars.
"""

from __future__ import annotations

import base64
import hashlib
from pathlib import Path

import pytest

import intentics.runtime._internal.epistemic_artifact_address as module
from intentics.runtime import (
    Constitution,
    ConstitutionContentAddresser,
    EpistemicArtifactAddressError,
    EpistemicArtifactContentAddresser,
)
from intentics.runtime._internal.jcs import canonicalize_jcs

_ADDR = EpistemicArtifactContentAddresser()
_BASE32_LOWER = set("abcdefghijklmnopqrstuvwxyz234567")


# ---------------------------------------------------------------------------
# Address construction
# ---------------------------------------------------------------------------


def test_address_has_ea1_prefix_and_base32lower_payload() -> None:
    addr = _ADDR.address({"a": 1})
    assert addr.startswith("ea1:")
    payload = addr[len("ea1:") :]
    assert payload
    assert all(ch in _BASE32_LOWER for ch in payload)


def test_address_matches_the_ratified_construction() -> None:
    value = {"a": 1, "b": [True, None, "x"]}
    jcs = canonicalize_jcs(value)
    preimage = b"intentics:epistemic-artifact:v1\x00" + jcs
    digest = hashlib.sha256(preimage).digest()
    expected = "ea1:" + base64.b32encode(digest).decode("ascii").rstrip("=").lower()
    assert _ADDR.address(value) == expected


def test_address_is_deterministic() -> None:
    value = {"a": [1, 2, 3], "b": "x"}
    assert _ADDR.address(value) == _ADDR.address(value)


def test_address_is_jcs_member_order_independent() -> None:
    assert _ADDR.address({"a": 1, "b": 2}) == _ADDR.address({"b": 2, "a": 1})


def test_different_content_addresses_differently() -> None:
    assert _ADDR.address({"a": 1}) != _ADDR.address({"a": 2})


def test_address_covers_all_json_value_shapes() -> None:
    values: tuple[object, ...] = (
        None,
        True,
        False,
        0,
        1,
        -3,
        2.5,
        "s",
        [],
        {},
        [1, {"k": "v"}],
    )
    for value in values:
        addr = _ADDR.address(value)
        assert addr.startswith("ea1:")


# ---------------------------------------------------------------------------
# Domain separation
# ---------------------------------------------------------------------------


def test_domain_tag_is_actually_bound_into_the_digest() -> None:
    # Without the domain tag the payload would be base32(sha256(jcs)); the domain tag
    # MUST change the digest, so the two payloads differ.
    value = {"a": 1}
    jcs = canonicalize_jcs(value)
    undomained = base64.b32encode(hashlib.sha256(jcs).digest())
    undomained_payload = undomained.decode("ascii").rstrip("=").lower()
    assert _ADDR.address(value)[len("ea1:") :] != undomained_payload


def test_ea1_is_distinct_from_the_constitution_address() -> None:
    constitution = Constitution(identifier="org.x", version="1")
    con_addr = ConstitutionContentAddresser().address(constitution).address
    # The Constitution address is multibase base32lower ('b' prefix); ea1: is a bespoke
    # scheme. They must never be equal, even structurally.
    ea1 = _ADDR.address(constitution.to_dict())
    assert con_addr.startswith("b")
    assert ea1.startswith("ea1:")
    assert ea1 != con_addr


# ---------------------------------------------------------------------------
# Uncanonicalizable artifact -> structured error
# ---------------------------------------------------------------------------


def test_non_json_value_raises_structured_error() -> None:
    with pytest.raises(EpistemicArtifactAddressError) as exc:
        _ADDR.address({"bad": {1, 2, 3}})  # a set is not JSON
    assert exc.value.code == "uncanonicalizable_artifact"
    assert exc.value.detail.details["cause"] == "unserializable"


def test_non_finite_number_raises_structured_error() -> None:
    with pytest.raises(EpistemicArtifactAddressError):
        _ADDR.address({"x": float("inf")})


# ---------------------------------------------------------------------------
# Address-string classification
# ---------------------------------------------------------------------------


def test_classify_valid_address() -> None:
    addr = _ADDR.address({"a": 1})
    assert module.classify_ea1_address(addr) == module.ADDRESS_VALID


def test_classify_unsupported_version() -> None:
    assert (
        module.classify_ea1_address("ea2:abc234") == module.ADDRESS_UNSUPPORTED_VERSION
    )
    assert module.classify_ea1_address("ea10:abc") == module.ADDRESS_UNSUPPORTED_VERSION


@pytest.mark.parametrize(
    "value",
    [
        "",
        "abc",  # no scheme
        "na1:abc234",  # different family
        "b234567",  # constitution-style multibase, not ea
        "ea1:",  # empty payload
        "ea1:ABC",  # uppercase not in base32lower
        "ea1:abc1",  # '1' not in base32 alphabet
        "eax:abc",  # non-numeric version
        "ea:abc",  # no version digit
        123,  # not a string
    ],
)
def test_classify_malformed(value: object) -> None:
    assert module.classify_ea1_address(value) == module.ADDRESS_MALFORMED


# ---------------------------------------------------------------------------
# Purity / security
# ---------------------------------------------------------------------------


def test_addresser_is_stateless() -> None:
    with pytest.raises(AttributeError):
        _ADDR.x = 1  # type: ignore[attr-defined]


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
