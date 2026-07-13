"""Tests for the RFC 8785 (JCS) canonical serialization of an RFC-0003 Constitution.

Everything is imported through the public Runtime API, exactly as an application would;
a small number of boundary tests inspect the private module to prove what it does *not*
contain. The canonical byte fixtures below are authoritative: they are the exact
``jcs-rfc8785/1`` output and must not be silently "corrected" - a change to them is a
change to the address of every Constitution.
"""

from __future__ import annotations

import json

import pytest

from intentics.runtime import (
    Constitution,
    ConstitutionBoundary,
    ConstitutionCanonicalizationError,
    ConstitutionCanonicalizer,
    ConstitutionConstraint,
    ConstitutionRequirement,
    ConstitutionWeight,
)

# Authoritative canonical-byte fixtures (computed once, locked).
_MIN_BYTES = (
    b'{"boundaries":[],"constraints":[],"identifier":"c",'
    b'"metadata":{},"requirements":[],"version":"1"}'
)
_FULL_BYTES = (
    b'{"boundaries":[{"description":"","identifier":"b1",'
    b'"rule":"scope <= team","weight":{"den":2,"num":1}}],'
    b'"constraints":[{"description":"d","identifier":"c1",'
    b'"rule":"role == admin","weight":{"den":1,"num":2}}],'
    b'"identifier":"org.example.access","metadata":{"a":"1","z":"26"},'
    b'"requirements":[{"evidence_type":"kyc","weight":{"den":1,"num":1}}],'
    b'"version":"2.0"}'
)


def _min() -> Constitution:
    return Constitution(identifier="c", version="1")


def _full(metadata: dict[str, str] | None = None) -> Constitution:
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
        metadata={"z": "26", "a": "1"} if metadata is None else metadata,
    )


# ---------------------------------------------------------------------------
# Exact canonical form
# ---------------------------------------------------------------------------


def test_minimal_constitution_exact_bytes() -> None:
    assert ConstitutionCanonicalizer().canonicalize(_min()) == _MIN_BYTES


def test_full_constitution_exact_bytes() -> None:
    assert ConstitutionCanonicalizer().canonicalize(_full()) == _FULL_BYTES


def test_output_is_bytes_and_valid_utf8_json() -> None:
    out = ConstitutionCanonicalizer().canonicalize(_full())
    assert isinstance(out, bytes)
    # Round-trips as UTF-8 JSON with the object model preserved.
    data = json.loads(out.decode("utf-8"))
    assert data["identifier"] == "org.example.access"
    assert data["constraints"][0]["rule"] == "role == admin"


# ---------------------------------------------------------------------------
# Determinism / stability / order independence
# ---------------------------------------------------------------------------


def test_repeated_calls_are_identical() -> None:
    canon = ConstitutionCanonicalizer()
    c = _full()
    assert canon.canonicalize(c) == canon.canonicalize(c)


def test_equal_constitutions_produce_identical_bytes() -> None:
    canon = ConstitutionCanonicalizer()
    assert canon.canonicalize(_full()) == canon.canonicalize(_full())


def test_metadata_key_insertion_order_does_not_matter() -> None:
    canon = ConstitutionCanonicalizer()
    a = canon.canonicalize(_full(metadata={"a": "1", "z": "26"}))
    b = canon.canonicalize(_full(metadata={"z": "26", "a": "1"}))
    assert a == b


def test_object_member_ordering_is_deterministic() -> None:
    # Keys are sorted regardless of to_dict emission order.
    out = ConstitutionCanonicalizer().canonicalize(_min()).decode()
    assert (
        out.index('"boundaries"')
        < out.index('"constraints"')
        < out.index('"identifier"')
        < out.index('"metadata"')
        < out.index('"requirements"')
        < out.index('"version"')
    )


@pytest.mark.parametrize(
    "mutate",
    [
        lambda: Constitution(identifier="other", version="2.0"),
        lambda: Constitution(identifier="org.example.access", version="9.9"),
        lambda: Constitution(
            identifier="org.example.access",
            version="2.0",
            constraints=[ConstitutionConstraint(identifier="c1", rule="role == root")],
        ),
    ],
)
def test_semantically_different_constitutions_differ(mutate) -> None:  # type: ignore[no-untyped-def]
    canon = ConstitutionCanonicalizer()
    assert canon.canonicalize(_full()) != canon.canonicalize(mutate())


# ---------------------------------------------------------------------------
# No insignificant whitespace
# ---------------------------------------------------------------------------


def test_no_insignificant_whitespace() -> None:
    # A constitution whose string values contain no spaces: any whitespace in the
    # output would therefore be structural (insignificant), which JCS forbids.
    c = Constitution(
        identifier="c1",
        version="1",
        constraints=[ConstitutionConstraint(identifier="k1", rule="a==b")],
    )
    out = ConstitutionCanonicalizer().canonicalize(c)
    assert b" " not in out
    assert b"\n" not in out
    assert b"\t" not in out


# ---------------------------------------------------------------------------
# Opaque rule preservation (never parsed)
# ---------------------------------------------------------------------------


def test_opaque_rule_preserved_verbatim() -> None:
    # A rule with quotes, operators, and JSON-looking text is preserved as a string,
    # never parsed or interpreted.
    rule = 'a && (b || !c) == "x" {json:1}'
    c = Constitution(
        identifier="c",
        version="1",
        constraints=[ConstitutionConstraint(identifier="k", rule=rule)],
    )
    out = ConstitutionCanonicalizer().canonicalize(c)
    data = json.loads(out.decode("utf-8"))
    assert data["constraints"][0]["rule"] == rule


def test_non_ascii_emitted_verbatim_as_utf8() -> None:
    c = Constitution(
        identifier="c",
        version="1",
        constraints=[ConstitutionConstraint(identifier="k", rule="café π ✓")],
    )
    out = ConstitutionCanonicalizer().canonicalize(c)
    # Emitted as UTF-8 bytes, not \u-escaped ASCII.
    assert "café π ✓".encode() in out
    assert b"\\u" not in out


def test_control_characters_are_escaped() -> None:
    c = Constitution(
        identifier="c",
        version="1",
        constraints=[ConstitutionConstraint(identifier="k", rule="a\tb\nc\x00")],
    )
    out = ConstitutionCanonicalizer().canonicalize(c).decode()
    assert "\\t" in out and "\\n" in out and "\\u0000" in out


def test_utf16_code_unit_ordering_distinguishes_from_code_point() -> None:
    # RFC 8785 sorts keys by UTF-16 code units. An astral (surrogate-pair) key sorts
    # BEFORE U+FFFF under UTF-16, but AFTER it under code-point order - so this proves
    # the JCS ordering and its divergence from intentics-canonical-json/1.
    astral, bmp = "\U00010000", "￿"
    out = ConstitutionCanonicalizer().canonicalize(
        Constitution(identifier="c", version="1", metadata={astral: "x", bmp: "y"})
    )
    assert out.index(astral.encode("utf-8")) < out.index(bmp.encode("utf-8"))
    # Code-point order would place the BMP key first; confirm they truly differ.
    assert sorted([astral, bmp])[0] == bmp


# ---------------------------------------------------------------------------
# Weight (exact rational) canonicalization - sorted-key object of ES6 integers
# ---------------------------------------------------------------------------


def _weight_json(weight: ConstitutionWeight) -> str:
    c = Constitution(
        identifier="c",
        version="1",
        requirements=[ConstitutionRequirement(evidence_type="t", weight=weight)],
    )
    out = ConstitutionCanonicalizer().canonicalize(c).decode()
    data = json.loads(out)
    return json.dumps(data["requirements"][0]["weight"], separators=(",", ":"))


@pytest.mark.parametrize(
    "weight,expected",
    [
        (ConstitutionWeight(1, 1), '{"den":1,"num":1}'),
        (ConstitutionWeight(0, 1), '{"den":1,"num":0}'),
        (ConstitutionWeight(2, 1), '{"den":1,"num":2}'),
        (ConstitutionWeight(1, 2), '{"den":2,"num":1}'),
        (ConstitutionWeight(5, 2), '{"den":2,"num":5}'),
    ],
)
def test_weight_serializes_as_reduced_fraction_object(
    weight: ConstitutionWeight, expected: str
) -> None:
    # JCS sorts object keys (den before num) and renders each integer in ES6 form.
    assert _weight_json(weight) == expected


def test_default_weight_serializes_as_unit_fraction() -> None:
    out = ConstitutionCanonicalizer().canonicalize(
        Constitution(
            identifier="c",
            version="1",
            requirements=[ConstitutionRequirement(evidence_type="t")],
        )
    )
    assert b'"weight":{"den":1,"num":1}' in out


# ---------------------------------------------------------------------------
# Represent-only: duplicates kept, input not mutated, invalid not repaired
# ---------------------------------------------------------------------------


def test_duplicate_identifiers_remain_representable() -> None:
    c = Constitution(
        identifier="c",
        version="1",
        constraints=[
            ConstitutionConstraint(identifier="dup", rule="x"),
            ConstitutionConstraint(identifier="dup", rule="y"),
        ],
    )
    data = json.loads(ConstitutionCanonicalizer().canonicalize(c).decode())
    assert [x["identifier"] for x in data["constraints"]] == ["dup", "dup"]


def test_input_is_not_mutated() -> None:
    c = _full()
    before = c.to_dict()
    ConstitutionCanonicalizer().canonicalize(c)
    assert c.to_dict() == before


# ---------------------------------------------------------------------------
# Structured failure behavior
# ---------------------------------------------------------------------------


def test_non_constitution_input_raises_structured_error() -> None:
    with pytest.raises(ConstitutionCanonicalizationError) as exc:
        ConstitutionCanonicalizer().canonicalize(object())  # type: ignore[arg-type]
    assert exc.value.code == "invalid_constitution"
    assert exc.value.detail.code == "invalid_constitution"


# A non-finite weight is no longer representable: the exact-rational ConstitutionWeight
# domain admits only integer num/den (RFC-0003 §6.5 erratum), so NaN/infinity are
# rejected at construction and can never reach the canonicalizer.


# ---------------------------------------------------------------------------
# Architectural boundaries
# ---------------------------------------------------------------------------


def test_canonicalizer_exposes_no_evaluation_or_decision_surface() -> None:
    canon = ConstitutionCanonicalizer()
    for forbidden in (
        "evaluate",
        "verdict",
        "score",
        "resolve",
        "sign",
        "digest",
        "address",
        "validate",
        "mu",
        "xi",
    ):
        assert not hasattr(canon, forbidden)


def test_policy_is_distinct_from_package_and_record_chains() -> None:
    import intentics.runtime._internal.constitution_canonicalization as c_module
    import intentics.runtime._internal.constitution_package_canonicalization as p_module

    assert c_module._CANONICALIZATION_ID == "jcs-rfc8785/1"
    assert p_module._CANONICALIZATION_ID == "intentics-canonical-json/1"
    assert c_module._CANONICALIZATION_ID != p_module._CANONICALIZATION_ID


def test_module_imports_no_registry_resolver_evaluator_or_io() -> None:
    import intentics.runtime._internal.constitution_canonicalization as module

    for forbidden in (
        "ConstitutionPackageCanonicalizer",
        "ConstitutionPackageRegistry",
        "CRLRuleSetEvaluator",
        "EvaluationInputProjector",
        "datetime",
        "socket",
        "urllib",
        "requests",
    ):
        assert forbidden not in vars(module)
