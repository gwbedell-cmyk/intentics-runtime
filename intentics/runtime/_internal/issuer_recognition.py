"""Private definition of RFC-0002 §5 issuer-keyring recognition (Sprint 74c-1).

This module implements the **recognize-issuer** observation of RFC-0002 §5 as a pure,
non-adjudicating lookup: given an NAct's ``issuer`` and signing ``public_key``, the
context's ``issuer_keyring``, and the ``verification_time``, it recognizes whether the
keyring binds that exact key to that issuer as *trusted* and time-valid. It is the D3
substrate the DirectVerifier (Sprint 74c-2) consumes; it **verifies no signature** and
renders no determination.

It distinguishes, with a closed status vocabulary (RFC-0002 §5, INV-4):

* ``malformed_key`` — the signing key is empty / structurally not key material;
* ``unsupported_key_representation`` — non-empty but not an unpadded base64url key;
* ``issuer_not_found`` — no keyring record for the issuer;
* ``not_trusted`` — the record's status is not *trusted* (untrusted / revoked);
* ``key_not_authorized`` — no authorized key equals the signing key;
* ``ambiguous_key`` — more than one authorized key equals the signing key (duplicate);
* ``outside_validity_window`` — the verification time is outside the record's window;
* ``recognized`` — exactly one trusted, in-window authorized-key match.

**Exact matching only (RFC-0002 INV-4).** An authorized key matches the signing key by
**exact string equality**. There is **no** implicit algorithm inference, key coercion or
decoding-for-comparison, fallback lookup, alias, prefix, or case-insensitive matching.
Trust is never assumed; absence, ambiguity, and malformed material all fail closed
(nothing but ``recognized`` is a positive recognition). It reads no clock: the
verification time and the window bounds are supplied, parsed only to compare.

This is a private module. Consumers must import through the public Runtime API
(``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Any

from intentics.runtime._internal.legitimacy_context import (
    IssuerTrustRecord,
    IssuerTrustStatus,
)
from intentics.runtime._internal.nact import _parse_rfc3339_utc

# The unpadded base64url alphabet an NAct signing key is represented in (RFC-0001 D-1).
_BASE64URL_ALPHABET = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
)


class IssuerRecognitionStatus(Enum):
    """The closed outcome vocabulary of issuer-keyring recognition (RFC-0002 §5)."""

    RECOGNIZED = "recognized"
    MALFORMED_KEY = "malformed_key"
    UNSUPPORTED_KEY_REPRESENTATION = "unsupported_key_representation"
    ISSUER_NOT_FOUND = "issuer_not_found"
    NOT_TRUSTED = "not_trusted"
    KEY_NOT_AUTHORIZED = "key_not_authorized"
    AMBIGUOUS_KEY = "ambiguous_key"
    OUTSIDE_VALIDITY_WINDOW = "outside_validity_window"


@dataclass(frozen=True, slots=True)
class IssuerRecognition:
    """The immutable outcome of recognizing an issuer against the keyring.

    Carries the three-value-free ``status`` (a :class:`IssuerRecognitionStatus`), the
    ``issuer`` it pertains to, and an optional human-readable ``reason`` (absent when
    ``recognized``). It asserts a lookup fact only: recognition is not authentication
    and not a legitimacy determination.
    """

    status: IssuerRecognitionStatus
    issuer: str
    reason: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.status, IssuerRecognitionStatus):
            raise TypeError(
                "status must be an IssuerRecognitionStatus, "
                f"got {type(self.status).__name__}"
            )
        if not isinstance(self.issuer, str) or not self.issuer:
            raise ValueError("issuer must be a non-empty str")
        if self.reason is not None and not isinstance(self.reason, str):
            raise TypeError(
                f"reason must be a str or None, got {type(self.reason).__name__}"
            )
        if (
            self.status is IssuerRecognitionStatus.RECOGNIZED
            and self.reason is not None
        ):
            raise ValueError("a recognized outcome must not carry a reason")

    @property
    def recognized(self) -> bool:
        """True iff the issuer/key binding was positively recognized."""
        return self.status is IssuerRecognitionStatus.RECOGNIZED

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"status": self.status.value, "issuer": self.issuer}
        if self.reason is not None:
            data["reason"] = self.reason
        return data


class IssuerKeyringRecognizer:
    """Recognizes an issuer/signing-key binding against a keyring (RFC-0002 §5).

    A pure function object: it holds no state, reads no clock, opens no file, touches
    no network, mutates no argument, and returns an equal outcome for equal inputs. It
    looks up and compares; it verifies no signature and adjudicates nothing.
    """

    __slots__ = ()

    def recognize(
        self,
        issuer: str,
        signing_key: str,
        keyring: Mapping[str, IssuerTrustRecord],
        verification_time: str,
    ) -> IssuerRecognition:
        """Recognize whether ``keyring`` trusts ``signing_key`` for ``issuer`` at time.

        Returns an :class:`IssuerRecognition`; only ``RECOGNIZED`` is a positive result.
        Raises :class:`TypeError` for a wrong-typed argument (a caller programming
        error): a non-``str`` ``issuer`` / ``signing_key`` / ``verification_time`` or a
        non-``Mapping`` ``keyring``.
        """
        if not isinstance(issuer, str) or not issuer:
            raise TypeError("issuer must be a non-empty str")
        if not isinstance(signing_key, str):
            raise TypeError(
                f"signing_key must be a str, got {type(signing_key).__name__}"
            )
        if not isinstance(keyring, Mapping):
            raise TypeError(f"keyring must be a mapping, got {type(keyring).__name__}")
        if not isinstance(verification_time, str):
            raise TypeError(
                "verification_time must be a str, "
                f"got {type(verification_time).__name__}"
            )

        # 1. Structural validity of the signing key (RFC-0001 D-1 base64url).
        if not signing_key:
            return self._fail(
                IssuerRecognitionStatus.MALFORMED_KEY,
                issuer,
                "signing key is empty",
            )
        if any(ch not in _BASE64URL_ALPHABET for ch in signing_key):
            return self._fail(
                IssuerRecognitionStatus.UNSUPPORTED_KEY_REPRESENTATION,
                issuer,
                "signing key is not an unpadded base64url key",
            )

        # 2. Issuer record present.
        record = keyring.get(issuer)
        if record is None:
            return self._fail(
                IssuerRecognitionStatus.ISSUER_NOT_FOUND,
                issuer,
                "no keyring record for the issuer",
            )

        # 3. Trust status (RFC-0002 §5: require *trusted*).
        if record.status is not IssuerTrustStatus.TRUSTED:
            return self._fail(
                IssuerRecognitionStatus.NOT_TRUSTED,
                issuer,
                f"issuer record status is {record.status.value}, not trusted",
            )

        # 4. Exact authorized-key match — exactly one (INV-4: no coercion, no dedup).
        match_count = sum(1 for key in record.authorized_keys if key == signing_key)
        if match_count == 0:
            return self._fail(
                IssuerRecognitionStatus.KEY_NOT_AUTHORIZED,
                issuer,
                "signing key is not among the authorized keys",
            )
        if match_count > 1:
            return self._fail(
                IssuerRecognitionStatus.AMBIGUOUS_KEY,
                issuer,
                "signing key matches more than one authorized key",
            )

        # 5. Validity window (RFC-0002 §5: if present, time within the window).
        if not self._within_window(record, verification_time):
            return self._fail(
                IssuerRecognitionStatus.OUTSIDE_VALIDITY_WINDOW,
                issuer,
                "verification time is outside the record's validity window",
            )

        return IssuerRecognition(
            status=IssuerRecognitionStatus.RECOGNIZED, issuer=issuer
        )

    # -- helpers ------------------------------------------------------------

    @staticmethod
    def _fail(
        status: IssuerRecognitionStatus, issuer: str, reason: str
    ) -> IssuerRecognition:
        return IssuerRecognition(status=status, issuer=issuer, reason=reason)

    @staticmethod
    def _within_window(record: IssuerTrustRecord, verification_time: str) -> bool:
        window = record.validity_window
        if window is None:
            return True
        instant = _parse_rfc3339_utc(verification_time, "verification_time")
        before, after = window.not_before, window.not_after
        too_early = before is not None and instant < _parse_rfc3339_utc(
            before, "not_before"
        )
        too_late = after is not None and instant > _parse_rfc3339_utc(
            after, "not_after"
        )
        return not (too_early or too_late)
