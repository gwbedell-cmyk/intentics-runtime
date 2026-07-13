"""Private definition of RFC-0002 trusted-Constitution resolution and integrity.

This module implements the RFC-0002 §5 **resolve-constitution** observation: given an
NAct's ``constitution_reference`` ``{hash, version}`` and a LegitimacyContext, it
selects the referenced Constitution from ``legitimacy_context.trusted_constitutions``
and confirms it is admissible. It is the prerequisite a *future* Verifier's D3 stage
(RFC-0004) needs before it can evaluate any constitution; this sprint supplies the
resolution, **not** the verifier, and evaluates nothing (no predicate, no verdict, no
score, no determination).

**Closure and determinism.** Resolution draws **only** on the supplied context
(RFC-0002 OM-2, INV-3/INV-9): it performs no network, filesystem, registry, or
environment access, reads no clock, and mutates nothing. The same
``(context, reference)`` yields the same :class:`ConstitutionResolution` (INV-7).

**The procedure (RFC-0002 §5, INV-5).**

1. Look up ``reference.hash`` as a key in ``trusted_constitutions``. Absent ->
   ``NOT_FOUND`` (the constitution is unobservable; RFC-0001 -> *unverifiable*).
2. Deserialize the opaque artifact into a typed :class:`Constitution`
   (:meth:`Constitution.from_dict`, strict closed schema). Malformed ->
   ``MALFORMED_ARTIFACT``.
3. **Content integrity (OM-5/INV-5):** recompute the constitution's content address
   and confirm it equals ``reference.hash``. A mismatch -> ``INTEGRITY_FAILURE``; the
   artifact is treated as absent, never silently trusted by its map key.
4. **Version pin (VS-1/VS-3):** confirm ``constitution.version`` equals
   ``reference.version``. A mismatch -> ``VERSION_MISMATCH``; no silent substitution.
5. Otherwise -> ``RESOLVED`` with the integrity-verified, version-matched Constitution.

Because ``trusted_constitutions`` is a map keyed by content address, a given ``hash``
resolves to at most one artifact: "multiple matches" is not representable, and duplicate
entries under one address cannot occur.

This is a private module. Consumers must import these types through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from enum import Enum
from typing import Any

from intentics.runtime._internal.constitution import Constitution
from intentics.runtime._internal.constitution_content_address import (
    ConstitutionContentAddresser,
    ConstitutionContentAddressError,
)
from intentics.runtime._internal.legitimacy_context import (
    LegitimacyContext,
    _thaw_json,
)
from intentics.runtime._internal.nact import NActConstitutionReference
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_str_mapping,
    _require_non_empty_str,
)


class ConstitutionResolutionStatus(Enum):
    """The outcome category of resolving a Constitution from a context (RFC-0002 §5).

    The vocabulary is closed. ``RESOLVED`` is the only affirmative outcome; the four
    others are distinct, non-affirmative reasons a reference did not resolve to a
    trusted, integral, version-matched Constitution. None is a constitutional verdict.
    """

    RESOLVED = "resolved"
    NOT_FOUND = "not_found"
    MALFORMED_ARTIFACT = "malformed_artifact"
    INTEGRITY_FAILURE = "integrity_failure"
    VERSION_MISMATCH = "version_mismatch"


@dataclass(frozen=True, slots=True)
class ConstitutionResolutionReason:
    """A structured, machine-readable reason for a non-``RESOLVED`` outcome.

    ``code`` and ``message`` are required strings; ``details`` is an optional
    string-to-string map (e.g. the recomputed address for an integrity failure). This
    module attaches no meaning to any particular ``code``; it only checks the reason is
    well-formed data.
    """

    code: str
    message: str
    details: Mapping[str, str] = dataclass_field(default_factory=lambda: _EMPTY_STR_MAP)

    def __post_init__(self) -> None:
        object.__setattr__(self, "code", _require_non_empty_str(self.code, "code"))
        object.__setattr__(
            self, "message", _require_non_empty_str(self.message, "message")
        )
        object.__setattr__(
            self, "details", _freeze_str_mapping(self.details, "details")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "details": dict(self.details),
        }


@dataclass(frozen=True, slots=True)
class ConstitutionResolution:
    """The immutable result of resolving a Constitution reference against a context.

    It echoes the queried ``reference_hash`` / ``reference_version`` and records the
    ``status``. On ``RESOLVED`` it carries the integrity-verified, version-matched
    ``constitution`` and no ``reason``; on any non-``RESOLVED`` status it carries a
    structured ``reason`` and no ``constitution``. It is representation only: it
    makes no constitutional decision.
    """

    status: ConstitutionResolutionStatus
    reference_hash: str
    reference_version: str
    constitution: Constitution | None = None
    reason: ConstitutionResolutionReason | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.status, ConstitutionResolutionStatus):
            raise TypeError(
                "status must be a ConstitutionResolutionStatus, "
                f"got {type(self.status).__name__}"
            )
        object.__setattr__(
            self,
            "reference_hash",
            _require_non_empty_str(self.reference_hash, "reference_hash"),
        )
        object.__setattr__(
            self,
            "reference_version",
            _require_non_empty_str(self.reference_version, "reference_version"),
        )
        if self.constitution is not None and not isinstance(
            self.constitution, Constitution
        ):
            raise TypeError(
                "constitution must be a Constitution or None, "
                f"got {type(self.constitution).__name__}"
            )
        if self.reason is not None and not isinstance(
            self.reason, ConstitutionResolutionReason
        ):
            raise TypeError(
                "reason must be a ConstitutionResolutionReason or None, "
                f"got {type(self.reason).__name__}"
            )

        resolved = self.status is ConstitutionResolutionStatus.RESOLVED
        # A RESOLVED result carries the constitution and no reason; a non-RESOLVED
        # result carries a reason and no constitution.
        if resolved and self.constitution is None:
            raise ValueError("a RESOLVED result must carry a constitution")
        if not resolved and self.constitution is not None:
            raise ValueError("a non-RESOLVED result must not carry a constitution")
        if resolved and self.reason is not None:
            raise ValueError("a RESOLVED result must not carry a reason")
        if not resolved and self.reason is None:
            raise ValueError("a non-RESOLVED result must carry a reason")

    @property
    def resolved(self) -> bool:
        """True iff the reference resolved to a trusted, integral, matched form."""
        return self.status is ConstitutionResolutionStatus.RESOLVED

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "reference_hash": self.reference_hash,
            "reference_version": self.reference_version,
            "constitution": (
                None if self.constitution is None else self.constitution.to_dict()
            ),
            "reason": None if self.reason is None else self.reason.to_dict(),
        }


class TrustedConstitutionResolver:
    """Resolves an NAct's Constitution reference against a LegitimacyContext.

    A pure, stateless function object. It holds only a
    :class:`ConstitutionContentAddresser` (itself pure) used to recompute an artifact's
    content address for the RFC-0002 INV-5 integrity check. It performs no I/O, reads no
    clock, mutates nothing, and evaluates no constitution.
    """

    def __init__(self, addresser: ConstitutionContentAddresser | None = None) -> None:
        self._addresser = addresser or ConstitutionContentAddresser()

    def resolve(
        self,
        legitimacy_context: LegitimacyContext,
        constitution_reference: NActConstitutionReference,
    ) -> ConstitutionResolution:
        """Resolve ``constitution_reference`` against the context (RFC-0002 §5)."""
        if not isinstance(legitimacy_context, LegitimacyContext):
            raise TypeError(
                "legitimacy_context must be a LegitimacyContext, "
                f"got {type(legitimacy_context).__name__}"
            )
        if not isinstance(constitution_reference, NActConstitutionReference):
            raise TypeError(
                "constitution_reference must be a NActConstitutionReference, "
                f"got {type(constitution_reference).__name__}"
            )

        ref_hash = constitution_reference.hash
        ref_version = constitution_reference.version
        trusted = legitimacy_context.trusted_constitutions

        if ref_hash not in trusted:
            return self._unresolved(
                ConstitutionResolutionStatus.NOT_FOUND,
                ref_hash,
                ref_version,
                "no trusted constitution is keyed by the referenced content address",
            )

        artifact = _thaw_json(trusted[ref_hash])
        try:
            constitution = Constitution.from_dict(artifact)
        except (ValueError, TypeError) as exc:
            return self._unresolved(
                ConstitutionResolutionStatus.MALFORMED_ARTIFACT,
                ref_hash,
                ref_version,
                "the trusted constitution artifact is not a well-formed Constitution",
                {"cause": str(exc)},
            )

        try:
            computed_address = self._addresser.address(constitution).address
        except ConstitutionContentAddressError as exc:
            return self._unresolved(
                ConstitutionResolutionStatus.INTEGRITY_FAILURE,
                ref_hash,
                ref_version,
                "the trusted constitution artifact could not be content-addressed",
                {"cause": str(exc)},
            )

        if computed_address != ref_hash:
            return self._unresolved(
                ConstitutionResolutionStatus.INTEGRITY_FAILURE,
                ref_hash,
                ref_version,
                "the artifact does not hash to its referenced content address (OM-5)",
                {"computed_address": computed_address},
            )

        if constitution.version != ref_version:
            return self._unresolved(
                ConstitutionResolutionStatus.VERSION_MISMATCH,
                ref_hash,
                ref_version,
                "the resolved constitution's version does not match the reference",
                {"resolved_version": constitution.version},
            )

        return ConstitutionResolution(
            status=ConstitutionResolutionStatus.RESOLVED,
            reference_hash=ref_hash,
            reference_version=ref_version,
            constitution=constitution,
        )

    @staticmethod
    def _unresolved(
        status: ConstitutionResolutionStatus,
        reference_hash: str,
        reference_version: str,
        message: str,
        details: Mapping[str, str] | None = None,
    ) -> ConstitutionResolution:
        return ConstitutionResolution(
            status=status,
            reference_hash=reference_hash,
            reference_version=reference_version,
            reason=ConstitutionResolutionReason(
                code=status.value,
                message=message,
                details=_EMPTY_STR_MAP if details is None else details,
            ),
        )
