"""Private definition of the authority resolution result.

This module defines the **typed, immutable output shape** that a *future* authority
resolver will return: :class:`AuthorityResolutionResult`, plus a small
:class:`AuthorityResolutionReason` for explaining a non-affirmative outcome. It is
the counterpart to the Sprint 29 :class:`AuthorityResolutionInput` — the input
seals the question, this result shapes the answer.

**Output shape, not resolver behavior.** This object only *carries* a resolver's
answer; it does not produce one. It does **not** resolve authority, select an
applicable grant, choose a latest/highest version, collapse or supersede versions,
evaluate delegation chains, check revocation, compute
``active``/``expired``/``revoked``/``suspended``/``indeterminate``, apply the
RFC-0007 §20.3 status precedence, apply trust policy, validate attestations,
evaluate packages, or make any decision. The ``resolved_status`` and any matched
records are **supplied by the caller** (later, the resolver); this container
validates their shape and preserves them verbatim, never mutating a matched record.

**Authority only — no trust, no decision.** By construction the result carries no
trust status, no attestation status, no constitutional decision, no
allow/deny/authorize/enforce/escalate field, no score, and no aggregate legitimacy
field. A matched ``active`` record is neither *trusted* (RFC-0007 §25 / RFC-0010)
nor *authorized* (§26); this object makes no such judgment and offers no surface
for one.

This is a private module. Consumers must import the resolution result through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import Any

from intentics.runtime._internal.authority import (
    AuthorityRecord,
    AuthorityScope,
    AuthorityStatus,
)
from intentics.runtime._internal.result import RuntimeErrorDetail
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _require_non_empty_str,
)


@dataclass(frozen=True, slots=True)
class AuthorityResolutionReason:
    """A structured, machine-readable reason for a non-affirmative outcome.

    A *reason* explains a determined result — most often why a resolution is
    ``indeterminate`` (RFC-0007 §27, e.g. ``no_covering_grant``, ``broken_chain``,
    ``unestablished_boundary``, ``not_yet_active``) or in conflict (§28,
    ``conflicting_records``). It is deliberately **not** an error: an
    ``indeterminate`` outcome is an honest non-answer, not a failure (a malformed
    *attempt* is carried separately as a ``RuntimeErrorDetail`` on the result).

    This module attaches no meaning to any particular ``code``; it only checks the
    reason is well-formed data.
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
class AuthorityResolutionResult:
    """An immutable container for a future authority resolver's answer.

    It echoes the demand it answers (``resolution_id``, ``trace_id``,
    ``subject_principal_id``, ``required_purpose``, optional ``required_scope`` /
    ``required_jurisdiction``) and carries the answer: a ``resolved_status``, the
    ``matched_authority_records`` the status was drawn from, optional
    ``unresolved_reasons``, an optional ``error`` for a malformed attempt, and
    optional ``metadata``.

    It is *shape only*: it validates structure and preserves records verbatim; it
    resolves nothing, computes no status, and applies no precedence.

    Matched-record policy (a structural coherence invariant, **not** status
    computation): a ``resolved_status`` of ``indeterminate`` may carry an **empty**
    ``matched_authority_records`` (no covering grant was located, RFC-0007 §27),
    while any **determinate** status (``active`` / ``expired`` / ``revoked`` /
    ``suspended``) must cite **at least one** matched record — a determinate
    authority conclusion is drawn from specific records (§8), so the result must
    name them. This mirrors the ``RuntimeResult`` FAILURE↔error invariant; it never
    derives the status, only checks that the supplied status and records are
    coherent.

    By construction this carries no trust status, attestation status,
    constitutional decision, allow/deny/authorize/enforce/escalate field, score, or
    aggregate legitimacy field.
    """

    resolution_id: str
    trace_id: str
    subject_principal_id: str
    required_purpose: str
    resolved_status: AuthorityStatus
    required_scope: AuthorityScope | None = None
    required_jurisdiction: str | None = None
    matched_authority_records: Sequence[AuthorityRecord] = ()
    unresolved_reasons: Sequence[AuthorityResolutionReason] = ()
    error: RuntimeErrorDetail | None = None
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        for name in (
            "resolution_id",
            "trace_id",
            "subject_principal_id",
            "required_purpose",
        ):
            object.__setattr__(
                self, name, _require_non_empty_str(getattr(self, name), name)
            )
        if not isinstance(self.resolved_status, AuthorityStatus):
            raise TypeError(
                "resolved_status must be an AuthorityStatus, "
                f"got {type(self.resolved_status).__name__}"
            )
        if self.required_scope is not None and not isinstance(
            self.required_scope, AuthorityScope
        ):
            raise TypeError(
                "required_scope must be an AuthorityScope, "
                f"got {type(self.required_scope).__name__}"
            )
        if self.required_jurisdiction is not None:
            object.__setattr__(
                self,
                "required_jurisdiction",
                _require_non_empty_str(
                    self.required_jurisdiction, "required_jurisdiction"
                ),
            )
        # Preserve matched records verbatim and in order (no selection, no version
        # collapse, no mutation); an immutable tuple copy is taken.
        object.__setattr__(
            self,
            "matched_authority_records",
            _freeze_object_tuple(
                self.matched_authority_records,
                AuthorityRecord,
                "matched_authority_records",
            ),
        )
        object.__setattr__(
            self,
            "unresolved_reasons",
            _freeze_object_tuple(
                self.unresolved_reasons,
                AuthorityResolutionReason,
                "unresolved_reasons",
            ),
        )
        if self.error is not None and not isinstance(self.error, RuntimeErrorDetail):
            raise TypeError(
                f"error must be a RuntimeErrorDetail, got {type(self.error).__name__}"
            )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

        # Structural coherence (not status computation): a determinate status must
        # cite at least one matched record; only indeterminate may be empty.
        if (
            self.resolved_status is not AuthorityStatus.INDETERMINATE
            and not self.matched_authority_records
        ):
            raise ValueError(
                f"a determinate resolved_status ({self.resolved_status.value}) must "
                "cite at least one matched authority record"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "resolution_id": self.resolution_id,
            "trace_id": self.trace_id,
            "subject_principal_id": self.subject_principal_id,
            "required_purpose": self.required_purpose,
            "resolved_status": self.resolved_status.value,
            "required_scope": (
                None if self.required_scope is None else self.required_scope.to_dict()
            ),
            "required_jurisdiction": self.required_jurisdiction,
            "matched_authority_records": [
                record.to_dict() for record in self.matched_authority_records
            ],
            "unresolved_reasons": [
                reason.to_dict() for reason in self.unresolved_reasons
            ],
            "error": None if self.error is None else self.error.to_dict(),
            "metadata": dict(self.metadata),
        }
