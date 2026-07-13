"""Example: building an RFC-0007 authority record (Sprint 25).

This constructs a constitutional :class:`AuthorityRecord` — a grant binding an
issuer to a subject over scopes and purposes — from the public Runtime API. It
imports **only** from ``intentics.runtime`` and contains no constitutional logic
of its own; it is a pure *consumer* of the authority object model.

Scope note
----------
The record *represents* authority as data. It confers nothing and decides
nothing: an ``active`` record is neither "trusted" nor "authorized", and its
status is supplied by the caller, never computed from the validity window,
revocation material, delegation chains, or any external record. This example
performs no authority resolution, chain evaluation, revocation lookup, trust
evaluation, or decisioning — none of that exists yet.
"""

from __future__ import annotations

from datetime import datetime, timezone

from intentics.runtime import (
    AuthorityBoundary,
    AuthorityCoverageMatcher,
    AuthorityDelegationReference,
    AuthorityEvidenceReference,
    AuthorityPrincipalReference,
    AuthorityRecord,
    AuthorityRecordQuery,
    AuthorityRecordQueryEngine,
    AuthorityRecordRegistry,
    AuthorityResolutionInput,
    AuthorityScope,
    AuthorityStatus,
    CoverageAwareAuthorityResolver,
    DirectAuthorityResolver,
    combine_authority_statuses,
    dominant_authority_status,
)


def build_record() -> AuthorityRecord:
    """Assemble a scoped, purpose-limited authority grant."""
    return AuthorityRecord(
        authority_id="auth:root:0001",
        authority_version="1",
        issuer_reference=AuthorityPrincipalReference(
            principal_id="prn:issuer:root",
            principal_kind="issuer",
            key_reference="key:root:2026-01",
        ),
        subject_reference=AuthorityPrincipalReference(
            principal_id="prn:subject:alice",
            principal_kind="subject",
        ),
        # Status is *represented*, not computed. The caller states it explicitly.
        status=AuthorityStatus.ACTIVE,
        scopes=(
            AuthorityScope(domain="manifest", operations=["sign"], resources=["*"]),
        ),
        purposes=("purpose:onboarding",),
        boundaries=(AuthorityBoundary(kind="jurisdiction", reference="jur:eu"),),
        jurisdiction="jur:eu",
        valid_from=datetime(2026, 1, 1, tzinfo=timezone.utc),
        valid_until=datetime(2027, 1, 1, tzinfo=timezone.utc),
        delegation_references=(
            AuthorityDelegationReference(authority_id="auth:parent:0000"),
        ),
        evidence_references=(
            AuthorityEvidenceReference(
                reference_type="manifest", value="manifest-0001"
            ),
        ),
        metadata={"issued_by": "root"},
    )


def main() -> None:
    record = build_record()
    data = record.to_dict()
    print("authority_id:", data["authority_id"])
    print("status:", data["status"])
    print("scopes:", data["scopes"])
    print("purposes:", data["purposes"])

    # The status-precedence helper only *combines* two given statuses under the
    # RFC-0007 §20.3 order (revoked > suspended > expired > indeterminate >
    # active). It resolves nothing from external facts.
    combined = dominant_authority_status(
        AuthorityStatus.INDETERMINATE, AuthorityStatus.ACTIVE
    )
    print("indeterminate combined with active ->", combined.value)

    # Hold authority records in a registry — controlled, deduplicated storage
    # keyed by (authority_id, authority_version). The registry stores authority;
    # it resolves nothing and decides nothing. A newer version coexists with the
    # older one (version selection is a future resolver's job, not the registry's).
    registry = AuthorityRecordRegistry()
    registry.add(record)
    registry.add(
        AuthorityRecord(
            authority_id="auth:root:0001",
            authority_version="2",
            issuer_reference=record.issuer_reference,
            subject_reference=record.subject_reference,
            status=AuthorityStatus.ACTIVE,
            scopes=record.scopes,
            purposes=record.purposes,
        )
    )
    print("stored identities:", list(registry.identities()))
    print("contains v1:", registry.contains("auth:root:0001", "1"))

    # Combine a sequence of already-known statuses into the dominant one under the
    # RFC-0007 §20.3 precedence. This is pure combination — it resolves nothing and
    # reads no record, clock, or external fact. A determinate negative dominates.
    dominant = combine_authority_statuses(
        [AuthorityStatus.ACTIVE, AuthorityStatus.INDETERMINATE, AuthorityStatus.REVOKED]
    )
    print("dominant of [active, indeterminate, revoked] ->", dominant.value)

    # Query the registry for candidate records by explicit fields (AND-combined).
    # This is candidate selection only — it resolves nothing and selects no
    # version; both stored versions of the subject's grant come back.
    engine = AuthorityRecordQueryEngine(registry)
    candidates = engine.run(
        AuthorityRecordQuery(subject_principal_id="prn:subject:alice")
    )
    print(
        "candidate identities for alice:",
        [(rec.authority_id, rec.authority_version) for rec in candidates],
    )

    # Assemble the closed input a future authority resolver would consume: the
    # exact demand plus the admitted candidates. Building the input answers no
    # authority question — it defines one. Candidates are preserved verbatim.
    resolution_input = AuthorityResolutionInput(
        resolution_id="res:0001",
        trace_id="trace:0001",
        subject_principal_id="prn:subject:alice",
        required_purpose="purpose:onboarding",
        candidate_authority_records=candidates,
    )
    print(
        "resolution input candidates:",
        len(resolution_input.candidate_authority_records),
    )

    # Resolve the closed input into a result via direct matches only. The resolver
    # reads only the input, combines matched statuses by RFC-0007 precedence, and
    # answers no trust or authorization question. Both matching versions are cited;
    # the dominant of their statuses is the resolved status.
    result = DirectAuthorityResolver().resolve(resolution_input)
    print("resolved status:", result.resolved_status.value)
    print("matched records:", len(result.matched_authority_records))

    # Check RFC-0007 coverage as a pure, standalone question: does this record's
    # declared purpose/scope/jurisdiction span the demand (with wildcard "*" and
    # global-jurisdiction rules)? Coverage is not resolution, not status, not
    # trust, and not authorization - it never reads the record's status. Here the
    # record's "*" resources cover a concrete required resource.
    matcher = AuthorityCoverageMatcher()
    covers = matcher.covers(
        record,
        "purpose:onboarding",
        required_scope=AuthorityScope(
            domain="manifest", operations=["sign"], resources=["report"]
        ),
        required_jurisdiction="jur:eu",
    )
    print("record covers demand:", covers)

    # Resolve the same closed input with the coverage-aware resolver: it matches
    # the subject by exact principal id, then decides purpose/scope/jurisdiction
    # applicability with the coverage matcher (wildcard "*", global jurisdiction).
    # Like the direct resolver it reads only the input, reads status verbatim, and
    # answers no trust or authorization question. Coverage is not authorization.
    coverage_result = CoverageAwareAuthorityResolver().resolve(resolution_input)
    print(
        "coverage-aware resolved status:",
        coverage_result.resolved_status.value,
    )


if __name__ == "__main__":
    main()
