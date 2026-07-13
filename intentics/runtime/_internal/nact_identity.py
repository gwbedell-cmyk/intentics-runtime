"""Private definition of RFC-0001 NAct canonical identity and issuer-key binding.

This module derives and validates the two RFC-0001 content-addressed identifiers of
an NAct **without** changing the Sprint 67 NAct object model and **without** any
cryptographic verification, trust, or resolution:

* the **NAct identifier** ``na1:`` (RFC-0001 D-3) =
  ``"na1:" + base32lower(SHA-256(JCS(fields minus id and signature)))``; and
* the **issuer-key identifier** ``ik1:`` (RFC-0001 D-4) =
  ``"ik1:" + base32lower(SHA-256(public_key_bytes))``, where ``public_key_bytes`` are
  the raw bytes carried (base64url) in ``signature.public_key`` (a self-certifying
  key identifier, cf. ``did:key``; the base64url text is transport encoding per
  RFC-0001 §4.1, so the hash is over the decoded key, not the string).

**Encoding (CTO ruling).** Both are bespoke schemes: SHA-256 over the RFC-defined
preimage, the **raw 32-byte digest** encoded as **RFC 4648 base32, lowercase, no
padding**, with **no** multibase ``b`` prefix and **no** multihash wrapper - distinct
from the Constitution content address (``b`` + base32lower of a SHA2-256 multihash).
The JCS preimage reuses the shared RFC 8785 foundation
(:mod:`intentics.runtime._internal.jcs`); JCS is never reimplemented here, and
``intentics-canonical-json/1`` is never used.

**Derivation and structural comparison only.** This service establishes at most that a
supplied identifier equals the RFC-defined digest of its supplied preimage material.
It establishes **no** authenticity, authorization, ownership, trust, signature
validity, or constitutional legitimacy - those belong to the Verifier (RFC-0004). It
mutates no NAct, holds no key, and resolves nothing.

This is a private module. Consumers must import these types through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import base64
import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from intentics.runtime._internal.jcs import JcsCanonicalizationError, canonicalize_jcs
from intentics.runtime._internal.nact import (
    NAct,
    _require_ik1,
    _require_na1,
)
from intentics.runtime._internal.result import RuntimeErrorDetail

# The base64url alphabet (unpadded) that RFC-0001 §4.1 uses for binary values.
_BASE64URL_ALPHABET = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
)

# The NAct fields excluded from the id preimage (RFC-0001 §4.3 / D-3): the id itself
# (resolving the self-reference) and the signature (which covers the id).
_ID_PREIMAGE_EXCLUDED_FIELDS = ("id", "signature")

# Error codes carried on a NActIdentityError.detail.
_CODE_INVALID_NACT = "invalid_nact"
_CODE_CANONICALIZATION_FAILED = "canonicalization_failed"
_CODE_INVALID_NACT_IDENTIFIER = "invalid_nact_identifier"
_CODE_INVALID_ISSUER_KEY_IDENTIFIER = "invalid_issuer_key_identifier"
_CODE_INVALID_ISSUER_KEY_MATERIAL = "invalid_issuer_key_material"


class NActIdentityError(Exception):
    """A structured error raised when NAct identity cannot be derived or validated.

    Covers a non-NAct input, an unserializable identity preimage, malformed
    issuer-key material, or a malformed supplied identifier. The ``detail`` is a
    :class:`RuntimeErrorDetail`.
    """

    def __init__(
        self, code: str, message: str, details: Mapping[str, str] | None = None
    ) -> None:
        self.detail = RuntimeErrorDetail(
            code=code, message=message, details=details or {}
        )
        super().__init__(message)

    @property
    def code(self) -> str:
        return self.detail.code


def _base32lower(raw: bytes) -> str:
    """Encode ``raw`` as RFC 4648 base32, lowercase, unpadded (no multibase prefix)."""
    return base64.b32encode(raw).decode("ascii").rstrip("=").lower()


def _decode_public_key(value: object) -> bytes:
    """Decode a base64url ``signature.public_key`` string to its raw key bytes."""
    if not isinstance(value, str) or not value:
        raise NActIdentityError(
            _CODE_INVALID_ISSUER_KEY_MATERIAL,
            f"public_key must be a non-empty base64url string, got {value!r}",
        )
    if any(ch not in _BASE64URL_ALPHABET for ch in value):
        raise NActIdentityError(
            _CODE_INVALID_ISSUER_KEY_MATERIAL,
            f"public_key must be unpadded base64url, got {value!r}",
        )
    padded = value + "=" * (-len(value) % 4)
    try:
        return base64.urlsafe_b64decode(padded)
    except ValueError:
        raise NActIdentityError(
            _CODE_INVALID_ISSUER_KEY_MATERIAL,
            f"public_key is not valid base64url: {value!r}",
        ) from None


@dataclass(frozen=True, slots=True)
class NActIdentifierMatch:
    """The structural comparison of a supplied ``na1:`` id against the derived id.

    ``matches`` is ``True`` iff the supplied identifier equals the identifier derived
    from the NAct's canonical identity preimage. This is a **structural** finding, not
    authenticity: a match does not imply a valid signature or a legitimate NAct.
    """

    supplied: str
    derived: str
    matches: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "supplied": self.supplied,
            "derived": self.derived,
            "matches": self.matches,
        }


@dataclass(frozen=True, slots=True)
class IssuerKeyIdentifierMatch:
    """The structural comparison of a supplied ``ik1:`` issuer against the derived id.

    ``matches`` is ``True`` iff the supplied issuer identifier equals the identifier
    derived from the supplied public-key bytes. This binds an identifier to key
    *material* only; it establishes no ownership, authority, or trust.
    """

    supplied: str
    derived: str
    matches: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "supplied": self.supplied,
            "derived": self.derived,
            "matches": self.matches,
        }


class NActIdentifierDeriver:
    """Derives and validates the RFC-0001 ``na1:`` NAct identifier (D-3).

    Pure function object: it mutates nothing, holds no state, reads no clock, and
    resolves nothing. It derives identity from content and compares it to a supplied
    identifier; it never verifies a signature or a Constitution.
    """

    def identity_projection(self, nact: NAct) -> dict[str, Any]:
        """Return the id-preimage projection: the NAct's fields minus id/signature."""
        if not isinstance(nact, NAct):
            raise NActIdentityError(
                _CODE_INVALID_NACT, f"nact must be a NAct, got {type(nact).__name__}"
            )
        return {
            key: value
            for key, value in nact.to_dict().items()
            if key not in _ID_PREIMAGE_EXCLUDED_FIELDS
        }

    def canonical_preimage(self, nact: NAct) -> bytes:
        """Return the canonical RFC 8785 JCS bytes of the id preimage."""
        projection = self.identity_projection(nact)
        try:
            return canonicalize_jcs(projection)
        except JcsCanonicalizationError as exc:
            raise NActIdentityError(
                _CODE_CANONICALIZATION_FAILED,
                f"could not canonicalize the NAct identity preimage: {exc}",
                details={"cause": exc.code},
            ) from exc

    def derive(self, nact: NAct) -> str:
        """Return the ``na1:`` identifier derived from ``nact``'s content."""
        digest = hashlib.sha256(self.canonical_preimage(nact)).digest()
        return "na1:" + _base32lower(digest)

    def validate_identifier(self, value: object) -> str:
        """Return ``value`` if it is a well-formed ``na1:`` identifier; else raise."""
        try:
            return _require_na1(value, "identifier")
        except (TypeError, ValueError) as exc:
            raise NActIdentityError(_CODE_INVALID_NACT_IDENTIFIER, str(exc)) from exc

    def matches(self, nact: NAct) -> NActIdentifierMatch:
        """Compare the NAct's supplied ``id`` against the identifier derived from it."""
        derived = self.derive(nact)
        supplied = self.validate_identifier(nact.id)
        return NActIdentifierMatch(
            supplied=supplied, derived=derived, matches=supplied == derived
        )


class IssuerKeyIdentifierDeriver:
    """Derives and validates the RFC-0001 ``ik1:`` issuer-key identifier (D-4).

    Pure function object over public-key *material*: it hashes the raw key bytes and
    never determines ownership, verifies a signature, establishes trust, resolves a
    certificate, fetches key material, or stores a private key.
    """

    def derive(self, public_key: str) -> str:
        """Return the ``ik1:`` identifier for a base64url ``public_key`` string."""
        key_bytes = _decode_public_key(public_key)
        digest = hashlib.sha256(key_bytes).digest()
        return "ik1:" + _base32lower(digest)

    def derive_from_nact(self, nact: NAct) -> str:
        """Return the ``ik1:`` identifier for ``nact``'s signing key."""
        if not isinstance(nact, NAct):
            raise NActIdentityError(
                _CODE_INVALID_NACT, f"nact must be a NAct, got {type(nact).__name__}"
            )
        return self.derive(nact.signature.public_key)

    def validate_identifier(self, value: object) -> str:
        """Return ``value`` if it is a well-formed ``ik1:`` identifier; else raise."""
        try:
            return _require_ik1(value, "issuer")
        except (TypeError, ValueError) as exc:
            raise NActIdentityError(
                _CODE_INVALID_ISSUER_KEY_IDENTIFIER, str(exc)
            ) from exc

    def matches(self, issuer: object, public_key: str) -> IssuerKeyIdentifierMatch:
        """Compare a supplied ``ik1:`` ``issuer`` against the identifier for the key."""
        derived = self.derive(public_key)
        supplied = self.validate_identifier(issuer)
        return IssuerKeyIdentifierMatch(
            supplied=supplied, derived=derived, matches=supplied == derived
        )

    def matches_nact(self, nact: NAct) -> IssuerKeyIdentifierMatch:
        """Compare ``nact.issuer`` against the identifier for ``nact``'s signing key."""
        if not isinstance(nact, NAct):
            raise NActIdentityError(
                _CODE_INVALID_NACT, f"nact must be a NAct, got {type(nact).__name__}"
            )
        return self.matches(nact.issuer, nact.signature.public_key)
