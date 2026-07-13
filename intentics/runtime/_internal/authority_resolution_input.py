"""Private definition of the authority resolution input.

This module defines a **typed, immutable, closed** input object that a *future*
authority resolver may consume: :class:`AuthorityResolutionInput`. It pins down the
exact authority question being asked — the RFC-0007 §7 *authority demand*
``(subject, scope, purpose, jurisdiction, as-of time)`` — together with the
**candidate authority records** explicitly admitted for that question.

**Closed input, by construction.** Like the RFC-0006 evaluation input, this object
is the *only* thing a resolver is meant to read. It performs **no** external calls,
**no** registry access, **no** network/filesystem access, and carries **no** hidden
context. It admits only what the caller supplies and infers nothing from missing
data: an absent optional field is simply absent, never guessed.

**Input, not answer.** This object does not resolve authority. It does **not**
select an applicable grant, choose a latest/highest version, collapse or supersede
versions, evaluate delegation chains, check revocation, compute
``active``/``expired``/``revoked``/``suspended``/``indeterminate``, apply the
RFC-0007 §20.3 status precedence, apply trust policy, validate attestations,
evaluate packages, or make any decision. It **preserves** its candidate records
verbatim, in order, without selecting among them or mutating them.

Time is data. ``evaluation_time`` is an *optional* as-of instant supplied by the
caller; if present it must be timezone-aware. The Runtime never calls the clock to
fill it, and this sprint computes no expiry from it (RFC-0007 §18 leaves an absent
as-of time to resolve as temporally ``indeterminate`` — a *resolver* concern, not
this input's).

A candidate ``active`` record is neither *trusted* (a trust-policy concern,
RFC-0007 §25 / RFC-0010) nor *authorized* (a decisioning concern, §26). This object
carries records; it makes no judgment about them.

This is a private module. Consumers must import the resolution input through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import datetime
from typing import Any

from intentics.runtime._internal.authority import AuthorityRecord, AuthorityScope
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _require_aware_datetime,
    _require_non_empty_str,
)


@dataclass(frozen=True, slots=True)
class AuthorityResolutionInput:
    """An immutable, closed input describing one authority resolution question.

    It binds the *authority demand* (RFC-0007 §7) to the candidate records admitted
    for it. It is typed and structurally validated; it resolves nothing, selects
    nothing, evaluates no chain, checks no revocation, and makes no decision.

    Fields:

    * ``resolution_id`` — stable identifier of this resolution question.
    * ``trace_id`` — the request/trace identifier this question belongs to.
    * ``subject_principal_id`` — the demand's subject, by its RFC-0007 §9 identity
      (``principal_id``); a resolver matches this against candidate records'
      ``subject_reference.principal_id``.
    * ``required_purpose`` — the purpose the authority is demanded for (§13).
    * ``candidate_authority_records`` — the admitted candidate grants (§8 "admitted
      authority material"), **required** but permitted to be empty. Preserved
      verbatim and in order; duplicates and multiple versions are kept, never
      deduplicated, selected, or collapsed.
    * ``required_scope`` — optional demanded scope (§12), an exact
      :class:`AuthorityScope`.
    * ``required_jurisdiction`` — optional demanded jurisdiction token (§15).
    * ``evaluation_time`` — optional as-of instant (§7, §18); if present it must be
      timezone-aware. Input data only — never sourced from a clock, and no expiry
      is computed from it here.
    * ``metadata`` — optional descriptive string-to-string metadata.

    The object is *closed*: it reads only these supplied values and never consults a
    registry, the network, the filesystem, a clock, or any ambient context.
    """

    resolution_id: str
    trace_id: str
    subject_principal_id: str
    required_purpose: str
    candidate_authority_records: Sequence[AuthorityRecord]
    required_scope: AuthorityScope | None = None
    required_jurisdiction: str | None = None
    evaluation_time: datetime | None = None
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
        # Preserve candidate records verbatim and in order: normalize to an
        # immutable tuple, validating each is an AuthorityRecord. No deduplication,
        # no version collapse, no selection — an empty sequence is permitted.
        object.__setattr__(
            self,
            "candidate_authority_records",
            _freeze_object_tuple(
                self.candidate_authority_records,
                AuthorityRecord,
                "candidate_authority_records",
            ),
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
        if self.evaluation_time is not None:
            _require_aware_datetime(self.evaluation_time, "evaluation_time")
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "resolution_id": self.resolution_id,
            "trace_id": self.trace_id,
            "subject_principal_id": self.subject_principal_id,
            "required_purpose": self.required_purpose,
            "candidate_authority_records": [
                record.to_dict() for record in self.candidate_authority_records
            ],
            "required_scope": (
                None if self.required_scope is None else self.required_scope.to_dict()
            ),
            "required_jurisdiction": self.required_jurisdiction,
            "evaluation_time": (
                None
                if self.evaluation_time is None
                else self.evaluation_time.isoformat()
            ),
            "metadata": dict(self.metadata),
        }
