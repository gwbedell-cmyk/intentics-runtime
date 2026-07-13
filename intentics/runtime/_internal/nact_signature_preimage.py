"""Private definition of the RFC-0001 NAct signature preimage (Sprint 74c-1).

This module constructs the exact byte sequence an NAct's ``signature.value`` is
computed over and MUST verify against (RFC-0001 §4.2.12, §4.3 / D-2): the RFC 8785
(JCS) canonical serialization of **all NAct fields except ``signature``** — which
**includes** ``id`` and ``nonce``. It is the second, distinct canonical preimage of an
NAct:

* the **id** preimage (``NActIdentifierDeriver``) is JCS of all fields *minus ``id`` and
  ``signature``* (D-3);
* the **signature** preimage (this module) is JCS of all fields *minus ``signature``*
  only.

Confusing the two would verify a signature over the wrong bytes, so they are kept
separate and explicit. There is **no domain-separation tag**: the NAct signature
preimage is plain JCS of the field object, exactly as RFC-0001 §4.3 fixes (unlike the
domain-tagged ``ea1:`` epistemic-artifact preimage of RFC-0012, a different artifact
family).

This is a **pure, non-adjudicating prerequisite**. It builds bytes; it does **not**
verify a signature, decode or check a key, recognize an issuer, resolve anything, or
render any determination. Signature verification is the injected callable's job in the
DirectVerifier (Sprint 74c-2). It reads no clock, performs no I/O, and mutates nothing.

This is a private module. Consumers must import through the public Runtime API
(``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping

from intentics.runtime._internal.jcs import (
    JcsCanonicalizationError,
    canonicalize_jcs,
)
from intentics.runtime._internal.nact import NAct
from intentics.runtime._internal.result import RuntimeErrorDetail

# The one field excluded from the signature preimage (RFC-0001 §4.3): the signature
# itself. Everything else — including ``id`` and ``nonce`` — is covered.
_SIGNATURE_PREIMAGE_EXCLUDED_FIELD = "signature"

# Error codes carried on an NActSignaturePreimageError.detail.
_CODE_INVALID_NACT = "invalid_nact"
_CODE_CANONICALIZATION_FAILED = "canonicalization_failed"


class NActSignaturePreimageError(Exception):
    """A structured error raised when the signature preimage cannot be constructed.

    This covers an input that is not an :class:`NAct`, or an NAct whose field object
    cannot be JCS-canonicalized. The ``detail`` is a :class:`RuntimeErrorDetail`.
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


class NActSignaturePreimageDeriver:
    """Builds the RFC-0001 §4.3 canonical signature preimage of an NAct.

    A pure function object: it holds no state, reads no clock, opens no file, touches no
    network, mutates no NAct, and returns identical bytes for equal NAct content. It
    constructs the bytes a signature is verified over; it verifies nothing.
    """

    __slots__ = ()

    def signature_projection(self, nact: NAct) -> dict[str, object]:
        """Return the signature-preimage projection: NAct fields minus ``signature``.

        The projection **includes** ``id`` and ``nonce`` (RFC-0001 §4.3). ``to_dict()``
        returns fresh structures, so the NAct is neither aliased nor mutated.
        """
        if not isinstance(nact, NAct):
            raise NActSignaturePreimageError(
                _CODE_INVALID_NACT, f"nact must be a NAct, got {type(nact).__name__}"
            )
        return {
            key: value
            for key, value in nact.to_dict().items()
            if key != _SIGNATURE_PREIMAGE_EXCLUDED_FIELD
        }

    def preimage(self, nact: NAct) -> bytes:
        """Return the canonical RFC 8785 (JCS) bytes the ``signature`` is computed over.

        Raises:
            NActSignaturePreimageError: if ``nact`` is not an :class:`NAct`, or one of
                its field objects is not canonically serializable.
        """
        projection = self.signature_projection(nact)
        try:
            return canonicalize_jcs(projection)
        except JcsCanonicalizationError as exc:
            raise NActSignaturePreimageError(
                _CODE_CANONICALIZATION_FAILED,
                f"could not canonicalize the NAct signature preimage: {exc}",
                details={"cause": exc.code},
            ) from exc
