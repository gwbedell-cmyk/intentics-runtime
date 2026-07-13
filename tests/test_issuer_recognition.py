"""Tests for RFC-0002 §5 issuer-keyring recognition (Sprint 74c-1).

``IssuerKeyringRecognizer`` recognizes whether a keyring binds a signing key to an
issuer as trusted and time-valid, with a closed status vocabulary and exact-equality
matching (no coercion, alias, or case-insensitivity). Only ``recognized`` is positive.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import intentics.runtime._internal.issuer_recognition as module
from intentics.runtime import (
    IssuerKeyringRecognizer,
    IssuerKeyValidityWindow,
    IssuerRecognition,
    IssuerRecognitionStatus,
    IssuerTrustRecord,
    IssuerTrustStatus,
)

_ISSUER = "ik1:xbfskyupqahdnesycgvcjkxsrspye4zt2lpzsb3cwxb2q3x7psnq"
_KEY = "cHVia2V5"  # base64url("pubkey")
_TIME = "2026-07-11T00:00:00Z"

_REC = IssuerKeyringRecognizer()


def _record(**over: object) -> IssuerTrustRecord:
    kwargs: dict[str, object] = {
        "status": IssuerTrustStatus.TRUSTED,
        "authorized_keys": [_KEY],
    }
    kwargs.update(over)
    return IssuerTrustRecord(**kwargs)  # type: ignore[arg-type]


def _recognize(
    issuer: str = _ISSUER,
    key: str = _KEY,
    record: IssuerTrustRecord | None = None,
    time: str = _TIME,
) -> IssuerRecognition:
    keyring = {issuer: record if record is not None else _record()}
    return _REC.recognize(issuer, key, keyring, time)


# ---------------------------------------------------------------------------
# recognized
# ---------------------------------------------------------------------------


def test_recognized_exactly_one_trusted_in_window() -> None:
    out = _recognize()
    assert out.status is IssuerRecognitionStatus.RECOGNIZED
    assert out.recognized is True
    assert out.reason is None
    assert out.issuer == _ISSUER
    assert out.to_dict() == {"status": "recognized", "issuer": _ISSUER}


def test_recognized_within_explicit_window() -> None:
    record = _record(
        validity_window=IssuerKeyValidityWindow(
            not_before="2026-01-01T00:00:00Z", not_after="2026-12-31T00:00:00Z"
        )
    )
    assert _recognize(record=record).recognized is True


def test_recognized_with_extra_unrelated_authorized_keys() -> None:
    record = _record(authorized_keys=["other1", _KEY, "other2"])
    assert _recognize(record=record).recognized is True


# ---------------------------------------------------------------------------
# malformed / unsupported key material
# ---------------------------------------------------------------------------


def test_empty_key_is_malformed() -> None:
    out = _recognize(key="")
    assert out.status is IssuerRecognitionStatus.MALFORMED_KEY
    assert out.reason is not None


def test_non_base64url_key_is_unsupported_representation() -> None:
    for bad in ("has space", "has=pad", "has/slash", "café"):
        out = _recognize(key=bad)
        assert out.status is IssuerRecognitionStatus.UNSUPPORTED_KEY_REPRESENTATION


# ---------------------------------------------------------------------------
# not found / not trusted
# ---------------------------------------------------------------------------


def test_issuer_not_found() -> None:
    out = _REC.recognize(_ISSUER, _KEY, {}, _TIME)
    assert out.status is IssuerRecognitionStatus.ISSUER_NOT_FOUND


def test_issuer_record_under_different_key_is_not_found() -> None:
    keyring = {"ik1:other": _record()}
    out = _REC.recognize(_ISSUER, _KEY, keyring, _TIME)
    assert out.status is IssuerRecognitionStatus.ISSUER_NOT_FOUND


def test_untrusted_status_is_not_trusted() -> None:
    assert (
        _recognize(record=_record(status=IssuerTrustStatus.UNTRUSTED)).status
        is IssuerRecognitionStatus.NOT_TRUSTED
    )


def test_revoked_status_is_not_trusted() -> None:
    assert (
        _recognize(record=_record(status=IssuerTrustStatus.REVOKED)).status
        is IssuerRecognitionStatus.NOT_TRUSTED
    )


# ---------------------------------------------------------------------------
# key authorization / ambiguity
# ---------------------------------------------------------------------------


def test_key_not_authorized() -> None:
    assert (
        _recognize(key="b3RoZXI").status is IssuerRecognitionStatus.KEY_NOT_AUTHORIZED
    )


def test_case_difference_does_not_match() -> None:
    # exact-equality matching only: an uppercased key is not the authorized key.
    record = _record(authorized_keys=["cHVia2V5"])
    assert (
        _REC.recognize(_ISSUER, "CHVIA2V5", {_ISSUER: record}, _TIME).status
        is IssuerRecognitionStatus.KEY_NOT_AUTHORIZED
    )


def test_duplicate_authorized_key_is_ambiguous() -> None:
    record = _record(authorized_keys=[_KEY, _KEY])
    assert _recognize(record=record).status is IssuerRecognitionStatus.AMBIGUOUS_KEY


# ---------------------------------------------------------------------------
# validity window
# ---------------------------------------------------------------------------


def test_before_not_before_is_outside_window() -> None:
    record = _record(
        validity_window=IssuerKeyValidityWindow(not_before="2027-01-01T00:00:00Z")
    )
    assert (
        _recognize(record=record).status
        is IssuerRecognitionStatus.OUTSIDE_VALIDITY_WINDOW
    )


def test_after_not_after_is_outside_window() -> None:
    record = _record(
        validity_window=IssuerKeyValidityWindow(not_after="2026-01-01T00:00:00Z")
    )
    assert (
        _recognize(record=record).status
        is IssuerRecognitionStatus.OUTSIDE_VALIDITY_WINDOW
    )


def test_boundary_not_before_is_inclusive() -> None:
    record = _record(validity_window=IssuerKeyValidityWindow(not_before=_TIME))
    assert _recognize(record=record).recognized is True


# ---------------------------------------------------------------------------
# Precedence: trust before key match
# ---------------------------------------------------------------------------


def test_untrusted_takes_precedence_over_key_mismatch() -> None:
    record = _record(status=IssuerTrustStatus.REVOKED, authorized_keys=["different"])
    assert (
        _recognize(key=_KEY, record=record).status
        is IssuerRecognitionStatus.NOT_TRUSTED
    )


# ---------------------------------------------------------------------------
# Model invariants and fail-closed argument validation
# ---------------------------------------------------------------------------


def test_recognized_must_not_carry_a_reason() -> None:
    with pytest.raises(ValueError):
        IssuerRecognition(
            status=IssuerRecognitionStatus.RECOGNIZED, issuer=_ISSUER, reason="x"
        )


def test_every_status_value() -> None:
    assert {s.value for s in IssuerRecognitionStatus} == {
        "recognized",
        "malformed_key",
        "unsupported_key_representation",
        "issuer_not_found",
        "not_trusted",
        "key_not_authorized",
        "ambiguous_key",
        "outside_validity_window",
    }


def test_wrong_typed_arguments_raise() -> None:
    with pytest.raises(TypeError):
        _REC.recognize(123, _KEY, {}, _TIME)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        _REC.recognize(_ISSUER, 123, {}, _TIME)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        _REC.recognize(_ISSUER, _KEY, "not-a-map", _TIME)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        _REC.recognize(_ISSUER, _KEY, {}, 123)  # type: ignore[arg-type]


def test_recognition_is_deterministic() -> None:
    assert _recognize().to_dict() == _recognize().to_dict()


def test_recognizer_is_stateless() -> None:
    with pytest.raises(AttributeError):
        _REC.x = 1  # type: ignore[attr-defined]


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
