"""Private definition of the direct authority resolver.

This module implements the **first authority resolver behavior**: the
:class:`DirectAuthorityResolver` consumes one closed
:class:`AuthorityResolutionInput` (Sprint 29) and produces one
:class:`AuthorityResolutionResult` (Sprint 30) using **only direct matches** over
the candidate records already present in that input.

**Closed and minimal.** The resolver reads *only* its input. It does **not** read
from an :class:`AuthorityRecordRegistry`, run external queries, or touch a clock,
files, the network, the environment, or any application state. And it is
deliberately minimal: it does **not** evaluate delegation chains, look up or check
revocation, select a latest/highest version, apply supersession, apply trust
policy, validate attestations, evaluate packages, or make any decision.

Direct match semantics. A candidate record is a *direct match* iff, using the same
literal semantics as the Sprint 28 query (no wildcard/coverage expansion):

* its ``subject_reference.principal_id`` equals the input's
  ``subject_principal_id``; **and**
* its ``purposes`` literally contain the input's ``required_purpose``; **and**
* if ``required_scope`` is present, its ``scopes`` literally contain that exact
  :class:`AuthorityScope`; **and**
* if ``required_jurisdiction`` is present, its ``jurisdiction`` equals it exactly.

A candidate's ``status`` is taken **as explicitly stored** on the record; the
resolver never computes ``active``/``expired``/``revoked``/``suspended``/
``indeterminate`` from validity dates or any other signal.

Version policy: no latest-version selection and no supersession — **all** directly
matching versions remain matched, in input order, and the resolved status is the
RFC-0007 §20.3 **dominant** status across them (via the Sprint 27
``combine_authority_statuses`` helper).

No-match policy: if no candidate directly matches, the result is ``indeterminate``
with a structured :class:`AuthorityResolutionReason`. A no-match is an honest
non-answer — never "not authorized", "denied", or "revoked".

Matched-record policy (Sprint 30 coherence invariant, upheld by construction): a
determinate resolved status always cites ≥1 matched record (it is combined from
matched records), while the indeterminate no-match result carries none.

A matched ``active`` record is neither *trusted* (RFC-0007 §25 / RFC-0010) nor
*authorized* (§26); this resolver reports authority status only.

This is a private module. Consumers must import the resolver through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Sequence

from intentics.runtime._internal.authority import AuthorityRecord, AuthorityStatus
from intentics.runtime._internal.authority_query import (
    AuthorityRecordQuery,
    AuthorityRecordQueryEngine,
)
from intentics.runtime._internal.authority_resolution_input import (
    AuthorityResolutionInput,
)
from intentics.runtime._internal.authority_resolution_result import (
    AuthorityResolutionReason,
    AuthorityResolutionResult,
)
from intentics.runtime._internal.authority_status import combine_authority_statuses


class DirectAuthorityResolver:
    """Resolves an authority demand by direct matching over admitted candidates.

    Stateless and pure over its single input (see the module docstring). ``resolve``
    is the only entry point; it consumes an :class:`AuthorityResolutionInput` and
    returns an :class:`AuthorityResolutionResult`.
    """

    def resolve(
        self, resolution_input: AuthorityResolutionInput
    ) -> AuthorityResolutionResult:
        """Resolve ``resolution_input`` into a result via direct matches only.

        Raises:
            TypeError: if ``resolution_input`` is not an AuthorityResolutionInput.
        """
        if not isinstance(resolution_input, AuthorityResolutionInput):
            raise TypeError(
                "resolution_input must be an AuthorityResolutionInput, "
                f"got {type(resolution_input).__name__}"
            )

        candidates = resolution_input.candidate_authority_records
        # Direct matching is literal filtering over the input's candidates only —
        # the same literal semantics as the Sprint 28 query. This preserves input
        # order and keeps every matching version (no selection, no supersession).
        query = AuthorityRecordQuery(
            subject_principal_id=resolution_input.subject_principal_id,
            purpose=resolution_input.required_purpose,
            scope=resolution_input.required_scope,
            jurisdiction=resolution_input.required_jurisdiction,
        )
        matched = AuthorityRecordQueryEngine(candidates).run(query)

        if not matched:
            return self._result(
                resolution_input,
                AuthorityStatus.INDETERMINATE,
                (),
                (self._no_match_reason(candidates),),
            )

        # Resolved status is the RFC-0007 §20.3 dominant status across all directly
        # matching records — statuses read verbatim, never computed.
        resolved_status = combine_authority_statuses(
            [record.status for record in matched]
        )
        return self._result(resolution_input, resolved_status, matched, ())

    @staticmethod
    def _no_match_reason(
        candidates: Sequence[AuthorityRecord],
    ) -> AuthorityResolutionReason:
        if not candidates:
            return AuthorityResolutionReason(
                code="no_candidate_records",
                message=(
                    "the resolution input admitted no candidate authority records"
                ),
            )
        return AuthorityResolutionReason(
            code="no_matching_authority",
            message=(
                "no candidate authority record directly matches the demanded "
                "subject, purpose, scope, and jurisdiction"
            ),
        )

    @staticmethod
    def _result(
        resolution_input: AuthorityResolutionInput,
        resolved_status: AuthorityStatus,
        matched: Sequence[AuthorityRecord],
        reasons: Sequence[AuthorityResolutionReason],
    ) -> AuthorityResolutionResult:
        return AuthorityResolutionResult(
            resolution_id=resolution_input.resolution_id,
            trace_id=resolution_input.trace_id,
            subject_principal_id=resolution_input.subject_principal_id,
            required_purpose=resolution_input.required_purpose,
            resolved_status=resolved_status,
            required_scope=resolution_input.required_scope,
            required_jurisdiction=resolution_input.required_jurisdiction,
            matched_authority_records=matched,
            unresolved_reasons=reasons,
        )
