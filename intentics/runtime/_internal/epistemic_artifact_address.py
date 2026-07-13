"""Private definition of the RFC-0012 opaque epistemic artifact content address.

This module computes the ``ea1:`` **content address** of an opaque epistemic artifact
(a testimony or evidence artifact, RFC-0002 §4.2.5/§4.2.6) as ratified by RFC-0012 §6.
The address is a pure, deterministic function of the artifact's canonical JSON form:
equal artifact content addresses identically, different content addresses distinctly,
and the artifact value is never mutated.

**Address construction (RFC-0012 R-2).**

1. canonicalize the opaque JSON artifact value with the shared RFC 8785 JCS primitive
   (:func:`canonicalize_jcs`, policy ``jcs-rfc8785/1``) - reused as a *canonicalization
   primitive*, never as the Constitution *address* grammar;
2. form the domain-separated preimage as the fixed ASCII domain tag with an explicit
   NUL terminator immediately followed by the JCS bytes:
   ``b"intentics:epistemic-artifact:v1\\x00"`` + ``jcs_bytes``;
3. compute the **SHA-256** digest of that preimage;
4. encode the 32-byte digest as **lowercase, unpadded RFC 4648 base32** (``a-z2-7``, no
   padding), with **no** multibase prefix and **no** multihash wrapping;
5. prepend the versioned scheme tag ``ea1:``.

Conceptually: ``ea1: + base32lower(sha256(domain_tag || jcs_bytes))``.

**Domain separation (RFC-0012 §1.3 / A-3).** This is a **third, distinct** address
family. It is NOT the Constitution address (``b`` + base32lower of a SHA2-256 multihash
over JCS bytes) and NOT the NAct/issuer-key ``na1:``/``ik1:`` grammar (bespoke tag over
a *raw* digest of *NAct* bytes). Its preimage is domain-tagged so an ``ea1:`` address
cannot collide with or be mistaken for another family. This module addresses only: it
digests as a step of addressing but signs nothing, resolves nothing, evaluates nothing,
and decides nothing.

``ea1:`` is a content-integrity address for an opaque epistemic artifact. It is not an
NAct identifier, Constitution identifier, issuer-key identifier, or general artifact
identifier.

This is a private module. Consumers must import through the public Runtime API
(``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import base64
import hashlib
from collections.abc import Mapping
from typing import Any

from intentics.runtime._internal.jcs import (
    JcsCanonicalizationError,
    canonicalize_jcs,
)
from intentics.runtime._internal.result import RuntimeErrorDetail

# The fixed ASCII domain-separation tag with an explicit NUL terminator (RFC-0012 §6).
# The terminator makes ``tag || jcs_bytes`` unambiguous. If this preimage ever changes,
# the version in the tag (and the ``ea1`` scheme tag) MUST change so old and new
# addresses differ.
_DOMAIN_TAG = b"intentics:epistemic-artifact:v1\x00"

# The versioned scheme tag. ``ea1`` is version 1 (RFC-0012 A-2).
_SCHEME = "ea1"
_ADDRESS_PREFIX = _SCHEME + ":"

# The hash family for this address version (RFC-0012 §6 step 3).
_HASH_ALGORITHM = "sha2-256"
_CANONICALIZATION = "jcs-rfc8785/1"

# The RFC 4648 lowercase base32 alphabet - the only characters a payload may contain.
_BASE32_LOWER_ALPHABET = frozenset("abcdefghijklmnopqrstuvwxyz234567")

# Error code carried on an EpistemicArtifactAddressError.detail.
_CODE_UNCANONICALIZABLE = "uncanonicalizable_artifact"


class EpistemicArtifactAddressError(Exception):
    """A structured error raised when an epistemic artifact address cannot be computed.

    This covers an opaque artifact value whose content RFC 8785 JCS cannot canonically
    serialize (a non-finite number, a non-string object key, or an unsupported nested
    value type). It does **not** cover a malformed *address string* - classifying an
    address string is :func:`classify_ea1_address`. The ``detail`` is a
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


class EpistemicArtifactContentAddresser:
    """Computes the RFC-0012 ``ea1:`` content address of an opaque JSON artifact value.

    A pure function object: it holds no mutable state, reads no clock, opens no file,
    touches no network, mutates nothing, and returns the same address for equal artifact
    content (independent of mapping insertion order, per JCS). It addresses only - it
    neither resolves, evaluates, signs, nor decides.
    """

    __slots__ = ()

    def address(self, artifact: Any) -> str:
        """Return the ``ea1:`` content address of an opaque JSON ``artifact`` value.

        ``artifact`` MUST be a JSON data-model value (``None``, ``bool``, finite number,
        ``str``, sequence, or string-keyed mapping of those). The artifact is left
        unmodified.

        Raises:
            EpistemicArtifactAddressError: if ``artifact`` is not canonically
                serializable under RFC 8785 JCS.
        """
        try:
            canonical = canonicalize_jcs(artifact)
        except JcsCanonicalizationError as exc:
            raise EpistemicArtifactAddressError(
                _CODE_UNCANONICALIZABLE,
                f"epistemic artifact is not canonically serializable: {exc}",
                details={"cause": exc.code},
            ) from exc
        digest = hashlib.sha256(_DOMAIN_TAG + canonical).digest()
        payload = base64.b32encode(digest).decode("ascii").rstrip("=").lower()
        return _ADDRESS_PREFIX + payload


# Address-string classification (RFC-0012 A-1/A-2). Returned values are a closed set.
ADDRESS_VALID = "valid"
ADDRESS_MALFORMED = "malformed"
ADDRESS_UNSUPPORTED_VERSION = "unsupported_version"


def classify_ea1_address(value: object) -> str:
    """Classify an address string as an ``ea1:`` address (RFC-0012 A-1/A-2).

    Returns :data:`ADDRESS_VALID` for a well-formed, supported ``ea1:`` address;
    :data:`ADDRESS_UNSUPPORTED_VERSION` for a recognized ``ea``-family address of an
    unsupported version (e.g. ``ea2:...``); and :data:`ADDRESS_MALFORMED` for anything
    else (not a string, no scheme, wrong scheme family, or an invalid payload).
    """
    if not isinstance(value, str) or ":" not in value:
        return ADDRESS_MALFORMED
    scheme, _, payload = value.partition(":")
    # Recognized ``ea``-family scheme: ``ea`` followed by a decimal version.
    if len(scheme) >= 3 and scheme[:2] == "ea" and scheme[2:].isdigit():
        if scheme != _SCHEME:
            return ADDRESS_UNSUPPORTED_VERSION
        if not payload or any(ch not in _BASE32_LOWER_ALPHABET for ch in payload):
            return ADDRESS_MALFORMED
        return ADDRESS_VALID
    return ADDRESS_MALFORMED


def _require_ea1_address(value: object, field_name: str) -> str:
    """Validate an RFC-0012 ``ea1:`` epistemic artifact address string.

    Returns the address unchanged when it is a well-formed, supported ``ea1:`` address
    (the ``ea1:`` scheme tag over a lowercase, unpadded RFC 4648 base32 payload). Raises
    :class:`ValueError` for anything else: a Constitution ``b…`` multibase/multihash
    address, an unsupported ``ea``-family version (e.g. ``ea2:``), an uppercase, padded,
    aliased, or wrapper-bearing payload, or a non-string. It classifies the address
    *string* only (via :func:`classify_ea1_address`); it does **not** resolve,
    recompute, or hash the artifact.

    This is the RFC-0012 key grammar for the ``resolved_testimony`` /
    ``resolved_evidence`` context collections — deliberately domain-separated from the
    Constitution address grammar, which such collections must **not** reuse.
    """
    classification = classify_ea1_address(value)
    if classification == ADDRESS_VALID and isinstance(value, str):
        return value
    if classification == ADDRESS_UNSUPPORTED_VERSION:
        raise ValueError(
            f"{field_name} must be a supported RFC-0012 'ea1:' epistemic artifact "
            f"address; got an unsupported ea-family version: {value!r}"
        )
    raise ValueError(
        f"{field_name} must be an RFC-0012 'ea1:' epistemic artifact address "
        f"(the 'ea1:' scheme over a lowercase unpadded base32 payload), got {value!r}"
    )
