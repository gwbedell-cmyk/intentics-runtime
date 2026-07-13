"""Tests for the shared RFC 8785 (JCS) canonicalization foundation.

This is the private module both the Constitution canonicalizer (Sprint 66) and the NAct
identity services (Sprint 68) reuse; it is exercised directly here so the generic
behavior is pinned in one place.
"""

from __future__ import annotations

import pytest

from intentics.runtime._internal.jcs import (
    JCS_CANONICALIZATION_ID,
    JcsCanonicalizationError,
    canonicalize_jcs,
)


def test_policy_identifier() -> None:
    assert JCS_CANONICALIZATION_ID == "jcs-rfc8785/1"


def test_output_is_utf8_bytes() -> None:
    assert canonicalize_jcs({"a": "x"}) == b'{"a":"x"}'


@pytest.mark.parametrize(
    "number,expected",
    [
        (1.0, b'{"w":1}'),
        (0.0, b'{"w":0}'),
        (10.0, b'{"w":10}'),
        (0.5, b'{"w":0.5}'),
        (2.5, b'{"w":2.5}'),
    ],
)
def test_numbers_use_es6_form(number: float, expected: bytes) -> None:
    assert canonicalize_jcs({"w": number}) == expected


def test_integers_serialize_without_fraction() -> None:
    assert canonicalize_jcs({"n": 7}) == b'{"n":7}'


def test_object_keys_sorted_by_utf16_code_unit() -> None:
    astral, bmp = "\U00010000", "￿"
    out = canonicalize_jcs({bmp: 1, astral: 2})
    # Astral key sorts BEFORE U+FFFF under UTF-16 (surrogate pair 0xD800..).
    assert out.index(astral.encode("utf-8")) < out.index(bmp.encode("utf-8"))


def test_insertion_order_independent() -> None:
    assert canonicalize_jcs({"a": 1, "b": 2}) == canonicalize_jcs({"b": 2, "a": 1})


def test_nested_structures_and_literals() -> None:
    value = {"list": [1, "two", True, False, None], "obj": {"z": 1, "a": 2}}
    assert canonicalize_jcs(value) == (
        b'{"list":[1,"two",true,false,null],"obj":{"a":2,"z":1}}'
    )


def test_control_characters_escaped() -> None:
    assert canonicalize_jcs({"k": "a\tb\nc\x00"}) == b'{"k":"a\\tb\\nc\\u0000"}'


def test_non_ascii_emitted_verbatim() -> None:
    assert canonicalize_jcs({"k": "café"}) == '{"k":"café"}'.encode()


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_number_raises(bad: float) -> None:
    with pytest.raises(JcsCanonicalizationError) as exc:
        canonicalize_jcs({"w": bad})
    assert exc.value.code == "unserializable"


def test_non_string_key_raises() -> None:
    with pytest.raises(JcsCanonicalizationError) as exc:
        canonicalize_jcs({1: "x"})
    assert exc.value.code == "unserializable"


def test_unsupported_type_raises() -> None:
    with pytest.raises(JcsCanonicalizationError):
        canonicalize_jcs({"k": object()})
