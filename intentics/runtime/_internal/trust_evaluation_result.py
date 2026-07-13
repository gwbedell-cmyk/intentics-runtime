"""Private definition of the trust evaluation result.

This module defines the **typed output shape** a *future* trust evaluator may return:
:class:`TrustEvaluationResult`. It carries an RFC-0010 trust outcome
(:class:`TrustResultStatus`) for one policy applied to one attestation judgment,
together with the *considered* evidence (matched filters/grants, requirement
disposition, considered trust anchors) and reasons/errors - **without performing any
evaluation**.

**Representation, not computation.** This object records outcomes that some other
component produced; it computes none of them. It does **not** evaluate a trust
policy, apply accepted filters, apply positive trust grants, apply required-material
rules, apply the RFC-0010 trust precedence, resolve a trust anchor, combine multiple
results, compose policies, validate an attestation, verify a signature, resolve
authority, evaluate a package, or make any decision. It may *represent* that a future
evaluator found something ``trusted`` / ``not_trusted`` / ``indeterminate`` - but it
never derives that.

**RFC-0010 vocabulary.** ``trust_status`` is a :class:`TrustResultStatus`
(``trusted`` / ``not_trusted`` / ``indeterminate``) - the canonical trust-layer
vocabulary. The Sprint 39 ``AttestationTrustStatus`` placeholder is **not** used
here and is **not** unified with it this sprint. RFC-0010 precedence
(``not_trusted > indeterminate > trusted``) is **documented only**; nothing here
applies it, and no two results are combined.

**Considered evidence (represented, never computed).**

* ``matched_filters`` - accepted filters a future evaluator considered matched.
* ``matched_grants`` - positive trust grants a future evaluator considered matched.
* ``satisfied_requirements`` / ``unsatisfied_requirements`` /
  ``unresolved_requirements`` - required material a future evaluator considered
  present-and-passing / present-and-failing / missing-or-unresolved, respectively.
* ``considered_trust_anchors`` - opaque :class:`TrustAnchorReference` locators a
  future evaluator considered (never resolved here).

**Reasons vs. errors.** ``reasons`` (:class:`TrustEvaluationReason`) record *honest
trust conditions, mismatches, missing material, or indeterminacy*; an ``error``
(:class:`RuntimeErrorDetail`) records a *malformed result or a failed evaluation
process*. An honest ``not_trusted`` / ``indeterminate`` is a reason, never an error.

Nothing here is authorization: a ``trusted`` status is not authorization, a matched
grant is not authorization, and a considered trust anchor is neither trust nor
authorization. The structural validity of this result object is not itself trust.

This is a private module. Consumers must import the result through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import Any

from intentics.runtime._internal.result import RuntimeErrorDetail
from intentics.runtime._internal.trust_policy import TrustAnchorReference
from intentics.runtime._internal.trust_status import TrustResultStatus
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _freeze_str_tuple,
    _require_non_empty_str,
)

# Optional string-collection fields, each a tuple of opaque descriptor tokens.
_STR_COLLECTION_FIELDS = (
    "matched_filters",
    "matched_grants",
    "satisfied_requirements",
    "unsatisfied_requirements",
    "unresolved_requirements",
)


@dataclass(frozen=True, slots=True)
class TrustEvaluationReason:
    """A structured, machine-readable reason for a trust-evaluation outcome.

    A *reason* is an honest trust condition, mismatch, missing material, or
    indeterminacy (why the status is what it is) - distinct from an ``error`` (a
    malformed result or failed evaluation process). ``code`` and ``message`` are
    required; ``details`` is an optional string-to-string map.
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
class TrustEvaluationResult:
    """An immutable result carrying one RFC-0010 trust outcome.

    It echoes the identity of the evaluation question, the policy applied, and the
    attestation judged, and records the trust status plus the *considered* evidence,
    reasons, errors, and metadata. It is representation only: it computes nothing,
    applies no precedence, combines no results, and carries no authorization.

    Fields:

    * ``evaluation_id`` / ``trace_id`` - identity of the evaluation question.
    * ``policy_id`` / ``policy_version`` - identity of the applied :class:`TrustPolicy`.
    * ``attestation_id`` / ``attestation_version`` - identity of the attestation judged.
    * ``trust_status`` - the RFC-0010 :class:`TrustResultStatus` outcome.
    * ``matched_filters`` / ``matched_grants`` - accepted filters / positive grants a
      future evaluator considered matched (opaque tokens).
    * ``satisfied_requirements`` / ``unsatisfied_requirements`` /
      ``unresolved_requirements`` - required material considered present-and-passing /
      present-and-failing / missing-or-unresolved (opaque tokens).
    * ``considered_trust_anchors`` - opaque :class:`TrustAnchorReference` locators
      considered (never resolved).
    * ``reasons`` - optional honest trust conditions / indeterminacy.
    * ``errors`` - optional malformed-result / failed-process details.
    * ``metadata`` - optional descriptive string-to-string metadata.
    """

    evaluation_id: str
    trace_id: str
    policy_id: str
    policy_version: str
    attestation_id: str
    attestation_version: str
    trust_status: TrustResultStatus
    matched_filters: Sequence[str] = ()
    matched_grants: Sequence[str] = ()
    satisfied_requirements: Sequence[str] = ()
    unsatisfied_requirements: Sequence[str] = ()
    unresolved_requirements: Sequence[str] = ()
    considered_trust_anchors: Sequence[TrustAnchorReference] = ()
    reasons: Sequence[TrustEvaluationReason] = ()
    errors: Sequence[RuntimeErrorDetail] = ()
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        for name in (
            "evaluation_id",
            "trace_id",
            "policy_id",
            "policy_version",
            "attestation_id",
            "attestation_version",
        ):
            object.__setattr__(
                self, name, _require_non_empty_str(getattr(self, name), name)
            )
        if not isinstance(self.trust_status, TrustResultStatus):
            raise TypeError(
                "trust_status must be a TrustResultStatus, "
                f"got {type(self.trust_status).__name__}"
            )
        for name in _STR_COLLECTION_FIELDS:
            object.__setattr__(self, name, _freeze_str_tuple(getattr(self, name), name))
        object.__setattr__(
            self,
            "considered_trust_anchors",
            _freeze_object_tuple(
                self.considered_trust_anchors,
                TrustAnchorReference,
                "considered_trust_anchors",
            ),
        )
        object.__setattr__(
            self,
            "reasons",
            _freeze_object_tuple(self.reasons, TrustEvaluationReason, "reasons"),
        )
        object.__setattr__(
            self,
            "errors",
            _freeze_object_tuple(self.errors, RuntimeErrorDetail, "errors"),
        )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "evaluation_id": self.evaluation_id,
            "trace_id": self.trace_id,
            "policy_id": self.policy_id,
            "policy_version": self.policy_version,
            "attestation_id": self.attestation_id,
            "attestation_version": self.attestation_version,
            "trust_status": self.trust_status.value,
            "matched_filters": list(self.matched_filters),
            "matched_grants": list(self.matched_grants),
            "satisfied_requirements": list(self.satisfied_requirements),
            "unsatisfied_requirements": list(self.unsatisfied_requirements),
            "unresolved_requirements": list(self.unresolved_requirements),
            "considered_trust_anchors": [
                anchor.to_dict() for anchor in self.considered_trust_anchors
            ],
            "reasons": [reason.to_dict() for reason in self.reasons],
            "errors": [error.to_dict() for error in self.errors],
            "metadata": dict(self.metadata),
        }
