"""Private definition of the RFC-0003 Constitution content address.

This module computes the **content address** an NAct's ``constitution_reference.hash``
pins (RFC-0001 §4.2.4, RFC-0003 §3.1) for an RFC-0003 :class:`Constitution`. The address
is a pure, deterministic function of the constitution's canonical form: equal
constitutions address identically, semantically different constitutions address
distinctly, and the constitution is never mutated.

**Address construction (CTO ruling Q1c / Q2).** The address form resolves the RFC's
internal tension - §4.2.4 requires *multibase base32*, Decision D-5 requires a
*multihash* - by honoring **both**:

1. canonicalize the Constitution with true RFC 8785 JCS
   (:class:`ConstitutionCanonicalizer`);
2. compute the **SHA-256** digest of the canonical bytes;
3. wrap the 32-byte digest as a **SHA2-256 multihash** (code ``0x12``, length ``0x20``,
   then the digest) - self-describing, so the hash algorithm is not baked implicitly
   into the address;
4. encode the *complete multihash bytes* with **multibase base32lower** - the RFC 4648
   lowercase alphabet (``a-z2-7``), **no padding**, with the required leading multibase
   ``b`` prefix.

Conceptually: ``b + base32lower(multihash_sha2_256(jcs_constitution_bytes))``.

**Scope discipline (Sprint 66).** This helper is **Constitution-specific**. It does
**not** define, and MUST NOT be generalized into, the NAct ``na1:`` or issuer-key
``ik1:`` schemes (RFC-0001 D-3 / D-4), which are bespoke scheme tags with a different
(raw-digest, unprefixed) payload and are built with the NAct in a later sprint. It does
**not** introduce a ``constitution:`` prefix (none exists in the RFC). The multihash /
base32lower helpers below are private and narrowly scoped to this address; they are not
a public general-purpose address API. This module addresses only; it digests as a step
of addressing but signs nothing, manifests nothing, resolves nothing, evaluates nothing,
and decides nothing.

This is a private module. Consumers must import the addresser through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import base64
import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from intentics.runtime._internal.constitution import Constitution
from intentics.runtime._internal.constitution_canonicalization import (
    _CANONICALIZATION_ID,
    ConstitutionCanonicalizationError,
    ConstitutionCanonicalizer,
)
from intentics.runtime._internal.result import RuntimeErrorDetail
from intentics.runtime._internal.validation import _require_non_empty_str

# The hash family and its multihash coding for this address version (CTO ruling Q2).
_HASH_ALGORITHM = "sha2-256"
_MULTIHASH_CODE = 0x12  # SHA2-256, per the multicodec/multihash table.
_DIGEST_LENGTH = 0x20  # 32 bytes.

# Multibase: base32lower is signalled by a leading lowercase ``b`` (CTO ruling Q2).
_MULTIBASE_PREFIX = "b"
# The RFC 4648 lowercase base32 alphabet - the only characters a payload may contain.
_BASE32_LOWER_ALPHABET = frozenset("abcdefghijklmnopqrstuvwxyz234567")

# Error codes carried on a ConstitutionContentAddressError.detail.
_CODE_INVALID_CONSTITUTION = "invalid_constitution"
_CODE_CANONICALIZATION_FAILED = "canonicalization_failed"


def _sha2_256_multihash(digest: bytes) -> bytes:
    """Wrap a 32-byte SHA-256 ``digest`` as a self-describing SHA2-256 multihash."""
    return bytes([_MULTIHASH_CODE, _DIGEST_LENGTH]) + digest


def _multibase_base32lower(data: bytes) -> str:
    """Return ``data`` in multibase base32lower: ``b`` + unpadded lowercase base32."""
    encoded = base64.b32encode(data).decode("ascii").rstrip("=").lower()
    return _MULTIBASE_PREFIX + encoded


class ConstitutionContentAddressError(Exception):
    """A structured error raised when a Constitution content address cannot be built.

    This covers an input that is not a :class:`Constitution`, or a failure to obtain
    the canonical form the address is computed over. The ``detail`` is a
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


@dataclass(frozen=True, slots=True)
class ConstitutionContentAddress:
    """The multibase base32lower / SHA2-256-multihash content address of a Constitution.

    It carries the constitution identity (``identifier`` / ``version``), the ``address``
    itself (``b`` + unpadded lowercase base32 of the SHA2-256 multihash), and the
    provenance needed to reproduce it: the ``hash_algorithm`` (``sha2-256``), its
    ``multihash_code`` (``0x12``) and ``digest_length`` (``32``), and the
    ``canonicalization`` policy the address was computed against (``jcs-rfc8785/1``). It
    is an address and nothing more: no signature, manifest, verdict, or decision.
    """

    identifier: str
    version: str
    address: str
    hash_algorithm: str
    multihash_code: int
    digest_length: int
    canonicalization: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identifier", _require_non_empty_str(self.identifier, "identifier")
        )
        object.__setattr__(
            self, "version", _require_non_empty_str(self.version, "version")
        )
        object.__setattr__(
            self, "address", _require_non_empty_str(self.address, "address")
        )
        object.__setattr__(
            self,
            "hash_algorithm",
            _require_non_empty_str(self.hash_algorithm, "hash_algorithm"),
        )
        object.__setattr__(
            self,
            "canonicalization",
            _require_non_empty_str(self.canonicalization, "canonicalization"),
        )
        if not isinstance(self.multihash_code, int) or isinstance(
            self.multihash_code, bool
        ):
            raise TypeError("multihash_code must be an int")
        if not isinstance(self.digest_length, int) or isinstance(
            self.digest_length, bool
        ):
            raise TypeError("digest_length must be an int")
        # The address is multibase base32lower: a leading ``b`` then unpadded lowercase
        # base32. No uppercase, no ``=`` padding, no other multibase prefix.
        if self.address[:1] != _MULTIBASE_PREFIX:
            raise ValueError(
                "address must begin with the multibase base32lower prefix 'b'"
            )
        payload = self.address[1:]
        if not payload or any(ch not in _BASE32_LOWER_ALPHABET for ch in payload):
            raise ValueError(
                "address payload must be non-empty unpadded lowercase base32 (a-z2-7)"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "version": self.version,
            "address": self.address,
            "hash_algorithm": self.hash_algorithm,
            "multihash_code": self.multihash_code,
            "digest_length": self.digest_length,
            "canonicalization": self.canonicalization,
        }


class ConstitutionContentAddresser:
    """Computes a :class:`ConstitutionContentAddress` for a Constitution.

    It obtains the RFC 8785 JCS canonical bytes, SHA-256 digests them, wraps the digest
    as a SHA2-256 multihash, and multibase base32lower-encodes the result (CTO ruling
    Q1c / Q2). It holds no mutable state and is a pure function object; it mutates
    nothing and neither manifests, signs, attests, verifies, resolves, evaluates, nor
    decides.
    """

    def __init__(self) -> None:
        self._canonicalizer = ConstitutionCanonicalizer()

    def address(self, constitution: Constitution) -> ConstitutionContentAddress:
        """Return the content address of ``constitution``.

        The same constitution content always yields the same address. The constitution
        and everything it holds are left unmodified.

        Raises:
            ConstitutionContentAddressError: if ``constitution`` is not a
                :class:`Constitution`, or its canonical form cannot be produced.
        """
        if not isinstance(constitution, Constitution):
            raise ConstitutionContentAddressError(
                _CODE_INVALID_CONSTITUTION,
                "constitution must be a Constitution, "
                f"got {type(constitution).__name__}",
            )
        try:
            canonical = self._canonicalizer.canonicalize(constitution)
        except ConstitutionCanonicalizationError as exc:
            raise ConstitutionContentAddressError(
                _CODE_CANONICALIZATION_FAILED,
                f"could not canonicalize constitution for addressing: {exc}",
                details={"cause": exc.code},
            ) from exc

        digest = hashlib.sha256(canonical).digest()
        multihash = _sha2_256_multihash(digest)
        address = _multibase_base32lower(multihash)
        return ConstitutionContentAddress(
            identifier=constitution.identifier,
            version=constitution.version,
            address=address,
            hash_algorithm=_HASH_ALGORITHM,
            multihash_code=_MULTIHASH_CODE,
            digest_length=_DIGEST_LENGTH,
            canonicalization=_CANONICALIZATION_ID,
        )
