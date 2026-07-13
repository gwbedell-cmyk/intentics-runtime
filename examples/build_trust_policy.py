"""Example: constructing an RFC-0010 trust policy (descriptive only).

This example is a *consumer* of the Runtime: it builds a ``TrustPolicy`` through the
public API and inspects it. It performs **no** trust evaluation - the runtime models
the policy; it computes no trusted/not_trusted/indeterminate here, because there is
no trust-policy evaluator yet (Sprint 41 is the object model only).

Run with: ``python examples/build_trust_policy.py``
"""

from __future__ import annotations

from intentics.runtime import (
    AttestationClaimType,
    AttestationLifecycleStatus,
    AttestationStructuralStatus,
    AttestationSubjectType,
    AttestationValidationResult,
    AuthorityStatus,
    DirectTrustPolicyEvaluator,
    TrustAnchorReference,
    TrustEvaluationInput,
    TrustPolicy,
    TrustPolicyQuery,
    TrustPolicyQueryEngine,
    TrustPolicyRegistry,
    TrustPolicyRequirementSet,
    TrustResultStatus,
    combine_trust_result_statuses,
)


def main() -> None:
    # A trust policy describes what attestation material *may* be trusted under
    # stated constraints. Closed accepted filters, positive trust grants, and
    # required material are all optional and independent.
    policy = TrustPolicy(
        policy_id="trust:onboarding",
        policy_version="1",
        declared_purpose="purpose:onboarding",
        declared_jurisdiction="jur:eu",
        # Closed accepted filters: a future evaluator treats a present value outside
        # a supplied filter as not_trusted.
        accepted_subject_types=[AttestationSubjectType.AUTHORITY_RECORD],
        accepted_claim_types=[AttestationClaimType.ISSUED_BY],
        accepted_scopes=["scope:manifest"],
        # Positive trust grants: a future evaluator treats the *absence* of a grant
        # as indeterminate (not not_trusted) - grants and filters are asymmetric.
        trusted_issuers=["prn:issuer:root"],
        trust_anchors=[
            TrustAnchorReference(anchor_id="anchor:root", anchor_type="root")
        ],
        # Required material: a future evaluator treats missing/unresolved as
        # indeterminate and present-but-failing as not_trusted.
        requirements=TrustPolicyRequirementSet(
            require_structural_validity=True,
            require_active_lifecycle=True,
        ),
    )

    print("trust policy identity:", policy.identity)
    # None means "unconstrained / no assertion"; it is preserved distinctly from an
    # empty tuple. accepted_purposes was never supplied here, so it stays None.
    print("accepted_purposes (unconstrained):", policy.accepted_purposes)

    # These optional constraints were supplied above, so they are present (not None).
    subject_types = policy.accepted_subject_types
    if subject_types is not None:
        print("accepted_subject_types:", [t.value for t in subject_types])
    print("trusted_issuers:", policy.trusted_issuers)
    if policy.requirements is not None:
        print(
            "requires structural validity:",
            policy.requirements.require_structural_validity,
        )
    # Building a policy is not trust: no trusted/not_trusted/indeterminate is
    # computed here.

    # Store policies in a registry - infrastructural storage only. The registry
    # holds, deduplicates, retrieves, and lists policies by (policy_id,
    # policy_version); it evaluates nothing and resolves no anchor or grant.
    registry = TrustPolicyRegistry()
    registry.add(policy)
    print("registry identities:", registry.identities())
    print("contains onboarding policy:", registry.contains("trust:onboarding", "1"))
    # Retrieving a policy returns the exact stored object - storing it did not make
    # anything trusted.
    print("retrieved identity:", registry.get("trust:onboarding", "1").identity)

    # Query for candidate policies by explicit fields. Collection fields use literal
    # membership; combined filters use AND. This is candidate selection only - no
    # trust is evaluated, no anchor or grant is resolved.
    engine = TrustPolicyQueryEngine(registry)
    matches = engine.run(
        TrustPolicyQuery(
            declared_purpose="purpose:onboarding",
            accepted_subject_type=AttestationSubjectType.AUTHORITY_RECORD,
            trusted_issuer="prn:issuer:root",
        )
    )
    print("candidate policies:", [p.identity for p in matches])

    # Bind a policy and an already-computed attestation validation result into a
    # closed trust-evaluation input - the object a future trust evaluator will read.
    # Building the input evaluates nothing: policy and result are preserved verbatim,
    # anchors are not resolved, and no trusted/not_trusted/indeterminate is produced.
    validation_result = AttestationValidationResult(
        validation_id="val:0001",
        trace_id="trace:0001",
        attestation_id="att:0001",
        attestation_version="1",
        structural_status=AttestationStructuralStatus.VALID,
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
        attestor_authority_status=AuthorityStatus.INDETERMINATE,
        # The trust axis uses the one canonical RFC-0010 vocabulary, TrustResultStatus
        # (AttestationTrustStatus is retained only as a compatibility alias to it).
        trust_status=TrustResultStatus.INDETERMINATE,
    )
    evaluation_input = TrustEvaluationInput(
        evaluation_id="eval:0001",
        trace_id="trace:0001",
        trust_policy=policy,
        attestation_validation_result=validation_result,
        declared_purpose="purpose:onboarding",
        subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        claim_type=AttestationClaimType.ISSUED_BY,
        claim_scope="scope:manifest",
        issuer_reference="prn:issuer:root",
        trust_anchor_references=[TrustAnchorReference(anchor_id="anchor:root")],
    )
    print("evaluation input policy:", evaluation_input.trust_policy.identity)

    # Evaluate the closed input directly. The evaluator maps admitted policy/material
    # into an RFC-0010 trust status: accepted filters as closed gates, positive grants
    # as required trust evidence, required material against admitted material only. It
    # resolves no anchor and authorizes nothing. Here every filter matches, the issuer
    # grant matches, and the required material is satisfied, so the status is trusted.
    trust_result = DirectTrustPolicyEvaluator().evaluate(evaluation_input)
    print("evaluated trust status:", trust_result.trust_status.value)
    print("matched filters:", trust_result.matched_filters)
    print("matched grants:", trust_result.matched_grants)
    print("satisfied requirements:", trust_result.satisfied_requirements)

    # Pure precedence combination remains available for reconciling several outcomes
    # (not_trusted > indeterminate > trusted) - it authorizes nothing.
    combined = combine_trust_result_statuses(
        [TrustResultStatus.TRUSTED, trust_result.trust_status]
    )
    print("combined trust status:", combined.value)


if __name__ == "__main__":
    main()
