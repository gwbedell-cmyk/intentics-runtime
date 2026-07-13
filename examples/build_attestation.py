"""Example: building an RFC-0009 attestation (Sprint 34).

This constructs a constitutional :class:`Attestation` - a *bounded claim* an
attestor makes about a constitutional artifact - from the public Runtime API. It
imports **only** from ``intentics.runtime`` and contains no constitutional logic
of its own; it is a pure *consumer* of the attestation object model.

Scope note
----------
An attestation *represents* a claim as data. It proves nothing and decides
nothing: a structurally valid attestation is neither "trusted" nor
"authoritative", a signature reference is not a verified signature, an
``authority_revoked`` claim revokes no authority, and ``attestor_authority_reference``
is never resolved. Its ``lifecycle_status`` is supplied by the caller, never
computed from the validity window, withdrawal/supersession records, signatures,
trust, or authority. This example performs no validation, verification, signing,
resolution, trust evaluation, or decisioning - none of that exists yet.
"""

from __future__ import annotations

from datetime import datetime, timezone

from intentics.runtime import (
    Attestation,
    AttestationClaimType,
    AttestationEvidenceReference,
    AttestationLifecycleStatus,
    AttestationPrincipalReference,
    AttestationQuery,
    AttestationQueryEngine,
    AttestationRegistry,
    AttestationSignatureReference,
    AttestationSubjectReference,
    AttestationSubjectType,
    AttestationValidationInput,
    DirectAttestationValidator,
    combine_attestation_lifecycle_statuses,
    dominant_attestation_lifecycle_status,
)


def build_attestation() -> Attestation:
    """Assemble a bounded, purpose-limited attestation claim."""
    return Attestation(
        attestation_id="att:0001",
        attestation_version="1",
        attestor_reference=AttestationPrincipalReference(
            principal_id="prn:attestor:root",
            key_reference="key:root:2026-01",
        ),
        subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        subject_reference=AttestationSubjectReference(
            reference_id="auth:root:0001", reference_version="1"
        ),
        claim_type=AttestationClaimType.ISSUED_BY,
        claim_value="prn:issuer:root",
        claim_scope="scope:manifest",
        declared_purpose="purpose:onboarding",
        # Lifecycle status is *represented*, not computed. The caller states it.
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
        attestor_authority_reference="auth:root:0001",
        declared_jurisdiction="jur:eu",
        validity_start=datetime(2026, 1, 1, tzinfo=timezone.utc),
        validity_end=datetime(2027, 1, 1, tzinfo=timezone.utc),
        evidence_references=(
            AttestationEvidenceReference(reference_type="manifest", value="man-0001"),
        ),
        # A signature reference is an opaque locator - not a verified signature.
        signature_reference=AttestationSignatureReference(
            reference="sig:0001", algorithm="ed25519"
        ),
        metadata={"issued_by": "root"},
    )


def main() -> None:
    attestation = build_attestation()
    data = attestation.to_dict()
    print("attestation_id:", data["attestation_id"])
    print("subject_type:", data["subject_type"])
    print("claim_type:", data["claim_type"])
    print("lifecycle_status:", data["lifecycle_status"])

    # The lifecycle-precedence helper only *combines* two given statuses under the
    # RFC-0009 order (withdrawn > superseded > expired > indeterminate > active).
    # It computes nothing from external facts.
    combined = dominant_attestation_lifecycle_status(
        AttestationLifecycleStatus.ACTIVE, AttestationLifecycleStatus.WITHDRAWN
    )
    print("active combined with withdrawn ->", combined.value)

    # Fold a sequence of already-known lifecycle statuses into the dominant one under
    # the same RFC-0009 precedence. This is pure combination - it reads no
    # attestation, clock, or external fact, and a determinate ending dominates.
    dominant = combine_attestation_lifecycle_statuses(
        [
            AttestationLifecycleStatus.ACTIVE,
            AttestationLifecycleStatus.INDETERMINATE,
            AttestationLifecycleStatus.SUPERSEDED,
        ]
    )
    print("dominant of [active, indeterminate, superseded] ->", dominant.value)

    # Hold attestations in a registry - controlled, deduplicated storage keyed by
    # (attestation_id, attestation_version). The registry stores attestation
    # material; it validates nothing, verifies no signature, resolves no reference,
    # and decides nothing. A newer version coexists with the older one (version
    # selection is a later layer's job, not the registry's).
    registry = AttestationRegistry()
    registry.add(attestation)
    registry.add(
        Attestation(
            attestation_id=attestation.attestation_id,
            attestation_version="2",
            attestor_reference=attestation.attestor_reference,
            subject_type=attestation.subject_type,
            subject_reference=attestation.subject_reference,
            claim_type=attestation.claim_type,
            claim_value=attestation.claim_value,
            claim_scope=attestation.claim_scope,
            declared_purpose=attestation.declared_purpose,
            lifecycle_status=AttestationLifecycleStatus.SUPERSEDED,
        )
    )
    print("stored identities:", list(registry.identities()))
    print("contains v1:", registry.contains("att:0001", "1"))

    # Query the registry for candidate attestations by explicit fields (AND-combined).
    # This is candidate selection only - it validates nothing, verifies no signature,
    # resolves no reference, and computes no lifecycle status. Filtering by claim_type
    # authority_revoked simply selects the claim; it revokes nothing.
    engine = AttestationQueryEngine(registry)
    candidates = engine.run(
        AttestationQuery(subject_type=AttestationSubjectType.AUTHORITY_RECORD)
    )
    print(
        "candidate identities for authority_record subjects:",
        [(att.attestation_id, att.attestation_version) for att in candidates],
    )

    # Assemble the closed input a future attestation validator would consume: the
    # attestation under review, what it is checked against, and admitted supporting
    # material. Building the input answers no validation question - it defines one.
    # It computes no lifecycle status, verifies no signature, and resolves no
    # authority; the attestation is preserved verbatim.
    validation_input = AttestationValidationInput(
        validation_id="val:0001",
        trace_id="trace:0001",
        attestation=attestation,
        declared_purpose="purpose:onboarding",
        expected_subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        expected_claim_type=AttestationClaimType.ISSUED_BY,
    )
    print(
        "validation input for attestation:",
        validation_input.attestation.attestation_id,
    )

    # Validate the closed input directly. The validator maps admitted input
    # material into the four RFC-0009 axes: structural (valid - the expected subject
    # and claim types match), lifecycle (mirrored from the attestation), and - with
    # no admitted authority or trust material - attestor-authority and trust remain
    # indeterminate. It resolves no authority, verifies no signature, applies no
    # trust, and reaches no decision. A structurally valid attestation is neither
    # trusted nor authoritative.
    result = DirectAttestationValidator().validate(validation_input)
    print(
        "validated axes:",
        result.structural_status.value,
        result.lifecycle_status.value,
        result.attestor_authority_status.value,
        result.trust_status.value,
    )


if __name__ == "__main__":
    main()
