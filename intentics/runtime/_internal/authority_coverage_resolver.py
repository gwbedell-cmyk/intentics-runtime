"""Private definition of the coverage-aware authority resolver.

This module adds a **second resolver behavior**: the
:class:`CoverageAwareAuthorityResolver` consumes one closed
:class:`AuthorityResolutionInput` (Sprint 29) and produces one
:class:`AuthorityResolutionResult` (Sprint 30), determining purpose/scope/
jurisdiction applicability with the Sprint 32 :class:`AuthorityCoverageMatcher`
(RFC-0007 §12/§13/§15 coverage — wildcard purpose ``"*"``, wildcard scope
operations/resources ``"*"`` over an exact domain, and global jurisdiction
``"jur:global"``) instead of the literal matching used by Sprint 31's
``DirectAuthorityResolver``.

Relationship to the direct resolver. This is a **new class**, not a change to
Sprint 31. The direct resolver's literal semantics are unchanged; this resolver
differs *only* in how purpose/scope/jurisdiction applicability is decided (via
coverage). Subject matching stays exact-principal-id equality, status is read
verbatim, statuses combine by the RFC-0007 §20.3 precedence (Sprint 27), and the
no-match, version, and matched-record policies are identical.

**Closed and minimal.** The resolver reads *only* its input. It does **not** read
from an :class:`AuthorityRecordRegistry`, run queries, or touch a clock, files, the
network, the environment, or application state. And it is minimal: it does **not**
evaluate delegation chains, look up or check revocation, select a latest/highest
version, apply supersession, apply trust policy, validate attestations, evaluate
packages, or make any decision.

Coverage-aware direct match semantics. A candidate record is a match iff:

* its ``subject_reference.principal_id`` equals the input's
  ``subject_principal_id`` (exact); **and**
* its declared ``purposes`` **cover** the required purpose; **and**
* if ``required_scope`` is present, one of its declared ``scopes`` **covers** it;
  **and**
* if ``required_jurisdiction`` is present, its declared ``jurisdiction``
  **covers** it,

where "cover" is exactly :class:`AuthorityCoverageMatcher` (AND across the demanded
dimensions). Coverage is **not** trust and **not** authorization: a covering
``active`` record is neither *trusted* (RFC-0007 §25 / RFC-0010) nor *authorized*
(§26). A candidate's ``status`` is taken **as stored**; it is never computed from
validity dates or ``evaluation_time``.

Version policy: no latest-version selection and no supersession — **all**
coverage-matching versions remain matched, in input order, and the resolved status
is the dominant status across them.

No-match policy: empty candidates, or candidates that none cover the demand, yield
``indeterminate`` with a structured :class:`AuthorityResolutionReason`. A no-match
is an honest non-answer, never "denied"/"revoked".

Matched-record policy (Sprint 30 coherence invariant, upheld by construction): a
determinate resolved status always cites >= 1 matched record; the indeterminate
no-match result carries none.

This is a private module. Consumers must import the resolver through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Sequence

from intentics.runtime._internal.authority import AuthorityRecord, AuthorityStatus
from intentics.runtime._internal.authority_coverage import AuthorityCoverageMatcher
from intentics.runtime._internal.authority_resolution_input import (
    AuthorityResolutionInput,
)
from intentics.runtime._internal.authority_resolution_result import (
    AuthorityResolutionReason,
    AuthorityResolutionResult,
)
from intentics.runtime._internal.authority_status import combine_authority_statuses


class CoverageAwareAuthorityResolver:
    """Resolves an authority demand by coverage-aware matching over candidates.

    Stateless and pure over its single input (see the module docstring). ``resolve``
    is the only entry point; it consumes an :class:`AuthorityResolutionInput` and
    returns an :class:`AuthorityResolutionResult`, using the
    :class:`AuthorityCoverageMatcher` for purpose/scope/jurisdiction applicability.
    """

    def resolve(
        self, resolution_input: AuthorityResolutionInput
    ) -> AuthorityResolutionResult:
        """Resolve ``resolution_input`` via coverage-aware direct matches only.

        Raises:
            TypeError: if ``resolution_input`` is not an AuthorityResolutionInput.
        """
        if not isinstance(resolution_input, AuthorityResolutionInput):
            raise TypeError(
                "resolution_input must be an AuthorityResolutionInput, "
                f"got {type(resolution_input).__name__}"
            )

        candidates = resolution_input.candidate_authority_records
        matcher = AuthorityCoverageMatcher()
        # Preserve input order and every coverage-matching version (no selection,
        # no supersession).
        matched = tuple(
            record
            for record in candidates
            if self._is_match(record, resolution_input, matcher)
        )

        if not matched:
            return self._result(
                resolution_input,
                AuthorityStatus.INDETERMINATE,
                (),
                (self._no_match_reason(candidates),),
            )

        # Resolved status is the RFC-0007 §20.3 dominant status across all matched
        # records - statuses read verbatim, never computed.
        resolved_status = combine_authority_statuses(
            [record.status for record in matched]
        )
        return self._result(resolution_input, resolved_status, matched, ())

    @staticmethod
    def _is_match(
        record: AuthorityRecord,
        resolution_input: AuthorityResolutionInput,
        matcher: AuthorityCoverageMatcher,
    ) -> bool:
        # Subject is matched by exact principal id (coverage applies only to
        # purpose/scope/jurisdiction); the matcher decides the rest under AND.
        if (
            record.subject_reference.principal_id
            != resolution_input.subject_principal_id
        ):
            return False
        return matcher.covers(
            record,
            resolution_input.required_purpose,
            required_scope=resolution_input.required_scope,
            required_jurisdiction=resolution_input.required_jurisdiction,
        )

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
                "no candidate authority record covers the demanded subject, "
                "purpose, scope, and jurisdiction"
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
