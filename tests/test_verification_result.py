"""Tests for the RFC-0004 VerificationResult object model (Sprint 73).

VerificationResult is the immutable, represent-only record a *future* Verifier returns
from verify(NAct, LegitimacyContext) (RFC-0004 §5). These tests pin its schema, its
local structural invariants, the four RFC-0004 normative cross-field invariants
(CF-1…CF-4), and prove that construction runs no verification: it computes no score,
derives no determination, resolves no constitution, and reads no clock.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

import intentics.runtime._internal.verification_result as module
from intentics.runtime import (
    ConstitutionContentAddress,
    VerificationDetermination,
    VerificationReason,
    VerificationResult,
    VerificationScore,
)

_ID = "na1:poql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq"
_TIME = "2026-07-12T00:00:00Z"


def _one() -> VerificationScore:
    return VerificationScore(num=1, den=1)


def _zero() -> VerificationScore:
    return VerificationScore(num=0, den=1)


def _reason(code: str = "condition.failed") -> VerificationReason:
    return VerificationReason(code=code, message="a structured reason")


def _content_address() -> ConstitutionContentAddress:
    return ConstitutionContentAddress(
        identifier="urn:example:constitution",
        version="1",
        address="b" + "a" * 58,
        hash_algorithm="sha2-256",
        multihash_code=0x12,
        digest_length=32,
        canonicalization="jcs-rfc8785/1",
    )


def _result(**over: object) -> VerificationResult:
    kwargs: dict[str, object] = {
        "determination": VerificationDetermination.VALID,
        "valid": True,
        "legitimacy_score": _one(),
        "coherence_score": _one(),
        "reasons": (),
        "timestamp": _TIME,
        "verifier_version": "rfc-0004/1.1",
        "nact_id": _ID,
        "context_identifier": "ctx-1",
    }
    kwargs.update(over)
    return VerificationResult(**kwargs)  # type: ignore[arg-type]


def _invalid(**over: object) -> VerificationResult:
    kwargs: dict[str, object] = {
        "determination": VerificationDetermination.INVALID,
        "valid": False,
        "legitimacy_score": _zero(),
        "coherence_score": _one(),
        "reasons": (_reason("constraint.violated"),),
        "timestamp": _TIME,
        "verifier_version": "rfc-0004/1.1",
        "nact_id": _ID,
        "context_identifier": "ctx-1",
    }
    kwargs.update(over)
    return VerificationResult(**kwargs)  # type: ignore[arg-type]


def _unscored(det: VerificationDetermination, **over: object) -> VerificationResult:
    kwargs: dict[str, object] = {
        "determination": det,
        "valid": False,
        "legitimacy_score": None,
        "coherence_score": None,
        "reasons": (_reason(),),
        "timestamp": _TIME,
        "verifier_version": "rfc-0004/1.1",
        "nact_id": _ID,
        "context_identifier": "ctx-1",
    }
    kwargs.update(over)
    return VerificationResult(**kwargs)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# VerificationScore (RFC-0004 §6.5 exact reduced fraction)
# ---------------------------------------------------------------------------


def test_score_minimum_and_maximum() -> None:
    assert VerificationScore(num=0, den=1).to_dict() == {"num": 0, "den": 1}
    assert VerificationScore(num=1, den=1).to_dict() == {"num": 1, "den": 1}


def test_score_is_one_only_for_unit_fraction() -> None:
    assert VerificationScore(num=1, den=1).is_one() is True
    assert VerificationScore(num=1, den=2).is_one() is False
    assert VerificationScore(num=0, den=1).is_one() is False


def test_score_immutable() -> None:
    score = _one()
    with pytest.raises(dataclasses.FrozenInstanceError):
        score.num = 0  # type: ignore[misc]


def test_score_rejects_non_reduced_fraction() -> None:
    with pytest.raises(ValueError):
        VerificationScore(num=2, den=4)


def test_score_rejects_out_of_range() -> None:
    with pytest.raises(ValueError):
        VerificationScore(num=3, den=2)  # > 1


def test_score_rejects_negative() -> None:
    with pytest.raises(ValueError):
        VerificationScore(num=-1, den=1)


def test_score_rejects_non_positive_denominator() -> None:
    with pytest.raises(ValueError):
        VerificationScore(num=0, den=0)


def test_score_rejects_bool() -> None:
    # bool is an int subclass; a boolean is not a numerator/denominator.
    with pytest.raises(TypeError):
        VerificationScore(num=True, den=1)
    with pytest.raises(TypeError):
        VerificationScore(num=1, den=True)


def test_score_rejects_float() -> None:
    with pytest.raises(TypeError):
        VerificationScore(num=0.5, den=1)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# VerificationReason (RFC-0004 §5.5/§5.6 structured entry)
# ---------------------------------------------------------------------------


def test_reason_structured_fields() -> None:
    reason = VerificationReason(code="c", message="m", details={"constraint": "id-1"})
    assert reason.to_dict() == {
        "code": "c",
        "message": "m",
        "details": {"constraint": "id-1"},
    }


def test_reason_requires_code_and_message() -> None:
    with pytest.raises(ValueError):
        VerificationReason(code="", message="m")
    with pytest.raises(ValueError):
        VerificationReason(code="c", message="")


def test_reason_immutable() -> None:
    reason = _reason()
    with pytest.raises(dataclasses.FrozenInstanceError):
        reason.code = "x"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Minimum valid result
# ---------------------------------------------------------------------------


def test_minimum_valid_result() -> None:
    result = _result()
    assert result.determination is VerificationDetermination.VALID
    assert result.valid is True
    assert result.legitimacy_score == _one()
    assert result.coherence_score == _one()
    assert result.reasons == ()
    assert result.warnings == ()
    assert result.constitution is None


def test_to_dict_shape_and_order() -> None:
    result = _result(constitution=_content_address())
    dumped = result.to_dict()
    assert list(dumped) == [
        "determination",
        "valid",
        "legitimacy_score",
        "coherence_score",
        "reasons",
        "warnings",
        "timestamp",
        "verifier_version",
        "nact_id",
        "context_identifier",
        "constitution",
    ]
    assert dumped["determination"] == "valid"
    assert dumped["legitimacy_score"] == {"num": 1, "den": 1}
    assert dumped["constitution"] == _content_address().to_dict()


def test_result_immutable() -> None:
    result = _result()
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.valid = False  # type: ignore[misc]


def test_equal_results_are_equal() -> None:
    assert _result() == _result()


def test_serialization_deterministic_and_jsonable() -> None:
    result = _invalid()
    assert result.to_dict() == result.to_dict()
    parsed = json.loads(json.dumps(result.to_dict()))
    assert parsed["determination"] == "invalid"
    assert parsed["legitimacy_score"] == {"num": 0, "den": 1}


def test_scores_required_to_be_passed_explicitly() -> None:
    # RFC-0004 §5.3/§5.4: the scores are REQUIRED to be present (possibly null); there
    # is no hidden default, so they must be supplied.
    with pytest.raises(TypeError):
        VerificationResult(  # type: ignore[call-arg]
            determination=VerificationDetermination.VALID,
            valid=True,
            reasons=(),
            timestamp=_TIME,
            verifier_version="v",
            nact_id=_ID,
            context_identifier="ctx",
        )


# ---------------------------------------------------------------------------
# Fully populated result
# ---------------------------------------------------------------------------


def test_fully_populated_result() -> None:
    result = _invalid(
        legitimacy_score=VerificationScore(num=1, den=2),
        coherence_score=VerificationScore(num=2, den=3),
        reasons=(_reason("a"), _reason("b")),
        warnings=(_reason("w1"), _reason("w2")),
        constitution=_content_address(),
    )
    dumped = result.to_dict()
    assert dumped["legitimacy_score"] == {"num": 1, "den": 2}
    assert dumped["coherence_score"] == {"num": 2, "den": 3}
    assert [r["code"] for r in dumped["reasons"]] == ["a", "b"]
    assert [w["code"] for w in dumped["warnings"]] == ["w1", "w2"]
    assert dumped["constitution"]["identifier"] == "urn:example:constitution"


# ---------------------------------------------------------------------------
# Determination vocabulary
# ---------------------------------------------------------------------------


def test_every_determination_value() -> None:
    assert {d.value for d in VerificationDetermination} == {
        "valid",
        "invalid",
        "expired",
        "revoked",
        "tampered",
        "unverifiable",
    }


def test_unknown_determination_rejected() -> None:
    with pytest.raises(ValueError):
        VerificationDetermination("approved")


@pytest.mark.parametrize("bad", ["valid", None, 1, object()])
def test_determination_must_be_enum(bad: object) -> None:
    with pytest.raises(TypeError):
        _result(determination=bad)


@pytest.mark.parametrize(
    "det",
    [
        VerificationDetermination.EXPIRED,
        VerificationDetermination.REVOKED,
        VerificationDetermination.TAMPERED,
        VerificationDetermination.UNVERIFIABLE,
    ],
)
def test_unscored_determinations_accept_null_scores(
    det: VerificationDetermination,
) -> None:
    result = _unscored(det)
    assert result.determination is det
    assert result.legitimacy_score is None
    assert result.coherence_score is None
    assert result.valid is False


# ---------------------------------------------------------------------------
# CF-1 (§5.2, INV-4): valid iff determination is valid
# ---------------------------------------------------------------------------


def test_valid_must_be_true_for_valid_determination() -> None:
    with pytest.raises(ValueError):
        _result(valid=False)


def test_valid_must_be_false_for_non_valid_determination() -> None:
    with pytest.raises(ValueError):
        _invalid(valid=True)


def test_valid_must_be_bool() -> None:
    with pytest.raises(TypeError):
        _result(valid=1)


# ---------------------------------------------------------------------------
# CF-2 (§6.3, INV-5): scores present iff determination in {valid, invalid}
# ---------------------------------------------------------------------------


def test_scored_determination_requires_non_null_scores() -> None:
    with pytest.raises(ValueError):
        _result(legitimacy_score=None)
    with pytest.raises(ValueError):
        _invalid(coherence_score=None)


def test_unscored_determination_forbids_scores() -> None:
    # An unverifiable NAct MUST NOT receive a score of 0: "we could not judge" is not
    # "illegitimate" (RFC-0004 §6.3, §9).
    with pytest.raises(ValueError):
        _unscored(VerificationDetermination.UNVERIFIABLE, legitimacy_score=_zero())
    with pytest.raises(ValueError):
        _unscored(VerificationDetermination.EXPIRED, coherence_score=_one())


# ---------------------------------------------------------------------------
# CF-3 (SC-3): grant threshold is 1
# ---------------------------------------------------------------------------


def test_valid_requires_unit_scores() -> None:
    with pytest.raises(ValueError):
        _result(legitimacy_score=VerificationScore(num=1, den=2))
    with pytest.raises(ValueError):
        _result(coherence_score=VerificationScore(num=1, den=2))


def test_invalid_requires_a_sub_unit_score() -> None:
    # invalid with mu == 1 and xi == 1 contradicts SC-3.
    with pytest.raises(ValueError):
        _invalid(legitimacy_score=_one(), coherence_score=_one())


def test_invalid_accepts_mu_below_one() -> None:
    result = _invalid(
        legitimacy_score=VerificationScore(num=1, den=2), coherence_score=_one()
    )
    assert result.legitimacy_score == VerificationScore(num=1, den=2)


def test_invalid_accepts_xi_below_one() -> None:
    result = _invalid(
        legitimacy_score=_one(), coherence_score=VerificationScore(num=1, den=2)
    )
    assert result.coherence_score == VerificationScore(num=1, den=2)


# CF-3 replay narrowing (SC-3): invalid-by-replay may carry mu = xi = 1, but ONLY when
# the canonical replay reason is present. No other invalid reason bypasses the guard.


def test_replay_invalidity_permits_unit_scores() -> None:
    result = _invalid(
        legitimacy_score=_one(),
        coherence_score=_one(),
        reasons=(_reason(module.REPLAY_INVALIDITY_REASON),),
    )
    assert result.determination is VerificationDetermination.INVALID
    assert result.legitimacy_score == _one()
    assert result.coherence_score == _one()


def test_only_replay_reason_bypasses_the_sub_unit_guard() -> None:
    # A non-replay invalid reason with mu == xi == 1 is still rejected.
    with pytest.raises(ValueError):
        _invalid(
            legitimacy_score=_one(),
            coherence_score=_one(),
            reasons=(_reason("constraint.violated"),),
        )


def test_replay_reason_alongside_others_still_permits_unit_scores() -> None:
    result = _invalid(
        legitimacy_score=_one(),
        coherence_score=_one(),
        reasons=(_reason("note"), _reason(module.REPLAY_INVALIDITY_REASON)),
    )
    assert result.determination is VerificationDetermination.INVALID


def test_replay_reason_does_not_exempt_a_valid_determination() -> None:
    # The replay exemption is invalid-only; a 'valid' determination still needs unit
    # scores, and a replay reason cannot smuggle in a sub-unit valid result.
    with pytest.raises(ValueError):
        _result(
            legitimacy_score=VerificationScore(num=1, den=2),
            reasons=(_reason(module.REPLAY_INVALIDITY_REASON),),
        )


# ---------------------------------------------------------------------------
# CF-4 (§5.5): reasons non-empty for non-valid determination
# ---------------------------------------------------------------------------


def test_non_valid_requires_reasons() -> None:
    with pytest.raises(ValueError):
        _invalid(reasons=())
    with pytest.raises(ValueError):
        _unscored(VerificationDetermination.TAMPERED, reasons=())


def test_valid_may_have_empty_reasons() -> None:
    assert _result(reasons=()).reasons == ()


def test_valid_may_carry_reasons() -> None:
    # §5.5 permits (does not require) reasons on a valid determination.
    result = _result(reasons=(_reason("note"),))
    assert len(result.reasons) == 1


# ---------------------------------------------------------------------------
# Independent axes: determination and scores are supplied, never derived
# ---------------------------------------------------------------------------


def test_mu_variation_does_not_change_determination() -> None:
    a = _invalid(
        legitimacy_score=VerificationScore(num=1, den=2), coherence_score=_one()
    )
    b = _invalid(
        legitimacy_score=VerificationScore(num=1, den=3), coherence_score=_one()
    )
    assert a.determination is VerificationDetermination.INVALID
    assert b.determination is VerificationDetermination.INVALID


def test_xi_variation_does_not_change_determination() -> None:
    a = _invalid(
        legitimacy_score=_one(), coherence_score=VerificationScore(num=1, den=2)
    )
    b = _invalid(
        legitimacy_score=_one(), coherence_score=VerificationScore(num=1, den=4)
    )
    assert a.determination is b.determination is VerificationDetermination.INVALID


def test_determination_does_not_compute_scores() -> None:
    # Two valid results are equal only because the caller supplied identical scores; the
    # object derives no score from the determination.
    assert _result().legitimacy_score == _one()


# ---------------------------------------------------------------------------
# Local structural invariants
# ---------------------------------------------------------------------------


def test_timestamp_must_be_rfc3339_utc() -> None:
    with pytest.raises(ValueError):
        _result(timestamp="2026-07-12T00:00:00+02:00")  # non-Z
    with pytest.raises(ValueError):
        _result(timestamp="not-a-time")


def test_nact_id_must_be_na1() -> None:
    with pytest.raises(ValueError):
        _result(nact_id="ik1:xbfskyupqahdnesycgvcjkxsrspye4zt2lpzsb3cwxb2q3x7psnq")
    with pytest.raises(ValueError):
        _result(nact_id="not-an-id")


def test_verifier_version_and_context_required() -> None:
    with pytest.raises(ValueError):
        _result(verifier_version="")
    with pytest.raises(ValueError):
        _result(context_identifier="")


def test_reasons_must_be_reason_objects() -> None:
    with pytest.raises(TypeError):
        _result(reasons=("a string",))
    with pytest.raises(TypeError):
        _invalid(reasons=({"code": "c"},))  # a dict is not a VerificationReason


def test_warnings_must_be_reason_objects() -> None:
    with pytest.raises(TypeError):
        _result(warnings=("a string",))


def test_constitution_must_be_content_address_or_none() -> None:
    with pytest.raises(TypeError):
        _result(constitution={"identifier": "x"})


# ---------------------------------------------------------------------------
# Ordering and fidelity
# ---------------------------------------------------------------------------


def test_reason_order_and_duplicates_preserved() -> None:
    r1, r2 = _reason("a"), _reason("a")
    result = _invalid(reasons=(r1, r2, _reason("b")))
    assert [r.code for r in result.reasons] == ["a", "a", "b"]


def test_warning_order_preserved() -> None:
    result = _result(warnings=(_reason("w2"), _reason("w1")))
    assert [w.code for w in result.warnings] == ["w2", "w1"]


def test_supplied_score_object_not_mutated() -> None:
    score = VerificationScore(num=1, den=2)
    _invalid(legitimacy_score=score, coherence_score=_one())
    assert score.to_dict() == {"num": 1, "den": 2}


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
        "datetime.now",
        "def verify",
        "def evaluate",
        "def resolve",
        "trusted_constitutions",
    ):
        assert forbidden not in source


def test_result_exposes_no_verification_surface() -> None:
    result = _result()
    for forbidden in ("verify", "evaluate", "resolve", "adjudicate", "compute_score"):
        assert not hasattr(result, forbidden)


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


def test_module_does_not_import_future_verifier() -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
    import_lines = [
        line
        for line in source.splitlines()
        if line.startswith(("import ", "from ")) or " import " in line
    ]
    for forbidden in ("DirectVerifier", "Verifier", "verifier", "orchestrat"):
        assert not any(forbidden in line for line in import_lines)


def test_text_fields_remain_inert() -> None:
    # A reason message that looks like a command is stored verbatim and never executed.
    payload = "__import__('os').system('echo pwned')"
    result = _invalid(reasons=(VerificationReason(code="c", message=payload),))
    assert result.reasons[0].message == payload
    assert result.to_dict()["reasons"][0]["message"] == payload
