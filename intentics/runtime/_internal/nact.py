"""Private definition of the RFC-0001 NAct object model.

This module defines the **immutable, representational** RFC-0001 ``NAct`` - the
signed, single-action, time-bounded constitutional instrument that *demands* (does
not grant) authority. It models the NAct's structure (RFC-0001 §4, the 13 signed
fields) only: it **decides nothing**. Nothing here determines legitimacy, resolves
authority, verifies a signature, resolves or hash-checks a Constitution, resolves
testimony/evidence, evaluates an authority demand, computes a score, or renders a
determination (RFC-0001 §2.4, §7). Adjudication is the Verifier's job (RFC-0004);
this object model carries the *claims* the artifact makes, not their truth.

**Identity is recorded, never derived (CTO ruling, Option A).** Per RFC-0001
D-3/D-4 the ``id`` and ``issuer`` are content-derived, and D-2/§4.3 fix the
canonical form - but *derivation and verification* belong to the Verifier
(RFC-0004 D2, which re-derives ``id`` and checks the signature) or to a separately
authorized identity-derivation step. This model therefore **accepts caller-supplied
identity fields and validates their structure only**: it does not recompute ``id``,
does not derive ``issuer`` from the key, does not verify the signature, does not
call the Sprint 66 canonicalizer, and computes no hash in ``__post_init__``.
**Structural validity does not imply derivational correctness:** a well-formed
``na1:`` ``id`` is not checked against the content, a well-formed signature object
is not a valid signature, and a well-formed ``constitution_reference`` does not mean
the Constitution exists, matches the hash, or is valid.

**Structural validation only.** Construction checks field-local, RFC-defined
structural invariants: non-empty identifiers; the ``na1:`` / ``ik1:`` /
constitution-reference address grammars (prefix, lowercase unpadded RFC 4648
base32, and - for the constitution reference - a SHA2-256 multihash payload); a
16-byte ``nonce``; RFC 3339 UTC ``Z`` timestamps with ``creation_time`` strictly
before ``expiration_time`` (RFC-0001 §4.2.10-11). It performs **no** cross-object
validation: authority-demand identifiers are **not** resolved against a
Constitution, and reference collections are preserved verbatim - not deduplicated,
sorted, merged, or resolved.

This is a private module. Consumers must import these types through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import base64
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from intentics.runtime._internal.model import ConstitutionalRequest
from intentics.runtime._internal.validation import (
    _freeze_object_tuple,
    _freeze_str_tuple,
    _require_non_empty_str,
)

# The RFC 4648 lowercase base32 alphabet (the only characters a base32lower payload
# may contain) and the base64url alphabet (unpadded) used by the RFC-0001 encodings.
_BASE32_LOWER_ALPHABET = frozenset("abcdefghijklmnopqrstuvwxyz234567")
_BASE64URL_ALPHABET = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
)

# Multihash coding for the constitution-reference hash (Sprint 66 ruling Q1c/Q2).
_MULTIHASH_SHA2_256_CODE = 0x12
_MULTIHASH_SHA2_256_LENGTH = 0x20
_SHA256_DIGEST_BYTES = 32
_NONCE_BYTES = 16


def _decode_base32lower(payload: str, field_name: str) -> bytes:
    """Decode an unpadded lowercase RFC 4648 base32 ``payload`` to bytes.

    Rejects uppercase, ``=`` padding, and any non-alphabet character (structural
    validation of a supplied claim - this does not recompute anything).
    """
    if not payload or any(ch not in _BASE32_LOWER_ALPHABET for ch in payload):
        raise ValueError(
            f"{field_name} must be non-empty unpadded lowercase base32 (a-z2-7)"
        )
    padded = payload.upper() + "=" * (-len(payload) % 8)
    try:
        return base64.b32decode(padded)
    except ValueError:
        raise ValueError(f"{field_name} is not valid base32: {payload!r}") from None


def _require_na1(value: object, field_name: str) -> str:
    """Structurally validate an ``na1:`` NAct identifier (RFC-0001 D-3 grammar).

    Checks the ``na1:`` prefix and that the payload is lowercase unpadded base32
    that decodes to a raw 32-byte SHA-256 digest. It does **not** recompute or
    compare the id against the NAct content (that is Verifier behavior, RFC-0004 D2).
    """
    text = _require_non_empty_str(value, field_name)
    if not text.startswith("na1:"):
        raise ValueError(f"{field_name} must begin with 'na1:', got {value!r}")
    digest = _decode_base32lower(text[4:], field_name)
    if len(digest) != _SHA256_DIGEST_BYTES:
        raise ValueError(
            f"{field_name} payload must decode to a 32-byte SHA-256 digest, "
            f"got {len(digest)} bytes"
        )
    return text


def _require_ik1(value: object, field_name: str) -> str:
    """Structurally validate an ``ik1:`` issuer-key identifier (RFC-0001 D-4).

    Checks the ``ik1:`` prefix and a lowercase unpadded base32 payload decoding to a
    raw 32-byte SHA-256 digest. It does **not** derive the issuer from a key or bind
    it to the signature (Verifier behavior, RFC-0004 D2).
    """
    text = _require_non_empty_str(value, field_name)
    if not text.startswith("ik1:"):
        raise ValueError(f"{field_name} must begin with 'ik1:', got {value!r}")
    digest = _decode_base32lower(text[4:], field_name)
    if len(digest) != _SHA256_DIGEST_BYTES:
        raise ValueError(
            f"{field_name} payload must decode to a 32-byte SHA-256 digest, "
            f"got {len(digest)} bytes"
        )
    return text


def _require_constitution_ref_hash(value: object, field_name: str) -> str:
    """Structurally validate a constitution-reference hash (Sprint 66 Q1c/Q2).

    Checks the multibase ``b`` prefix and a lowercase unpadded base32 payload that
    decodes to a SHA2-256 multihash (code ``0x12``, length ``0x20``, then 32 digest
    bytes). It does **not** resolve or recompute the Constitution.
    """
    text = _require_non_empty_str(value, field_name)
    if not text.startswith("b"):
        raise ValueError(
            f"{field_name} must begin with the multibase base32lower prefix 'b', "
            f"got {value!r}"
        )
    raw = _decode_base32lower(text[1:], field_name)
    expected = _MULTIHASH_SHA2_256_LENGTH + 2
    if (
        len(raw) != expected
        or raw[0] != _MULTIHASH_SHA2_256_CODE
        or raw[1] != _MULTIHASH_SHA2_256_LENGTH
    ):
        raise ValueError(
            f"{field_name} must be a multibase base32lower SHA2-256 multihash "
            "(0x12 0x20 followed by 32 digest bytes)"
        )
    return text


def _require_nonce(value: object, field_name: str) -> str:
    """Structurally validate an RFC-0001 ``nonce`` (base64url of 16 bytes, D-9)."""
    text = _require_non_empty_str(value, field_name)
    if any(ch not in _BASE64URL_ALPHABET for ch in text):
        raise ValueError(f"{field_name} must be unpadded base64url, got {value!r}")
    padded = text + "=" * (-len(text) % 4)
    try:
        raw = base64.urlsafe_b64decode(padded)
    except ValueError:
        raise ValueError(f"{field_name} is not valid base64url: {value!r}") from None
    if len(raw) != _NONCE_BYTES:
        raise ValueError(
            f"{field_name} must decode to exactly 16 bytes, got {len(raw)}"
        )
    return text


def _parse_rfc3339_utc(value: str, field_name: str) -> datetime:
    """Parse an RFC 3339 UTC ``Z`` timestamp, rejecting non-``Z`` and malformed forms.

    Returns the parsed aware :class:`datetime` for ordering comparisons; the caller
    stores the original string unchanged (no normalization).
    """
    if not value.endswith("Z"):
        raise ValueError(
            f"{field_name} must be a UTC RFC 3339 timestamp ending in 'Z', "
            f"got {value!r}"
        )
    # datetime.fromisoformat does not accept a 'Z' suffix on Python 3.10; map it to
    # the explicit UTC offset. This validates the instant without altering the string.
    try:
        return datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        raise ValueError(
            f"{field_name} is not a valid RFC 3339 timestamp: {value!r}"
        ) from None


def _require_rfc3339_utc(value: object, field_name: str) -> str:
    """Structurally validate an RFC 3339 UTC ``Z`` timestamp; return it unchanged."""
    text = _require_non_empty_str(value, field_name)
    _parse_rfc3339_utc(text, field_name)
    return text


@dataclass(frozen=True, slots=True)
class NActSignature:
    """The RFC-0001 ``signature`` object (D-1): ``alg`` / ``public_key`` / ``value``.

    Validation is **structural only**: each field is a required non-empty string.
    This model asserts **no** algorithm vocabulary, **no** encoding of the key or
    value, and performs **no** cryptographic verification, key-ownership check, or
    trust inference. A well-formed signature object is not a valid signature.
    """

    alg: str
    public_key: str
    value: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "alg", _require_non_empty_str(self.alg, "alg"))
        object.__setattr__(
            self, "public_key", _require_non_empty_str(self.public_key, "public_key")
        )
        object.__setattr__(self, "value", _require_non_empty_str(self.value, "value"))

    def to_dict(self) -> dict[str, Any]:
        return {"alg": self.alg, "public_key": self.public_key, "value": self.value}


@dataclass(frozen=True, slots=True)
class NActConstitutionReference:
    """The RFC-0001 ``constitution_reference`` object (D-5): ``hash`` / ``version``.

    ``hash`` is validated against the ruled constitution-address grammar (multibase
    base32lower SHA2-256 multihash, Sprint 66 Q1c/Q2); ``version`` is a required
    non-empty string. This records the pin; it does **not** resolve the Constitution,
    confirm it exists, or check that its content hashes to ``hash`` (Verifier work).
    """

    hash: str
    version: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "hash", _require_constitution_ref_hash(self.hash, "hash")
        )
        object.__setattr__(
            self, "version", _require_non_empty_str(self.version, "version")
        )

    def to_dict(self) -> dict[str, Any]:
        return {"hash": self.hash, "version": self.version}


@dataclass(frozen=True, slots=True)
class NActReference:
    """An RFC-0001 testimony/evidence reference (D-6): ``hash`` / ``type``.

    Both fields are required non-empty strings. ``hash`` is treated as an **opaque**
    content-address token here (RFC-0001 D-6 references are generically
    content-addressed, and no CTO ruling fixes a testimony/evidence address grammar),
    and ``type`` is an opaque token. This model fetches, corroborates, resolves, and
    interprets nothing.
    """

    hash: str
    type: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "hash", _require_non_empty_str(self.hash, "hash"))
        object.__setattr__(self, "type", _require_non_empty_str(self.type, "type"))

    def to_dict(self) -> dict[str, Any]:
        return {"hash": self.hash, "type": self.type}


@dataclass(frozen=True, slots=True)
class NActAuthorityDemand:
    """The RFC-0001 ``authority_demand`` object (D-7).

    Holds the ``constraint_identifiers`` and ``boundary_identifiers`` the act asserts
    it requires, as immutable tuples of non-empty strings in **supplied order**.
    Identifiers are **not** deduplicated, sorted, merged, resolved against a
    Constitution, or checked for existence - any such cross-object rule belongs to
    later validation/verification. Both collections MAY be empty.
    """

    constraint_identifiers: Sequence[str] = ()
    boundary_identifiers: Sequence[str] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "constraint_identifiers",
            _freeze_str_tuple(self.constraint_identifiers, "constraint_identifiers"),
        )
        object.__setattr__(
            self,
            "boundary_identifiers",
            _freeze_str_tuple(self.boundary_identifiers, "boundary_identifiers"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "constraint_identifiers": list(self.constraint_identifiers),
            "boundary_identifiers": list(self.boundary_identifiers),
        }


@dataclass(frozen=True, slots=True)
class NAct:
    """An immutable RFC-0001 NAct - a demand for authority, not a grant.

    Carries the 13 RFC-0001 §4.2 fields as caller-supplied, structurally-validated
    claims: the content-addressed ``id`` (``na1:``) and ``issuer`` (``ik1:``); the
    format ``version`` and ``compiler_version``; the ``constitution_reference`` pin;
    optional ``testimony_reference`` / ``evidence_reference`` collections; the
    ``authority_demand``; the ``action_specification`` (an embedded
    :class:`ConstitutionalRequest`, D-8); the ``nonce``; the ``creation_time`` /
    ``expiration_time`` bounds; and the ``signature``.

    Construction validates field-local structure only (see the module docstring): it
    derives no identity, verifies no signature, resolves no reference, evaluates no
    demand, and renders no determination or score. ``creation_time`` MUST be strictly
    before ``expiration_time`` (RFC-0001 §4.2.10-11), the one RFC-mandated cross-field
    construction invariant.
    """

    id: str
    version: str
    issuer: str
    constitution_reference: NActConstitutionReference
    authority_demand: NActAuthorityDemand
    action_specification: ConstitutionalRequest
    nonce: str
    creation_time: str
    expiration_time: str
    signature: NActSignature
    compiler_version: str
    testimony_reference: Sequence[NActReference] = ()
    evidence_reference: Sequence[NActReference] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _require_na1(self.id, "id"))
        object.__setattr__(
            self, "version", _require_non_empty_str(self.version, "version")
        )
        object.__setattr__(self, "issuer", _require_ik1(self.issuer, "issuer"))
        if not isinstance(self.constitution_reference, NActConstitutionReference):
            raise TypeError(
                "constitution_reference must be a NActConstitutionReference, "
                f"got {type(self.constitution_reference).__name__}"
            )
        if not isinstance(self.authority_demand, NActAuthorityDemand):
            raise TypeError(
                "authority_demand must be a NActAuthorityDemand, "
                f"got {type(self.authority_demand).__name__}"
            )
        if not isinstance(self.action_specification, ConstitutionalRequest):
            raise TypeError(
                "action_specification must be a ConstitutionalRequest, "
                f"got {type(self.action_specification).__name__}"
            )
        object.__setattr__(self, "nonce", _require_nonce(self.nonce, "nonce"))
        object.__setattr__(
            self,
            "creation_time",
            _require_rfc3339_utc(self.creation_time, "creation_time"),
        )
        object.__setattr__(
            self,
            "expiration_time",
            _require_rfc3339_utc(self.expiration_time, "expiration_time"),
        )
        if _parse_rfc3339_utc(
            self.creation_time, "creation_time"
        ) >= _parse_rfc3339_utc(self.expiration_time, "expiration_time"):
            raise ValueError("creation_time must be strictly before expiration_time")
        if not isinstance(self.signature, NActSignature):
            raise TypeError(
                "signature must be a NActSignature, "
                f"got {type(self.signature).__name__}"
            )
        object.__setattr__(
            self,
            "compiler_version",
            _require_non_empty_str(self.compiler_version, "compiler_version"),
        )
        object.__setattr__(
            self,
            "testimony_reference",
            _freeze_object_tuple(
                self.testimony_reference, NActReference, "testimony_reference"
            ),
        )
        object.__setattr__(
            self,
            "evidence_reference",
            _freeze_object_tuple(
                self.evidence_reference, NActReference, "evidence_reference"
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "version": self.version,
            "issuer": self.issuer,
            "constitution_reference": self.constitution_reference.to_dict(),
            "testimony_reference": [ref.to_dict() for ref in self.testimony_reference],
            "evidence_reference": [ref.to_dict() for ref in self.evidence_reference],
            "authority_demand": self.authority_demand.to_dict(),
            "action_specification": self.action_specification.to_dict(),
            "nonce": self.nonce,
            "creation_time": self.creation_time,
            "expiration_time": self.expiration_time,
            "signature": self.signature.to_dict(),
            "compiler_version": self.compiler_version,
        }
