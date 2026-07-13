"""Private definition of the RFC-0002 LegitimacyContext object model.

This module defines **descriptive, typed, immutable structures for a LegitimacyContext**
- the complete observable constitutional reality supplied to a *future* RFC-0004
verifier at a single instant. Per the CTO Decision-D1 ruling it is a **represent-only
substrate**: it records the supplied facts, references, and status-bearing records
faithfully enough for later deterministic verification, and it **evaluates nothing**.

**RFC-0002 framing.** A LegitimacyContext is an immutable snapshot of exactly the
reality a verifier is *permitted* to observe (RFC-0002 §2): the `verification_time`, the
`trusted_constitutions`, the `resolved_testimony`/`resolved_evidence`, the
`issuer_keyring`, and the optional `revocation_facts` / `nonce_ledger`. It answers only
"what constitutional reality has been supplied for verification?" - never whether those
facts are true, whether evidence is sufficient, whether an issuer is authorized, whether
the NAct is legitimate, or whether execution may proceed (RFC-0002 §7, INV-9).

**Represent-only doctrine.** The caller supplies every value; the model stores it
immutably and validates only **local structural** invariants (RFC-0002 §4 field
`Validation` clauses that are structural). It does **not** infer omitted facts, convert
absence into false, resolve references, recompute supplied objects, reconcile
conflicting records, or collapse the independent RFC-0002 axes into any single status.
Each axis (constitutions, testimony, evidence, issuers, revocation, nonces, time) is
preserved separately; there is no aggregate status - that is verification's concern.

**Deferred to the verifier (not performed here).** The OM-5 / INV-5 content-integrity
obligation - confirming that each resolved artifact hashes to its content-address key -
is a *verifier* obligation (RFC-0002 §5, "the verifier MUST confirm..."). Artifacts are
**opaque** to this RFC (§4.2.4), so this substrate validates that keys are well-formed
content addresses and stores artifacts verbatim; it does **not** recompute any hash or
compute a content address (a Sprint-71 non-goal). The ``trusted_constitutions`` keys are
Constitution content addresses (multibase ``b…`` SHA2-256 multihash); the
``resolved_testimony`` / ``resolved_evidence`` keys are RFC-0012 ``ea1:`` **epistemic
artifact** addresses — a distinct, domain-separated grammar that these two collections
must not conflate with the Constitution grammar. Context identity (OQ-1), attestation
(OQ-2), keyring/window semantics (OQ-3), revocation-authority trust (OQ-4), and nonce
scope (OQ-5) likewise remain for later layers.

**Security.** A LegitimacyContext is declarative data only. Values are frozen into
immutable JSON-shaped structures or fixed domain types; arbitrary Python objects, NaN /
infinity, and non-JSON values are rejected. It carries no executable behavior: the
`n[act]` authorizes code and never carries it, and neither does its context.

This is a private module. Consumers must import these types through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from enum import Enum
from types import MappingProxyType
from typing import Any

from intentics.runtime._internal.epistemic_artifact_address import (
    _require_ea1_address,
)
from intentics.runtime._internal.nact import (
    _require_constitution_ref_hash,
    _require_ik1,
    _require_na1,
    _require_nonce,
    _require_rfc3339_utc,
)
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_str_mapping,
    _freeze_str_tuple,
    _require_non_empty_str,
)


def _require_non_negative_seconds(value: object, field_name: str) -> float:
    """Return ``value`` as a non-negative, finite duration in seconds; else raise.

    ``bool`` is rejected explicitly (a duration is a number, not a flag), as are NaN
    and infinity (RFC-0002 §4.2.3; the value must be a real, finite duration).
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(
            f"{field_name} must be a real number of seconds, "
            f"got {type(value).__name__}"
        )
    if not math.isfinite(value):
        raise ValueError(f"{field_name} must be a finite number, got {value!r}")
    if value < 0:
        raise ValueError(f"{field_name} must be non-negative, got {value!r}")
    return float(value)


def _freeze_json(value: object, field_name: str) -> Any:
    """Deep-freeze a supplied opaque artifact into an immutable JSON-shaped value.

    Mappings become read-only proxies (string keys only), sequences become tuples, and
    JSON scalars pass through. NaN / infinity and any non-JSON object are rejected — the
    artifact is opaque data, never executable behavior. ``None`` is permitted because an
    opaque JSON artifact may legitimately contain JSON null.
    """
    if isinstance(value, Mapping):
        frozen: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(
                    f"{field_name} object keys must be str, got {type(key).__name__}"
                )
            frozen[key] = _freeze_json(item, f"{field_name}.{key}")
        return MappingProxyType(frozen)
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_json(item, f"{field_name}[]") for item in value)
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(
                f"{field_name} must not contain NaN or infinity, got {value!r}"
            )
        return value
    if isinstance(value, str):
        return value
    raise TypeError(
        f"{field_name} must be a JSON-compatible value "
        f"(object, array, string, number, bool, or null), got {type(value).__name__}"
    )


def _thaw_json(value: Any) -> Any:
    """Convert a frozen opaque artifact back into plain dict/list for serialization."""
    if isinstance(value, Mapping):
        return {key: _thaw_json(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw_json(item) for item in value]
    return value


def _freeze_artifact_map(
    value: object, field_name: str, key_validator: Callable[[object, str], str]
) -> Mapping[str, Any]:
    """Freeze an ``address -> opaque artifact`` map (keys validated; values opaque).

    Key uniqueness is inherent to a mapping (RFC-0002 §4.2.4-4.2.6). Artifacts are kept
    verbatim as immutable JSON; their content is **not** hashed against the key here
    (OM-5 content integrity is a verifier obligation).
    """
    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be a mapping, got {type(value).__name__}")
    frozen: dict[str, Any] = {}
    for key, artifact in value.items():
        valid_key = key_validator(key, f"{field_name} key")
        frozen[valid_key] = _freeze_json(artifact, f"{field_name}[{valid_key}]")
    return MappingProxyType(frozen)


def _freeze_validated_tuple(
    value: object, field_name: str, item_validator: Callable[[object, str], str]
) -> tuple[str, ...]:
    """Freeze a sequence of strings, validating each with ``item_validator``.

    Supplied order is preserved and duplicates are **not** removed (RFC-0002 defines no
    construction-time uniqueness for these collections; set semantics are a later
    verifier/validator concern).
    """
    if isinstance(value, str) or not isinstance(value, Sequence):
        raise TypeError(
            f"{field_name} must be a sequence of str, got {type(value).__name__}"
        )
    return tuple(item_validator(item, f"{field_name} item") for item in value)


class IssuerTrustStatus(Enum):
    """The fixed trust-status vocabulary of an issuer keyring record (RFC-0002 §4.2.7).

    A represented status only: membership in this enum records what the assembler
    *asserted*; it establishes no trust and authorizes no issuer (that is the
    verifier's, RFC-0004). ``untrusted`` and ``revoked`` are preserved distinctly and
    never collapsed into ``trusted``'s negation.
    """

    TRUSTED = "trusted"
    UNTRUSTED = "untrusted"
    REVOKED = "revoked"


@dataclass(frozen=True, slots=True)
class IssuerKeyValidityWindow:
    """An optional validity window for an issuer keyring record (RFC-0002 §4.2.7).

    Records the assembler-supplied bounds within which the record's keys are asserted
    valid. Both bounds are optional RFC 3339 UTC ``Z`` timestamps; this model stores
    them verbatim and enforces **no** ordering or wall-clock comparison - window
    semantics (RFC-0002 OQ-3) and the `verification_time`-within-window check (§5)
    belong to the verifier.
    """

    not_before: str | None = None
    not_after: str | None = None

    def __post_init__(self) -> None:
        if self.not_before is not None:
            object.__setattr__(
                self,
                "not_before",
                _require_rfc3339_utc(self.not_before, "not_before"),
            )
        if self.not_after is not None:
            object.__setattr__(
                self, "not_after", _require_rfc3339_utc(self.not_after, "not_after")
            )

    def to_dict(self) -> dict[str, Any]:
        return {"not_before": self.not_before, "not_after": self.not_after}


@dataclass(frozen=True, slots=True)
class IssuerTrustRecord:
    """An issuer trust record in the keyring (RFC-0002 §4.2.7).

    Carries the assembler's asserted ``authorized_keys`` (each an opaque non-empty key
    string, as for an NAct ``signature.public_key`` — algorithm-specific validation is a
    verifier/crypto concern), a fixed ``status``, and an optional ``validity_window``.
    Descriptive only: it recognizes no issuer and authorizes no key. The precise record
    shape and key-rotation model (RFC-0002 OQ-3) are partly deferred.
    """

    status: IssuerTrustStatus
    authorized_keys: Sequence[str] = ()
    validity_window: IssuerKeyValidityWindow | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.status, IssuerTrustStatus):
            raise TypeError(
                f"status must be an IssuerTrustStatus, got {type(self.status).__name__}"
            )
        object.__setattr__(
            self,
            "authorized_keys",
            _freeze_str_tuple(self.authorized_keys, "authorized_keys"),
        )
        if self.validity_window is not None and not isinstance(
            self.validity_window, IssuerKeyValidityWindow
        ):
            raise TypeError(
                "validity_window must be an IssuerKeyValidityWindow or None, "
                f"got {type(self.validity_window).__name__}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "authorized_keys": list(self.authorized_keys),
            "validity_window": (
                self.validity_window.to_dict()
                if self.validity_window is not None
                else None
            ),
        }


@dataclass(frozen=True, slots=True)
class RevocationFacts:
    """The optional revocation facts of a context (RFC-0002 §4.2.8, RFC-0001 D-10).

    Records the ``authority`` that attests the facts and the ``revoked`` NAct ``id``s
    as-of ``verification_time``. Presence is an affirmative assertion of revocation;
    absence of the whole object means "not revoked" (a default the verifier applies).
    This model stores the supplied ids verbatim (order preserved, duplicates kept) and
    establishes no trust in the authority (RFC-0002 OQ-4).
    """

    authority: str
    revoked: Sequence[str] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "authority", _require_non_empty_str(self.authority, "authority")
        )
        object.__setattr__(
            self,
            "revoked",
            _freeze_validated_tuple(self.revoked, "revoked", _require_na1),
        )

    def to_dict(self) -> dict[str, Any]:
        return {"authority": self.authority, "revoked": list(self.revoked)}


@dataclass(frozen=True, slots=True)
class NonceLedger:
    """The optional nonce ledger of a context (RFC-0002 §4.2.9, RFC-0001 D-9).

    Its **presence** asserts authority over nonce uniqueness within a declared
    ``scope``; ``consumed`` lists the consumed nonces as-of ``verification_time``.
    Absence of the whole object leaves replay **unobservable** (→ unverifiable) - a
    deliberate asymmetry with revocation the verifier applies. This model stores the
    scope and nonces verbatim (order preserved, duplicates kept); the scope's meaning
    (RFC-0002 OQ-5) is deferred.
    """

    scope: str
    consumed: Sequence[str] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "scope", _require_non_empty_str(self.scope, "scope"))
        object.__setattr__(
            self,
            "consumed",
            _freeze_validated_tuple(self.consumed, "consumed", _require_nonce),
        )

    def to_dict(self) -> dict[str, Any]:
        return {"scope": self.scope, "consumed": list(self.consumed)}


def _freeze_keyring(value: object, field_name: str) -> Mapping[str, IssuerTrustRecord]:
    """Freeze an ``ik1: -> IssuerTrustRecord`` keyring; keys and values validated."""
    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be a mapping, got {type(value).__name__}")
    frozen: dict[str, IssuerTrustRecord] = {}
    for key, record in value.items():
        valid_key = _require_ik1(key, f"{field_name} key")
        if not isinstance(record, IssuerTrustRecord):
            raise TypeError(
                f"{field_name}[{valid_key}] must be an IssuerTrustRecord, "
                f"got {type(record).__name__}"
            )
        frozen[valid_key] = record
    return MappingProxyType(frozen)


@dataclass(frozen=True, slots=True)
class LegitimacyContext:
    """An immutable RFC-0002 LegitimacyContext - the observed reality, not a verdict.

    Captures the complete constitutional reality a verifier is permitted to observe at a
    single ``verification_time`` (RFC-0002 §2, §4): the ``trusted_constitutions``,
    ``resolved_testimony``/``resolved_evidence`` (opaque, content-addressed artifacts),
    the ``issuer_keyring``, and the optional ``revocation_facts`` / ``nonce_ledger``,
    plus the optional ``skew_tolerance`` and non-constitutional ``metadata``.

    Construction validates only **local structural** invariants (required fields
    present; non-empty identifier; a valid RFC 3339 UTC ``verification_time``; a
    non-negative ``skew_tolerance``; well-formed content-address / ``ik1:`` keys; typed
    records; immutable JSON artifacts). It performs **no** verification: it resolves no
    reference, recomputes no artifact hash (OM-5 is the verifier's), evaluates no rule,
    reconciles no conflict, computes no ``μ``/``ξ``, and derives no aggregate status or
    legitimacy verdict (RFC-0002 §7, INV-9). Every axis is preserved independently.
    """

    identifier: str
    verification_time: str
    trusted_constitutions: Mapping[str, Any]
    issuer_keyring: Mapping[str, IssuerTrustRecord]
    skew_tolerance: float = 0.0
    resolved_testimony: Mapping[str, Any] = dataclass_field(
        default_factory=lambda: MappingProxyType({})
    )
    resolved_evidence: Mapping[str, Any] = dataclass_field(
        default_factory=lambda: MappingProxyType({})
    )
    revocation_facts: RevocationFacts | None = None
    nonce_ledger: NonceLedger | None = None
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identifier", _require_non_empty_str(self.identifier, "identifier")
        )
        object.__setattr__(
            self,
            "verification_time",
            _require_rfc3339_utc(self.verification_time, "verification_time"),
        )
        object.__setattr__(
            self,
            "skew_tolerance",
            _require_non_negative_seconds(self.skew_tolerance, "skew_tolerance"),
        )
        object.__setattr__(
            self,
            "trusted_constitutions",
            _freeze_artifact_map(
                self.trusted_constitutions,
                "trusted_constitutions",
                _require_constitution_ref_hash,
            ),
        )
        object.__setattr__(
            self,
            "resolved_testimony",
            _freeze_artifact_map(
                self.resolved_testimony,
                "resolved_testimony",
                _require_ea1_address,
            ),
        )
        object.__setattr__(
            self,
            "resolved_evidence",
            _freeze_artifact_map(
                self.resolved_evidence,
                "resolved_evidence",
                _require_ea1_address,
            ),
        )
        object.__setattr__(
            self,
            "issuer_keyring",
            _freeze_keyring(self.issuer_keyring, "issuer_keyring"),
        )
        if self.revocation_facts is not None and not isinstance(
            self.revocation_facts, RevocationFacts
        ):
            raise TypeError(
                "revocation_facts must be a RevocationFacts or None, "
                f"got {type(self.revocation_facts).__name__}"
            )
        if self.nonce_ledger is not None and not isinstance(
            self.nonce_ledger, NonceLedger
        ):
            raise TypeError(
                "nonce_ledger must be a NonceLedger or None, "
                f"got {type(self.nonce_ledger).__name__}"
            )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "verification_time": self.verification_time,
            "skew_tolerance": self.skew_tolerance,
            "trusted_constitutions": {
                key: _thaw_json(value)
                for key, value in self.trusted_constitutions.items()
            },
            "resolved_testimony": {
                key: _thaw_json(value) for key, value in self.resolved_testimony.items()
            },
            "resolved_evidence": {
                key: _thaw_json(value) for key, value in self.resolved_evidence.items()
            },
            "issuer_keyring": {
                key: record.to_dict() for key, record in self.issuer_keyring.items()
            },
            "revocation_facts": (
                self.revocation_facts.to_dict()
                if self.revocation_facts is not None
                else None
            ),
            "nonce_ledger": (
                self.nonce_ledger.to_dict() if self.nonce_ledger is not None else None
            ),
            "metadata": dict(self.metadata),
        }
