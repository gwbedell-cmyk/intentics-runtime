"""Private definition of RFC-0003 §3.4 requirement presence/integrity evaluation.

This module implements the narrow, deterministic, fail-closed evaluator that decides a
single RFC-0003 :class:`ConstitutionRequirement`'s three-valued outcome - *met* /
*unmet* / *indeterminate* - exactly as ratified by **RFC-0012** (the Opaque Epistemic
Artifact Reference and Integrity Grammar). It contributes two things:

1. ``ConstitutionRequirementEvaluationInput`` - the immutable, narrowly projected input
   an evaluation needs: the requirement, the NAct's testimony/evidence references (both
   families), and the two resolved artifact collections. It is **not** the whole
   ``VerificationInput``; it carries no signature, authority demand, issuer keyring,
   revocation/nonce facts, or action specification.
2. ``DirectConstitutionRequirementEvaluator`` - the evaluator that produces the
   already-shipped ``ConstitutionRequirementOutcome`` (Sub-Sprint 74b-1) via the
   RFC-0012 §7 mapping.

**Presence is NAct-reference-driven, context-resolved (RFC-0012 R-1 / Option A).** The
NAct declares what artifact is required (a `{hash, type}` reference); the
LegitimacyContext supplies the artifact used to satisfy it (keyed by content address).
A requirement of type ``T`` is satisfied only when exactly one applicable reference (its
type matching ``T`` under the NFC + UTF-8 byte-equality rule) resolves to an
integrity-valid candidate under the RFC-0012 ``ea1:`` address grammar.

**Family is fixed by collection (RFC-0012 O-2).** A testimony reference resolves only
against ``resolved_testimony``; an evidence reference only against
``resolved_evidence``. A candidate is always drawn from its reference's own family
collection, so a cross-family match is structurally impossible.

**Fail closed (RFC-0012 §7 / §9).** No missing, malformed, duplicated, mismatched,
unsupported, or unverifiable input can produce *met*. A verified integrity mismatch is
*unmet* (RFC-0012 O-1); a duplicate/ambiguous reference set is *unmet*; a malformed type
token or address, an unsupported address version, an uncanonicalizable candidate, or an
internal failure is *indeterminate*. A **wrong-typed argument** is a caller programming
error raised as a structured :class:`ConstitutionRequirementEvaluationError`, never a
truth value.

**This is a requirement evaluator, not a predicate evaluator.** A requirement has no CRL
rule (RFC-0003 §3.4): it is never bound (Sprint 69) or CRL-evaluated (Sprint 70) here,
and this module produces no CRL result, predicate kind, weight-derived result, μ/ξ, or
Constitution-wide verdict. It evaluates one requirement's presence/integrity obligation
and nothing more.

This is a private module. Consumers must import through the public Runtime API
(``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from intentics.runtime._internal.constitution import ConstitutionRequirement
from intentics.runtime._internal.constitution_verdict import (
    ConstitutionRequirementOutcome,
    ConstitutionRequirementStatus,
)
from intentics.runtime._internal.epistemic_artifact_address import (
    ADDRESS_UNSUPPORTED_VERSION,
    ADDRESS_VALID,
    EpistemicArtifactAddressError,
    EpistemicArtifactContentAddresser,
    classify_ea1_address,
)
from intentics.runtime._internal.nact import NActReference
from intentics.runtime._internal.result import RuntimeErrorDetail

# Error code carried on a ConstitutionRequirementEvaluationError (a wrong-typed
# argument; a caller programming error, never a three-valued truth value).
_CODE_INVALID_EVALUATION_INPUT = "invalid_requirement_evaluation_input"

# Closed vocabulary of reason codes carried on an outcome's ``reason`` (RFC-0012 §7).
# *met* carries no reason. These strings are stable and asserted by tests.
REASON_ABSENT_NO_REFERENCE = "absent_no_reference"  # U-1
REASON_AMBIGUOUS_REFERENCES = "ambiguous_references"  # U-2
REASON_ABSENT_ARTIFACT = "absent_artifact"  # U-3
REASON_ADDRESS_MISMATCH = "address_mismatch"  # U-4
REASON_MALFORMED_REQUIREMENT_TYPE = "malformed_requirement_type"  # I-1
REASON_MALFORMED_ADDRESS = "malformed_address"  # I-2
REASON_UNSUPPORTED_ADDRESS_VERSION = "unsupported_address_version"  # I-3
REASON_UNCANONICALIZABLE_CANDIDATE = "uncanonicalizable_candidate"  # I-4
REASON_INTERNAL_ERROR = "internal_error"  # I-5

# Shared empty frozen collection for input defaults (immutable, never mutated).
_EMPTY_MAP: Mapping[str, Any] = MappingProxyType({})

# The addresser is stateless; a shared instance keeps evaluation pure.
_ADDRESSER = EpistemicArtifactContentAddresser()


def _is_valid_type_token(token: object) -> bool:
    """True iff ``token`` is a valid RFC-0012 T-1 type token.

    A non-empty string with no Unicode whitespace and no control, format, surrogate,
    private-use, or unassigned code point (categories ``C*`` and ``Z*``).
    """
    if not isinstance(token, str) or not token:
        return False
    return all(unicodedata.category(ch)[0] not in ("C", "Z") for ch in token)


def _normalized_token_bytes(token: str) -> bytes:
    """Return the RFC-0012 T-2 comparison bytes: NFC-normalized, UTF-8 encoded."""
    return unicodedata.normalize("NFC", token).encode("utf-8")


class ConstitutionRequirementEvaluationError(Exception):
    """A structured, fail-closed error raised on a wrong-typed evaluator argument.

    It is a caller programming error (the argument is not a
    :class:`ConstitutionRequirementEvaluationInput`), never a three-valued requirement
    truth value. The ``detail`` is a :class:`RuntimeErrorDetail`.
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
class ConstitutionRequirementEvaluationInput:
    """The immutable, narrowly projected input to a single requirement evaluation.

    Carries the ``requirement`` under evaluation, the NAct's ``testimony_references``
    and ``evidence_references`` (both families - a requirement is family-agnostic and is
    matched by type across both, RFC-0012 §5), and the corresponding resolved artifact
    collections ``resolved_testimony`` / ``resolved_evidence`` (address -> opaque JSON
    value, RFC-0012 O-3). It is a narrow projection of ``(NAct, LegitimacyContext)`` -
    it carries no signature, authority demand, issuer keyring, revocation/nonce facts,
    or action specification - and it is representational: constructing it evaluates
    nothing.
    """

    requirement: ConstitutionRequirement
    testimony_references: tuple[NActReference, ...] = ()
    evidence_references: tuple[NActReference, ...] = ()
    resolved_testimony: Mapping[str, Any] = field(default_factory=lambda: _EMPTY_MAP)
    resolved_evidence: Mapping[str, Any] = field(default_factory=lambda: _EMPTY_MAP)

    def __post_init__(self) -> None:
        if not isinstance(self.requirement, ConstitutionRequirement):
            raise TypeError(
                "requirement must be a ConstitutionRequirement, "
                f"got {type(self.requirement).__name__}"
            )
        object.__setattr__(
            self,
            "testimony_references",
            _require_references(self.testimony_references, "testimony_references"),
        )
        object.__setattr__(
            self,
            "evidence_references",
            _require_references(self.evidence_references, "evidence_references"),
        )
        object.__setattr__(
            self,
            "resolved_testimony",
            _freeze_artifacts(self.resolved_testimony, "resolved_testimony"),
        )
        object.__setattr__(
            self,
            "resolved_evidence",
            _freeze_artifacts(self.resolved_evidence, "resolved_evidence"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "requirement": self.requirement.to_dict(),
            "testimony_references": [r.to_dict() for r in self.testimony_references],
            "evidence_references": [r.to_dict() for r in self.evidence_references],
            "resolved_testimony": dict(self.resolved_testimony),
            "resolved_evidence": dict(self.resolved_evidence),
        }


def _require_references(value: object, field_name: str) -> tuple[NActReference, ...]:
    if isinstance(value, (str, bytes, Mapping)) or not isinstance(value, Sequence):
        raise TypeError(f"{field_name} must be a sequence of NActReference")
    refs = tuple(value)
    for ref in refs:
        if not isinstance(ref, NActReference):
            raise TypeError(
                f"{field_name} must contain only NActReference, "
                f"got {type(ref).__name__}"
            )
    return refs


def _freeze_artifacts(value: object, field_name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be a mapping of address -> artifact")
    frozen: dict[str, Any] = {}
    for key in value:
        if not isinstance(key, str) or not key:
            raise ValueError(f"{field_name} keys must be non-empty strings")
        frozen[key] = value[key]
    return MappingProxyType(frozen)


class DirectConstitutionRequirementEvaluator:
    """Evaluates one RFC-0003 §3.4 requirement's presence/integrity obligation.

    A pure function object: it holds no mutable state, reads no clock, opens no file,
    touches no network, mutates no argument, resolves no external reference, binds no
    rule, evaluates no CRL, and returns an equal outcome for equal inputs. It applies
    the RFC-0012 §5-§7 rules and nothing more.
    """

    __slots__ = ()

    def evaluate(
        self, evaluation_input: ConstitutionRequirementEvaluationInput
    ) -> ConstitutionRequirementOutcome:
        """Return the three-valued outcome of a requirement (RFC-0012 §7).

        Raises :class:`ConstitutionRequirementEvaluationError` (fail closed) only if
        ``evaluation_input`` is not a
        :class:`ConstitutionRequirementEvaluationInput`. Every epistemic-data condition
        maps to a returned *met* / *unmet* / *indeterminate* outcome, never a raised
        error.
        """
        if not isinstance(evaluation_input, ConstitutionRequirementEvaluationInput):
            raise ConstitutionRequirementEvaluationError(
                _CODE_INVALID_EVALUATION_INPUT,
                "evaluation_input must be a ConstitutionRequirementEvaluationInput, "
                f"got {type(evaluation_input).__name__}",
            )

        required_type = evaluation_input.requirement.evidence_type
        identifier = required_type

        # I-1: the requirement's own type token must be well-formed.
        if not _is_valid_type_token(required_type):
            return _indeterminate(identifier, REASON_MALFORMED_REQUIREMENT_TYPE)
        target = _normalized_token_bytes(required_type)

        # PR-1/PR-2: collect applicable references across both families, tagging each
        # with its own family collection. A malformed-type reference cannot match a
        # valid target and is simply skipped (never poisons an unrelated requirement).
        applicable: list[tuple[NActReference, Mapping[str, Any]]] = []
        for ref in evaluation_input.testimony_references:
            if (
                _is_valid_type_token(ref.type)
                and _normalized_token_bytes(ref.type) == target
            ):
                applicable.append((ref, evaluation_input.resolved_testimony))
        for ref in evaluation_input.evidence_references:
            if (
                _is_valid_type_token(ref.type)
                and _normalized_token_bytes(ref.type) == target
            ):
                applicable.append((ref, evaluation_input.resolved_evidence))

        # U-1 / U-2: presence requires exactly one applicable reference.
        if not applicable:
            return _unmet(identifier, REASON_ABSENT_NO_REFERENCE)
        if len(applicable) > 1:
            return _unmet(identifier, REASON_AMBIGUOUS_REFERENCES)

        reference, collection = applicable[0]
        required_address = reference.hash

        # PR-3 / I-2 / I-3: the required address must be a supported ea1: address.
        address_status = classify_ea1_address(required_address)
        if address_status == ADDRESS_UNSUPPORTED_VERSION:
            return _indeterminate(identifier, REASON_UNSUPPORTED_ADDRESS_VERSION)
        if address_status != ADDRESS_VALID:
            return _indeterminate(identifier, REASON_MALFORMED_ADDRESS)

        # PR-4 / U-3: a candidate must exist under the required address (unique key).
        if required_address not in collection:
            return _unmet(identifier, REASON_ABSENT_ARTIFACT)
        candidate = collection[required_address]

        # PR-5 / I-4 / I-5: integrity is recomputation of the ea1: address.
        try:
            computed_address = _ADDRESSER.address(candidate)
        except EpistemicArtifactAddressError:
            return _indeterminate(identifier, REASON_UNCANONICALIZABLE_CANDIDATE)
        except Exception:  # defensive: never leak an internal failure
            return _indeterminate(identifier, REASON_INTERNAL_ERROR)

        # C-1 / U-4 (O-1): exact address equality is met; a verified mismatch is unmet.
        if computed_address == required_address:
            return _met(identifier)
        return _unmet(identifier, REASON_ADDRESS_MISMATCH)


def _met(identifier: str) -> ConstitutionRequirementOutcome:
    return ConstitutionRequirementOutcome(
        identifier=identifier, status=ConstitutionRequirementStatus.MET
    )


def _unmet(identifier: str, reason: str) -> ConstitutionRequirementOutcome:
    return ConstitutionRequirementOutcome(
        identifier=identifier,
        status=ConstitutionRequirementStatus.UNMET,
        reason=reason,
    )


def _indeterminate(identifier: str, reason: str) -> ConstitutionRequirementOutcome:
    return ConstitutionRequirementOutcome(
        identifier=identifier,
        status=ConstitutionRequirementStatus.INDETERMINATE,
        reason=reason,
    )
