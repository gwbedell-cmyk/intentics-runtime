"""Private definition of the RFC-0004 VerificationResult object model.

This module defines the immutable record a *future* Verifier returns from
``verify(NAct, LegitimacyContext) -> VerificationResult`` (RFC-0004 §3, §5). It is a
**represent-only** object model: it holds the result *values a verification attempt
produced* and validates only their local structure and the cross-field consistency
RFC-0004 makes normative. It runs **no** verification. It does not recompute the NAct
``id`` or issuer-key ``id``, verify a signature, resolve or inspect the applicable
constitution, compare any reference, bind a rule, evaluate a constraint/boundary/
requirement, resolve authority, evaluate trust, compute ``μ``/``ξ``, derive the
determination, read a clock, or authorize execution (all Verifier behavior, RFC-0004
§4-§6-§8, deferred to Sprint 74+). Every value is caller-supplied.

**The RFC-0004 §5 result contract.** A VerificationResult carries exactly:

- ``determination`` - one of the six RFC-0001 §5 determinations (§5.1);
- ``valid`` - a boolean that is ``true`` iff ``determination`` is *valid* (§5.2);
- ``legitimacy_score`` (``μ``) and ``coherence_score`` (``ξ``) - each an exact rational
  in ``[0, 1]`` or ``null`` (§5.3/§5.4, §6.5);
- ``reasons`` and ``warnings`` - ordered lists of structured entries (§5.5/§5.6);
- ``timestamp`` - the context's RFC 3339 UTC verification time (§5.7);
- ``verifier_version`` - a provenance version token (§5.8);
- ``nact_id`` / ``context_identifier`` / ``constitution`` - provenance (§5.9).

RFC-0004 does **not** embed per-axis verification outcomes (signature, identity,
authority, trust, per-constraint/-boundary/-requirement results) in the result: whether
a result carries the per-component outcomes is **OQ-7, open**, so none are modeled here.

**Normative cross-field invariants (validated, never computed).** RFC-0004 states these
as ``MUST``; like the ``RuntimeResult`` envelope's status/error consistency, this object
validates them over the *supplied* fields and computes nothing:

- CF-1 (§5.2, INV-4): ``valid`` equals ``determination is VALID``;
- CF-2 (§6.3, INV-5): ``μ`` and ``ξ`` are both present iff
  ``determination ∈ {valid, invalid}`` and both ``null`` otherwise (a withheld score is
  ``null``, never a fabricated ``0``);
- CF-3 (SC-3, narrowed): a *valid* determination carries ``μ = 1`` and ``ξ = 1``; an
  *invalid* determination carries ``μ < 1`` **or** ``ξ < 1`` **when its invalidity
  arises from a failed constitutional grant**. Invalidity that arises *solely* from
  **replay** (a consumed nonce) is orthogonal to ``μ``/``ξ`` and MAY carry ``μ = ξ = 1``
  - permitted only when both scores are ``1`` and the canonical replay reason
  (``REPLAY_INVALIDITY_REASON``) is present;
- CF-4 (§5.5): ``reasons`` is non-empty for any non-*valid* determination.

None of these *derive* one field from another - the determination and both scores are
independently supplied; construction only rejects combinations RFC-0004 forbids.

**Security.** A VerificationResult is declarative data only: closed-vocabulary tokens,
exact integers, RFC 3339 text, and inert string reasons. It carries no code, callable,
or arbitrary runtime object, and construction/serialization touch no clock, file,
network, or dynamic-execution surface.

This is a private module. Consumers must import these types through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from enum import Enum
from math import gcd
from typing import Any

from intentics.runtime._internal.constitution_content_address import (
    ConstitutionContentAddress,
)
from intentics.runtime._internal.nact import _require_na1, _require_rfc3339_utc
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _require_non_empty_str,
)


class VerificationDetermination(Enum):
    """One of the six RFC-0001 §5 determinations a Verifier may render (RFC-0004 §5.1).

    A determination is a *finding*, not a grant: only ``VALID`` may ever be treated as
    an authorization (RFC-0004 INV-4, §2.4), and even then execution is out of scope.
    The vocabulary is closed; no other token is a valid determination.
    """

    VALID = "valid"
    INVALID = "invalid"
    EXPIRED = "expired"
    REVOKED = "revoked"
    TAMPERED = "tampered"
    UNVERIFIABLE = "unverifiable"


# The determinations in which an authentic NAct was actually adjudicated against its
# constitution, and thus the only ones that carry (non-null) scores (RFC-0004 §6.3).
_SCORED_DETERMINATIONS = frozenset(
    {VerificationDetermination.VALID, VerificationDetermination.INVALID}
)

# The canonical reason code for replay/consumed-nonce invalidity (RFC-0004 §4.3, D6).
# Replay is a post-adjudication *execution-validity* failure orthogonal to mu/xi, so an
# *invalid* result whose invalidity is *solely* replay may legitimately carry mu = xi =
# 1 (SC-3 narrowing, CTO ruling). This exact code is the only one that exempts an
# invalid result from the "mu < 1 or xi < 1" guard (CF-3), only when both scores are 1.
REPLAY_INVALIDITY_REASON = "nonce_replayed"


@dataclass(frozen=True, slots=True)
class VerificationScore:
    """An exact rational in ``[0, 1]`` as a reduced fraction (RFC-0004 §6.5).

    The normative representation of ``μ``/``ξ`` is a reduced fraction ``{num, den}``
    with ``den > 0``, ``gcd(num, den) = 1``, and ``0 <= num <= den`` - so ``1`` is
    ``{num: 1, den: 1}`` and ``0`` is ``{num: 0, den: 1}``. An exact rational avoids the
    binary-floating-point nondeterminism CRL §12 forbids. This value object stores a
    supplied reduced fraction and validates it structurally; it computes no score and
    performs no arithmetic beyond checking the fraction is already in lowest terms.
    """

    num: int
    den: int

    def __post_init__(self) -> None:
        for name in ("num", "den"):
            value = getattr(self, name)
            # bool is a subclass of int; a boolean is not a numerator/denominator.
            if not isinstance(value, int) or isinstance(value, bool):
                raise TypeError(f"{name} must be an int, got {type(value).__name__}")
        if self.den <= 0:
            raise ValueError(f"den must be positive, got {self.den}")
        if self.num < 0:
            raise ValueError(f"num must be non-negative, got {self.num}")
        if self.num > self.den:
            raise ValueError(
                f"score must be within [0, 1]: num ({self.num}) exceeds den "
                f"({self.den})"
            )
        if gcd(self.num, self.den) != 1:
            raise ValueError(
                f"score must be a reduced fraction, got {self.num}/{self.den}"
            )

    def is_one(self) -> bool:
        """Whether this exact rational equals ``1`` (``num == den``, i.e. ``1/1``)."""
        return self.num == self.den

    def to_dict(self) -> dict[str, Any]:
        return {"num": self.num, "den": self.den}


@dataclass(frozen=True, slots=True)
class VerificationReason:
    """A structured, machine-readable reason or warning entry (RFC-0004 §5.5/§5.6).

    A *reason* names an element responsible for a determination (the failing condition,
    or a violated constraint / exceeded boundary / unmet requirement, RFC-0004 §4.3);
    the same structure carries a non-decisive *warning*. ``code`` and ``message`` are
    required strings; ``details`` is an optional string-to-string map. The concrete
    reason/warning code taxonomy is RFC-0004 **OQ-4, open**; this type, like the other
    Runtime structured reasons, attaches no meaning to any particular code.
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
class VerificationResult:
    """The immutable RFC-0004 §5 record of one verification judgement.

    It states a single ``determination``, the ``valid`` boolean projection of it, the
    ``legitimacy_score`` (``μ``) and ``coherence_score`` (``ξ``) where they apply, the
    ordered ``reasons`` and ``warnings``, the observed ``timestamp``, and the
    provenance (``verifier_version``, ``nact_id``, ``context_identifier``, and - when a
    constitution was resolved - ``constitution``) needed to reproduce it (§5, INV-8).

    It is **represent-only**: every value is caller-supplied, and construction validates
    only local structure and the RFC-0004 normative cross-field invariants CF-1…CF-4
    (module docstring) over those supplied values. It runs no verification, resolves no
    constitution, evaluates nothing, derives no determination, computes no score, and
    reads no clock. The determination and both scores are independent inputs; the checks
    reject RFC-forbidden combinations but compute no field from another.
    """

    determination: VerificationDetermination
    valid: bool
    legitimacy_score: VerificationScore | None
    coherence_score: VerificationScore | None
    reasons: Sequence[VerificationReason]
    timestamp: str
    verifier_version: str
    nact_id: str
    context_identifier: str
    warnings: Sequence[VerificationReason] = ()
    constitution: ConstitutionContentAddress | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.determination, VerificationDetermination):
            raise TypeError(
                "determination must be a VerificationDetermination, "
                f"got {type(self.determination).__name__}"
            )
        if not isinstance(self.valid, bool):
            raise TypeError(f"valid must be a bool, got {type(self.valid).__name__}")
        for name in ("legitimacy_score", "coherence_score"):
            value = getattr(self, name)
            if value is not None and not isinstance(value, VerificationScore):
                raise TypeError(
                    f"{name} must be a VerificationScore or None, "
                    f"got {type(value).__name__}"
                )
        object.__setattr__(
            self,
            "reasons",
            _freeze_object_tuple(self.reasons, VerificationReason, "reasons"),
        )
        object.__setattr__(
            self,
            "warnings",
            _freeze_object_tuple(self.warnings, VerificationReason, "warnings"),
        )
        object.__setattr__(
            self, "timestamp", _require_rfc3339_utc(self.timestamp, "timestamp")
        )
        object.__setattr__(
            self,
            "verifier_version",
            _require_non_empty_str(self.verifier_version, "verifier_version"),
        )
        object.__setattr__(self, "nact_id", _require_na1(self.nact_id, "nact_id"))
        object.__setattr__(
            self,
            "context_identifier",
            _require_non_empty_str(self.context_identifier, "context_identifier"),
        )
        if self.constitution is not None and not isinstance(
            self.constitution, ConstitutionContentAddress
        ):
            raise TypeError(
                "constitution must be a ConstitutionContentAddress or None, "
                f"got {type(self.constitution).__name__}"
            )

        self._check_cross_field_invariants()

    def _check_cross_field_invariants(self) -> None:
        """Validate the RFC-0004 normative cross-field invariants over supplied fields.

        These reject combinations RFC-0004 forbids; they compute no field from another.
        The determination and both scores remain independent, caller-supplied values.
        """
        is_valid = self.determination is VerificationDetermination.VALID

        # CF-1 (§5.2, INV-4): valid is a strict function of the determination.
        if self.valid != is_valid:
            raise ValueError(
                "valid must be True if and only if determination is 'valid' "
                f"(determination={self.determination.value}, valid={self.valid})"
            )

        scored = self.determination in _SCORED_DETERMINATIONS
        has_mu = self.legitimacy_score is not None
        has_xi = self.coherence_score is not None

        # CF-2 (§6.3, INV-5): scores are present iff the constitutional adjudication was
        # performed (determination in {valid, invalid}); otherwise both must be withheld
        # (null, never a fabricated 0).
        if scored:
            if not (has_mu and has_xi):
                raise ValueError(
                    "legitimacy_score and coherence_score are REQUIRED (non-null) when "
                    f"determination is {self.determination.value}"
                )
        else:
            if has_mu or has_xi:
                raise ValueError(
                    "legitimacy_score and coherence_score MUST be null when "
                    f"determination is {self.determination.value}"
                )

        # CF-3 (SC-3, narrowed): the grant threshold is 1. A valid determination carries
        # mu = 1 and xi = 1. An invalid determination carries mu < 1 or xi < 1 *when the
        # invalidity arises from a failed constitutional grant* - but invalidity that
        # arises *solely* from replay (a consumed nonce) is orthogonal to mu/xi and MAY
        # carry mu = xi = 1 (RFC-0004 SC-3 narrowing). The replay exemption applies only
        # when both scores are 1 and the canonical replay reason is present; any other
        # invalid path still requires a sub-unit score.
        if is_valid:
            assert (
                self.legitimacy_score is not None and self.coherence_score is not None
            )
            if not (self.legitimacy_score.is_one() and self.coherence_score.is_one()):
                raise ValueError(
                    "a 'valid' determination must carry legitimacy_score == 1 and "
                    "coherence_score == 1 (RFC-0004 SC-3)"
                )
        elif self.determination is VerificationDetermination.INVALID:
            assert (
                self.legitimacy_score is not None and self.coherence_score is not None
            )
            both_one = self.legitimacy_score.is_one() and self.coherence_score.is_one()
            is_replay = any(
                reason.code == REPLAY_INVALIDITY_REASON for reason in self.reasons
            )
            if both_one and not is_replay:
                raise ValueError(
                    "an 'invalid' determination must carry legitimacy_score < 1 or "
                    "coherence_score < 1 unless its invalidity is solely replay "
                    f"(reason '{REPLAY_INVALIDITY_REASON}') (RFC-0004 SC-3)"
                )

        # CF-4 (§5.5): reasons must be non-empty for any non-valid determination.
        if not is_valid and not self.reasons:
            raise ValueError(
                "reasons must be non-empty for a non-'valid' determination "
                f"(determination={self.determination.value})"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "determination": self.determination.value,
            "valid": self.valid,
            "legitimacy_score": (
                None
                if self.legitimacy_score is None
                else self.legitimacy_score.to_dict()
            ),
            "coherence_score": (
                None if self.coherence_score is None else self.coherence_score.to_dict()
            ),
            "reasons": [reason.to_dict() for reason in self.reasons],
            "warnings": [warning.to_dict() for warning in self.warnings],
            "timestamp": self.timestamp,
            "verifier_version": self.verifier_version,
            "nact_id": self.nact_id,
            "context_identifier": self.context_identifier,
            "constitution": (
                None if self.constitution is None else self.constitution.to_dict()
            ),
        }
