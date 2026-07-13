"""Private definition of canonical RFC-0003 Constitution serialization (RFC 8785 JCS).

This module produces the **deterministic canonical form** of an RFC-0003
:class:`Constitution` by reusing the shared RFC 8785 (JCS) foundation
(:mod:`intentics.runtime._internal.jcs`, policy ``jcs-rfc8785/1``). The same
constitution content always serializes to exactly the same bytes. It is the stable
substrate the Constitution content-address helper consumes, realizing RFC-0001 D-2 /
RFC-0003 OQ-7 for the Constitution artifact.

**This is a distinct artifact contract.** Per CTO Decision A (A1) the constitutional
core uses a *true* RFC 8785 JCS canonical form, which is **not** the Runtime's
``intentics-canonical-json/1`` policy used by the RFC-0008 ConstitutionPackage and the
ConstitutionalEvaluationRecord integrity chains. Those chains are a *different*
artifact family and are left byte-for-byte unchanged.

**It is only a re-encoding.** Canonicalization is **not** proof and **not**
validation: it does not digest, address, sign, attest, or verify anything; it does
not evaluate the constitution, parse or evaluate an opaque rule, interpret a weight,
resolve any reference, compute ``mu``/``xi``, or render a verdict. It is a pure,
faithful re-encoding of what :meth:`Constitution.to_dict` already holds, and it
mutates nothing. Identifiers are **not** deduplicated and invalid content is **not**
silently repaired.

This is a private module. Consumers must import the canonicalizer through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping

from intentics.runtime._internal.constitution import Constitution
from intentics.runtime._internal.jcs import (
    JCS_CANONICALIZATION_ID,
    JcsCanonicalizationError,
    canonicalize_jcs,
)
from intentics.runtime._internal.result import RuntimeErrorDetail

# The canonical-serialization policy this module reuses (the shared RFC 8785 JCS
# foundation). Kept as a module-level name for importers (the content-address helper)
# and the policy-distinctness tests. It is DISTINCT from ``intentics-canonical-json/1``.
_CANONICALIZATION_ID = JCS_CANONICALIZATION_ID

# Error codes carried on a ConstitutionCanonicalizationError.detail.
_CODE_INVALID_CONSTITUTION = "invalid_constitution"
_CODE_UNSERIALIZABLE = "unserializable_constitution"


class ConstitutionCanonicalizationError(Exception):
    """A structured error raised when a constitution cannot be canonicalized.

    This covers an input that is not a :class:`Constitution`, or a constitution whose
    ``to_dict`` content contains a value RFC 8785 cannot canonically serialize (a
    non-finite number, or an unsupported nested value type). The ``detail`` is a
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


class ConstitutionCanonicalizer:
    """Produces the deterministic RFC 8785 (JCS) canonical form of a Constitution.

    See the module docstring for the canonical-form policy (``jcs-rfc8785/1``). The
    canonicalizer holds no state; it is a pure function object that mutates nothing,
    reads no clock, resolves no reference, and consults no registry, network, or
    filesystem.
    """

    def canonicalize(self, constitution: Constitution) -> bytes:
        """Return the canonical UTF-8 JCS bytes of ``constitution``.

        The same constitution content always yields identical bytes, independent of
        mapping insertion order. The constitution and everything it holds are left
        unmodified.

        Raises:
            ConstitutionCanonicalizationError: if ``constitution`` is not a
                :class:`Constitution`, or its content is not canonically serializable.
        """
        if not isinstance(constitution, Constitution):
            raise ConstitutionCanonicalizationError(
                _CODE_INVALID_CONSTITUTION,
                "constitution must be a Constitution, "
                f"got {type(constitution).__name__}",
            )
        try:
            return canonicalize_jcs(constitution.to_dict())
        except JcsCanonicalizationError as exc:
            raise ConstitutionCanonicalizationError(
                _CODE_UNSERIALIZABLE,
                f"constitution is not canonically serializable: {exc}",
                details={"cause": exc.code},
            ) from exc
