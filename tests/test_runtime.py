"""Tests for the public API surface of ``intentics.runtime``.

These tests pin the Runtime's import contract: the package imports cleanly and
exposes *exactly* the intended public symbols — no more, no less.
"""

from __future__ import annotations

import intentics
import intentics.runtime

# The constitutional object model (Sprint 3).
MODEL_SYMBOLS = frozenset(
    {
        "ConstitutionalActor",
        "ConstitutionalAction",
        "ConstitutionalContext",
        "ConstitutionalConstraint",
        "ConstitutionalBoundary",
        "ConstitutionalRequest",
    }
)

# The result envelope (Sprint 4).
RESULT_SYMBOLS = frozenset(
    {
        "ResultStatus",
        "RuntimeErrorDetail",
        "RuntimeResult",
    }
)

# The constraint registry and its errors (Sprint 5).
REGISTRY_SYMBOLS = frozenset(
    {
        "ConstitutionalConstraintRegistry",
        "ConstraintRegistryError",
        "DuplicateConstraintError",
        "ConstraintNotFoundError",
    }
)

# The request builder (Sprint 6).
BUILDER_SYMBOLS = frozenset({"ConstitutionalRequestBuilder"})

# The intake validator (Sprint 7).
INTAKE_SYMBOLS = frozenset({"ConstitutionalIntakeValidator"})

# The evaluation plan (Sprint 8).
PLAN_SYMBOLS = frozenset(
    {"ConstitutionalEvaluationPlan", "ConstitutionalEvaluationStep"}
)

# The CRL rule object model (Sprint 9).
CRL_SYMBOLS = frozenset(
    {
        "CRLRule",
        "CRLExpression",
        "CRLOperator",
        "CRLValueType",
        "CRLResultLabel",
        "CRLLiteral",
        "CRLSetLiteral",
        "CRLFieldReference",
    }
)

# The CRL rule loader (Sprint 10).
CRL_LOADER_SYMBOLS = frozenset({"CRLRuleLoader", "CRLRuleLoadError"})

# The CRL rule set (Sprint 11).
CRL_RULE_SET_SYMBOLS = frozenset(
    {
        "CRLRuleSet",
        "CRLRuleSetError",
        "DuplicateCRLRuleError",
        "CRLRuleNotFoundError",
    }
)

# The RFC-0006 evaluation input projection (Sprint 12).
PROJECTION_SYMBOLS = frozenset(
    {"ConstitutionalEvaluationInput", "EvaluationInputProjector"}
)

# The CRL primitive evaluator (Sprint 13).
EVALUATOR_SYMBOLS = frozenset(
    {"CRLPrimitiveEvaluator", "CRLEvaluationResult", "CRLEvaluationError"}
)

# The CRL rule set evaluator (Sprint 15).
RULE_SET_EVALUATOR_SYMBOLS = frozenset(
    {
        "CRLRuleSetEvaluator",
        "CRLRuleSetEvaluationResult",
        "CRLRuleEvaluationOutcome",
    }
)

# The constitutional evaluation record (Sprint 16) and recorder (Sprint 17).
EVALUATION_RECORD_SYMBOLS = frozenset(
    {"ConstitutionalEvaluationRecord", "ConstitutionalEvaluationRecorder"}
)

# The canonical evaluation-record serializer (Sprint 18).
CANONICALIZER_SYMBOLS = frozenset(
    {"EvaluationRecordCanonicalizer", "EvaluationRecordCanonicalizationError"}
)

# The evaluation-record digest (Sprint 19).
DIGEST_SYMBOLS = frozenset(
    {
        "EvaluationRecordDigestor",
        "EvaluationRecordDigest",
        "EvaluationRecordDigestError",
    }
)

# The evaluation-record manifest (Sprint 20).
MANIFEST_SYMBOLS = frozenset(
    {"EvaluationRecordManifest", "EvaluationRecordManifestBuilder"}
)

# The canonical evaluation-manifest serializer (Sprint 21).
MANIFEST_CANONICALIZER_SYMBOLS = frozenset(
    {
        "EvaluationManifestCanonicalizer",
        "EvaluationManifestCanonicalizationError",
    }
)

# The evaluation-manifest signature object (Sprint 22), signer (Sprint 23), and
# signature verifier (Sprint 24).
MANIFEST_SIGNATURE_SYMBOLS = frozenset(
    {
        "EvaluationManifestSignature",
        "EvaluationManifestSigner",
        "EvaluationManifestSigningError",
        "EvaluationManifestSignatureVerifier",
        "EvaluationManifestSignatureVerificationResult",
        "EvaluationManifestVerificationError",
    }
)

# The RFC-0009 attestation object model (Sprint 34). Includes the pure
# lifecycle-precedence helper ``dominant_attestation_lifecycle_status``.
ATTESTATION_SYMBOLS = frozenset(
    {
        "Attestation",
        "AttestationLifecycleStatus",
        "AttestationSubjectType",
        "AttestationClaimType",
        "AttestationPrincipalReference",
        "AttestationSubjectReference",
        "AttestationEvidenceReference",
        "AttestationSignatureReference",
        "dominant_attestation_lifecycle_status",
    }
)

# The attestation registry (Sprint 35).
ATTESTATION_REGISTRY_SYMBOLS = frozenset(
    {
        "AttestationRegistry",
        "AttestationRegistryError",
        "DuplicateAttestationError",
        "AttestationNotFoundError",
    }
)

# The attestation query (Sprint 36).
ATTESTATION_QUERY_SYMBOLS = frozenset(
    {
        "AttestationQuery",
        "AttestationQueryEngine",
    }
)

# The attestation lifecycle status combination helpers (Sprint 37).
ATTESTATION_LIFECYCLE_SYMBOLS = frozenset(
    {
        "combine_attestation_lifecycle_statuses",
        "compare_attestation_lifecycle_statuses",
    }
)

# The attestation validation input (Sprint 38).
ATTESTATION_VALIDATION_INPUT_SYMBOLS = frozenset({"AttestationValidationInput"})

# The attestation validation result (Sprint 39).
ATTESTATION_VALIDATION_RESULT_SYMBOLS = frozenset(
    {
        "AttestationValidationResult",
        "AttestationValidationReason",
        "AttestationStructuralStatus",
        "AttestationTrustStatus",
    }
)

# The direct attestation validator (Sprint 40).
ATTESTATION_VALIDATOR_SYMBOLS = frozenset({"DirectAttestationValidator"})

# The trust policy object model (Sprint 41).
TRUST_POLICY_SYMBOLS = frozenset(
    {
        "TrustPolicy",
        "TrustPolicyRequirementSet",
        "TrustAnchorReference",
        "TrustResultStatus",
    }
)

# The trust policy registry and its errors (Sprint 42).
TRUST_POLICY_REGISTRY_SYMBOLS = frozenset(
    {
        "TrustPolicyRegistry",
        "TrustPolicyRegistryError",
        "DuplicateTrustPolicyError",
        "TrustPolicyNotFoundError",
    }
)

# The trust policy query mechanism (Sprint 43).
TRUST_POLICY_QUERY_SYMBOLS = frozenset(
    {
        "TrustPolicyQuery",
        "TrustPolicyQueryEngine",
    }
)

# The trust evaluation input (Sprint 44).
TRUST_EVALUATION_INPUT_SYMBOLS = frozenset({"TrustEvaluationInput"})

# The trust evaluation result (Sprint 45).
TRUST_EVALUATION_RESULT_SYMBOLS = frozenset(
    {
        "TrustEvaluationResult",
        "TrustEvaluationReason",
    }
)

# The trust result status combination helpers (Sprint 46).
TRUST_RESULT_COMBINATION_SYMBOLS = frozenset(
    {
        "combine_trust_result_statuses",
        "compare_trust_result_statuses",
        "dominant_trust_result_status",
    }
)

# The direct trust policy evaluator (Sprint 47).
TRUST_POLICY_EVALUATOR_SYMBOLS = frozenset({"DirectTrustPolicyEvaluator"})

# The RFC-0008 constitution package object model (Sprint 49).
CONSTITUTION_PACKAGE_SYMBOLS = frozenset(
    {
        "ConstitutionPackage",
        "ConstitutionPackageIssuerReference",
        "ConstitutionPackageAuthorityReference",
        "ConstitutionPackageAttestationReference",
        "ConstitutionPackageTrustPolicyReference",
        "ConstitutionPackageSignatureReference",
    }
)

# The RFC-0003 constitution object model (Sprint 64).
CONSTITUTION_SYMBOLS = frozenset(
    {
        "Constitution",
        "ConstitutionConstraint",
        "ConstitutionBoundary",
        "ConstitutionRequirement",
        "ConstitutionWeight",
    }
)

# The RFC-0002 trusted-Constitution resolver and integrity check (Sprint 74a).
CONSTITUTION_RESOLUTION_SYMBOLS = frozenset(
    {
        "TrustedConstitutionResolver",
        "ConstitutionResolution",
        "ConstitutionResolutionReason",
        "ConstitutionResolutionStatus",
    }
)

# The Constitution canonical serializer and content address (Sprint 66).
CONSTITUTION_CANONICALIZATION_SYMBOLS = frozenset(
    {
        "ConstitutionCanonicalizer",
        "ConstitutionCanonicalizationError",
        "ConstitutionContentAddress",
        "ConstitutionContentAddresser",
        "ConstitutionContentAddressError",
    }
)

# The RFC-0001 NAct object model (Sprint 67).
NACT_SYMBOLS = frozenset(
    {
        "NAct",
        "NActSignature",
        "NActConstitutionReference",
        "NActReference",
        "NActAuthorityDemand",
    }
)

# The RFC-0001 NAct canonical identity and issuer-key binding (Sprint 68).
NACT_IDENTITY_SYMBOLS = frozenset(
    {
        "NActIdentifierDeriver",
        "IssuerKeyIdentifierDeriver",
        "NActIdentifierMatch",
        "IssuerKeyIdentifierMatch",
        "NActIdentityError",
    }
)

# The Constitution rule-to-CRL binder (Sprint 69).
CONSTITUTION_RULE_BINDING_SYMBOLS = frozenset(
    {
        "ConstitutionRuleBinder",
        "ConstitutionRuleBindingError",
    }
)

# The Constitution predicate evaluator (Sprint 70).
CONSTITUTION_PREDICATE_EVALUATION_SYMBOLS = frozenset(
    {
        "ConstitutionPredicateEvaluator",
        "ConstitutionPredicateEvaluationOutcome",
        "ConstitutionPredicateKind",
        "ConstitutionPredicateEvaluationError",
    }
)

# The RFC-0003 §4.4 requirement-outcome model and verdict composer (Sprint 74b-1).
CONSTITUTION_VERDICT_SYMBOLS = frozenset(
    {
        "ConstitutionRequirementOutcome",
        "ConstitutionRequirementStatus",
        "ConstitutionComponentKind",
        "ConstitutionVerdict",
        "ConstitutionVerdictFinding",
        "ConstitutionVerdictLabel",
        "ConstitutionVerdictComposer",
        "ConstitutionVerdictCompositionError",
    }
)

# The RFC-0003 §3.4 / RFC-0012 requirement presence/integrity evaluation (Sprint 74b-2).
CONSTITUTION_REQUIREMENT_EVALUATION_SYMBOLS = frozenset(
    {
        "ConstitutionRequirementEvaluationInput",
        "ConstitutionRequirementEvaluationError",
        "DirectConstitutionRequirementEvaluator",
        "EpistemicArtifactContentAddresser",
        "EpistemicArtifactAddressError",
    }
)

# The RFC-0002 LegitimacyContext object model (Sprint 71).
LEGITIMACY_CONTEXT_SYMBOLS = frozenset(
    {
        "LegitimacyContext",
        "IssuerTrustRecord",
        "IssuerTrustStatus",
        "IssuerKeyValidityWindow",
        "RevocationFacts",
        "NonceLedger",
    }
)

# The RFC-0001/0002/0006 pure Direct-Verification prerequisites (Sprint 74c-1).
VERIFICATION_PREREQUISITE_SYMBOLS = frozenset(
    {
        "NActSignaturePreimageDeriver",
        "NActSignaturePreimageError",
        "NActEvaluationInputProjector",
        "NActEvaluationProjectionError",
        "IssuerKeyringRecognizer",
        "IssuerRecognition",
        "IssuerRecognitionStatus",
    }
)

# The RFC-0004 Direct Verifier orchestration (Sprint 74c-2).
DIRECT_VERIFIER_SYMBOLS = frozenset(
    {
        "DirectVerifier",
        "DirectVerificationError",
        "SignatureVerifier",
        "SignatureVerificationOutcome",
    }
)

# The RFC-0004 VerificationInput object model (Sprint 72).
VERIFICATION_INPUT_SYMBOLS = frozenset({"VerificationInput"})

# The RFC-0004 VerificationResult object model (Sprint 73).
VERIFICATION_RESULT_SYMBOLS = frozenset(
    {
        "VerificationResult",
        "VerificationDetermination",
        "VerificationScore",
        "VerificationReason",
    }
)

# The constitution package registry (Sprint 50).
CONSTITUTION_PACKAGE_REGISTRY_SYMBOLS = frozenset(
    {
        "ConstitutionPackageRegistry",
        "ConstitutionPackageRegistryError",
        "DuplicateConstitutionPackageError",
        "ConstitutionPackageNotFoundError",
    }
)

# The constitution package query (Sprint 52).
CONSTITUTION_PACKAGE_QUERY_SYMBOLS = frozenset(
    {
        "ConstitutionPackageQuery",
        "ConstitutionPackageQueryEngine",
    }
)

# The constitution package validation input (Sprint 53).
CONSTITUTION_PACKAGE_VALIDATION_INPUT_SYMBOLS = frozenset(
    {
        "ConstitutionPackageValidationInput",
    }
)

# The constitution package validation result (Sprint 54).
CONSTITUTION_PACKAGE_VALIDATION_RESULT_SYMBOLS = frozenset(
    {
        "ConstitutionPackageValidationResult",
        "ConstitutionPackageValidationReason",
        "ConstitutionPackageValidationStatus",
    }
)

# The direct constitution package validator (Sprint 55).
CONSTITUTION_PACKAGE_VALIDATOR_SYMBOLS = frozenset(
    {
        "DirectConstitutionPackageValidator",
    }
)

# The canonical constitution package serializer (Sprint 56).
CONSTITUTION_PACKAGE_CANONICALIZATION_SYMBOLS = frozenset(
    {
        "ConstitutionPackageCanonicalizer",
        "ConstitutionPackageCanonicalizationError",
    }
)

# The constitution package digest (Sprint 57).
CONSTITUTION_PACKAGE_DIGEST_SYMBOLS = frozenset(
    {
        "ConstitutionPackageDigestor",
        "ConstitutionPackageDigest",
        "ConstitutionPackageDigestError",
    }
)

# The constitution package manifest (Sprint 58).
CONSTITUTION_PACKAGE_MANIFEST_SYMBOLS = frozenset(
    {
        "ConstitutionPackageManifest",
        "ConstitutionPackageManifestBuilder",
        "ConstitutionPackageManifestError",
    }
)

# The constitution package manifest canonicalizer (Sprint 59).
CONSTITUTION_PACKAGE_MANIFEST_CANONICALIZATION_SYMBOLS = frozenset(
    {
        "ConstitutionPackageManifestCanonicalizer",
        "ConstitutionPackageManifestCanonicalizationError",
    }
)

# The constitution package manifest signature object (Sprint 60).
CONSTITUTION_PACKAGE_MANIFEST_SIGNATURE_SYMBOLS = frozenset(
    {
        "ConstitutionPackageManifestSignature",
    }
)

# The constitution package manifest signer (Sprint 61).
CONSTITUTION_PACKAGE_MANIFEST_SIGNING_SYMBOLS = frozenset(
    {
        "ConstitutionPackageManifestSigner",
        "ConstitutionPackageManifestSigningError",
    }
)

# The constitution package manifest signature verifier (Sprint 62).
CONSTITUTION_PACKAGE_MANIFEST_VERIFICATION_SYMBOLS = frozenset(
    {
        "ConstitutionPackageManifestSignatureVerifier",
        "ConstitutionPackageManifestSignatureVerificationResult",
        "ConstitutionPackageManifestVerificationError",
    }
)

# The constitution package integrity verifier (Sprint 63).
CONSTITUTION_PACKAGE_INTEGRITY_VERIFICATION_SYMBOLS = frozenset(
    {
        "ConstitutionPackageIntegrityVerifier",
        "ConstitutionPackageIntegrityVerificationResult",
        "ConstitutionPackageIntegrityStatus",
        "ConstitutionPackageIntegrityVerificationError",
    }
)

# The RFC-0007 authority record object model (Sprint 25). Includes the pure
# status-precedence helper ``dominant_authority_status``.
AUTHORITY_SYMBOLS = frozenset(
    {
        "AuthorityRecord",
        "AuthorityStatus",
        "AuthorityPrincipalReference",
        "AuthorityScope",
        "AuthorityBoundary",
        "AuthorityEvidenceReference",
        "AuthorityDelegationReference",
        "dominant_authority_status",
    }
)

# The authority record registry (Sprint 26).
AUTHORITY_REGISTRY_SYMBOLS = frozenset(
    {
        "AuthorityRecordRegistry",
        "AuthorityRecordRegistryError",
        "DuplicateAuthorityRecordError",
        "AuthorityRecordNotFoundError",
    }
)

# The authority status combination helpers (Sprint 27).
AUTHORITY_STATUS_COMBINATION_SYMBOLS = frozenset(
    {
        "combine_authority_statuses",
        "compare_authority_statuses",
    }
)

# The authority record query (Sprint 28).
AUTHORITY_QUERY_SYMBOLS = frozenset(
    {
        "AuthorityRecordQuery",
        "AuthorityRecordQueryEngine",
    }
)

# The authority resolution input (Sprint 29).
AUTHORITY_RESOLUTION_INPUT_SYMBOLS = frozenset({"AuthorityResolutionInput"})

# The authority resolution result (Sprint 30).
AUTHORITY_RESOLUTION_RESULT_SYMBOLS = frozenset(
    {
        "AuthorityResolutionResult",
        "AuthorityResolutionReason",
    }
)

# The direct authority resolver (Sprint 31).
AUTHORITY_RESOLVER_SYMBOLS = frozenset({"DirectAuthorityResolver"})

# The authority coverage matcher (Sprint 32).
AUTHORITY_COVERAGE_SYMBOLS = frozenset(
    {
        "AuthorityCoverageMatcher",
        "AuthorityCoverageError",
    }
)

# The coverage-aware authority resolver (Sprint 33).
AUTHORITY_COVERAGE_RESOLVER_SYMBOLS = frozenset({"CoverageAwareAuthorityResolver"})

# RFC-0035 delegated/representative authority services (public Runtime boundary).
DELEGATED_AUTHORITY_SYMBOLS = frozenset(
    {
        "AncestorEdgeEvidence",
        "AncestorStateEvaluator",
        "AncestorStateResult",
        "ArtifactState",
        "AuthorityResolutionOutcome",
        "AuthoritySourceRecord",
        "AuthorityStateEvidence",
        "Availability",
        "ConfirmationEvidence",
        "DELEGATED_ASSURANCE_SCHEMA",
        "DELEGATED_AUTHORITY_CANONICALIZATION_V1",
        "DELEGATED_PROOF_SCHEMA",
        "DelegatedAuthorityAssuranceEnvelope",
        "DelegatedAuthorityMaterial",
        "DelegatedAuthorityProofCore",
        "DelegatedAuthorityResolutionInput",
        "DelegatedAuthorityResolutionResult",
        "DelegatedAuthorityResolver",
        "DirectDelegatedAuthorityResolver",
        "HistoricalArtifact",
        "HistoricalArtifactClass",
        "HistoricalArtifactFailure",
        "HistoricalArtifactLoadResult",
        "HistoricalArtifactRequest",
        "HistoricalArtifactStore",
        "HistoricalDelegatedAuthorityLoader",
        "HistoricalDelegatedAuthorityVerifier",
        "HistoricalVerificationOutcome",
        "HistoricalVerificationResult",
        "JointApprovalRecord",
        "JointAuthoritySetRecord",
        "JointOutcome",
        "MAX_REDELEGATION_DEPTH",
        "MandateAcceptanceRecord",
        "MandateActivationRecord",
        "MandateEdge",
        "PrincipalAuthorityRecord",
        "REPRESENTATIVE_NACT_PROFILE_V1",
        "REPRESENTATIVE_NACT_SCHEMA_VERSION",
        "RFC_0035_CONTRACT_VERSION",
        "ReasonCode",
        "RedelegationVerificationResult",
        "RedelegationVerifier",
        "RepresentativeActBindingRecord",
        "RepresentativeIssuanceGate",
        "RepresentativeIssuanceOutcome",
        "RepresentativeIssuanceResult",
        "RepresentativeNActDraft",
        "RepresentativeNActProfileV1",
        "RepresentativeNActService",
        "RepresentativeNActSignatureVerifier",
        "RepresentativeNActSigner",
        "RepresentativeNActVerificationResult",
        "RepresentativeVerificationMaterial",
        "RepresentativeVerificationOutcome",
        "RuntimeDecision",
        "RuntimeResultRecord",
        "StatusFact",
        "UsageEvidence",
        "VerificationState",
        "build_proof_core",
        "canonical_digest",
        "canonical_payload",
        "dominant_outcome",
        "parse_profile",
        "reject_synthetic_authority_booleans",
    }
)

# RFC-0036 identity continuity, lifecycle, recovery, proof, and history.
IDENTITY_RECOVERY_SYMBOLS = frozenset(
    {
        "IDENTITY_CANONICALIZATION_V1",
        "RFC_0036_CONTRACT_VERSION",
        "AuthenticationEventBinding",
        "AuthenticationStatus",
        "AuthenticatorBinding",
        "AuthenticatorRecord",
        "BindingLifecycleStatus",
        "CompromiseReport",
        "CompromiseEvaluationResult",
        "ContinuityOutcome",
        "ContinuityResolutionInput",
        "ContinuityResolver",
        "DeviceBinding",
        "DeviceRecord",
        "HistoricalArtifactReference",
        "HistoricalIdentityArtifactStore",
        "HistoricalIdentityOutcome",
        "HistoricalIdentityVerificationResult",
        "HistoricalIdentityVerifier",
        "HistoricalVerificationRequest",
        "IdentityArtifact",
        "IdentityContinuityResult",
        "IdentityReasonCode",
        "IdentityRecord",
        "IdentityRecoveryAssuranceEnvelope",
        "IdentityRecoveryProofCore",
        "IdentityLifecycleService",
        "LifecycleVerificationResult",
        "QuarantineRecord",
        "QuarantineRequirement",
        "ReconciliationEvaluator",
        "ReconciliationOutcome",
        "ReconciliationResult",
        "RecoveryApprovalBinding",
        "RecoveryApprovalDecision",
        "RecoveryEvidenceBinding",
        "RecoveryOutcome",
        "RecoveryPolicyCore",
        "RecoveryRequestCore",
        "RecoveryResolutionInput",
        "RecoveryResolutionResult",
        "RecoveryResolver",
        "ReplacementBinding",
        "build_identity_recovery_proof",
        "dominant_recovery_outcome",
        "identity_reason_outcome",
        "verify_identity_artifact",
    }
)

# Every public (non-underscore) class the Runtime exposes.
PUBLIC_CLASSES = (
    MODEL_SYMBOLS
    | RESULT_SYMBOLS
    | REGISTRY_SYMBOLS
    | BUILDER_SYMBOLS
    | INTAKE_SYMBOLS
    | PLAN_SYMBOLS
    | CRL_SYMBOLS
    | CRL_LOADER_SYMBOLS
    | CRL_RULE_SET_SYMBOLS
    | PROJECTION_SYMBOLS
    | EVALUATOR_SYMBOLS
    | RULE_SET_EVALUATOR_SYMBOLS
    | EVALUATION_RECORD_SYMBOLS
    | CANONICALIZER_SYMBOLS
    | DIGEST_SYMBOLS
    | MANIFEST_SYMBOLS
    | MANIFEST_CANONICALIZER_SYMBOLS
    | MANIFEST_SIGNATURE_SYMBOLS
    | AUTHORITY_SYMBOLS
    | AUTHORITY_REGISTRY_SYMBOLS
    | AUTHORITY_STATUS_COMBINATION_SYMBOLS
    | AUTHORITY_QUERY_SYMBOLS
    | AUTHORITY_RESOLUTION_INPUT_SYMBOLS
    | AUTHORITY_RESOLUTION_RESULT_SYMBOLS
    | AUTHORITY_RESOLVER_SYMBOLS
    | AUTHORITY_COVERAGE_SYMBOLS
    | AUTHORITY_COVERAGE_RESOLVER_SYMBOLS
    | ATTESTATION_SYMBOLS
    | ATTESTATION_REGISTRY_SYMBOLS
    | ATTESTATION_QUERY_SYMBOLS
    | ATTESTATION_LIFECYCLE_SYMBOLS
    | ATTESTATION_VALIDATION_INPUT_SYMBOLS
    | ATTESTATION_VALIDATION_RESULT_SYMBOLS
    | ATTESTATION_VALIDATOR_SYMBOLS
    | TRUST_POLICY_SYMBOLS
    | TRUST_POLICY_REGISTRY_SYMBOLS
    | TRUST_POLICY_QUERY_SYMBOLS
    | TRUST_EVALUATION_INPUT_SYMBOLS
    | TRUST_EVALUATION_RESULT_SYMBOLS
    | TRUST_RESULT_COMBINATION_SYMBOLS
    | TRUST_POLICY_EVALUATOR_SYMBOLS
    | CONSTITUTION_PACKAGE_SYMBOLS
    | CONSTITUTION_PACKAGE_REGISTRY_SYMBOLS
    | CONSTITUTION_PACKAGE_QUERY_SYMBOLS
    | CONSTITUTION_PACKAGE_VALIDATION_INPUT_SYMBOLS
    | CONSTITUTION_PACKAGE_VALIDATION_RESULT_SYMBOLS
    | CONSTITUTION_PACKAGE_VALIDATOR_SYMBOLS
    | CONSTITUTION_PACKAGE_CANONICALIZATION_SYMBOLS
    | CONSTITUTION_PACKAGE_DIGEST_SYMBOLS
    | CONSTITUTION_PACKAGE_MANIFEST_SYMBOLS
    | CONSTITUTION_PACKAGE_MANIFEST_CANONICALIZATION_SYMBOLS
    | CONSTITUTION_PACKAGE_MANIFEST_SIGNATURE_SYMBOLS
    | CONSTITUTION_PACKAGE_MANIFEST_SIGNING_SYMBOLS
    | CONSTITUTION_PACKAGE_MANIFEST_VERIFICATION_SYMBOLS
    | CONSTITUTION_PACKAGE_INTEGRITY_VERIFICATION_SYMBOLS
    | CONSTITUTION_SYMBOLS
    | CONSTITUTION_RESOLUTION_SYMBOLS
    | CONSTITUTION_CANONICALIZATION_SYMBOLS
    | NACT_SYMBOLS
    | NACT_IDENTITY_SYMBOLS
    | CONSTITUTION_RULE_BINDING_SYMBOLS
    | CONSTITUTION_PREDICATE_EVALUATION_SYMBOLS
    | CONSTITUTION_VERDICT_SYMBOLS
    | CONSTITUTION_REQUIREMENT_EVALUATION_SYMBOLS
    | LEGITIMACY_CONTEXT_SYMBOLS
    | VERIFICATION_PREREQUISITE_SYMBOLS
    | DIRECT_VERIFIER_SYMBOLS
    | VERIFICATION_INPUT_SYMBOLS
    | VERIFICATION_RESULT_SYMBOLS
    | DELEGATED_AUTHORITY_SYMBOLS
    | IDENTITY_RECOVERY_SYMBOLS
)

# The exact, intended public API of the Runtime as of Sprint 17. If this set
# changes, it must change deliberately and with review.
EXPECTED_PUBLIC_API = frozenset(PUBLIC_CLASSES | {"__version__"})


def test_runtime_imports_cleanly() -> None:
    """The Runtime package imports without error or side effects."""
    assert intentics.runtime is not None


def test_all_matches_expected_public_api() -> None:
    """``__all__`` declares exactly the intended public API, with no duplicates."""
    assert set(intentics.runtime.__all__) == EXPECTED_PUBLIC_API
    assert len(intentics.runtime.__all__) == len(EXPECTED_PUBLIC_API)


def test_every_public_symbol_is_accessible() -> None:
    """Every name promised in ``__all__`` is actually importable."""
    for name in intentics.runtime.__all__:
        assert hasattr(intentics.runtime, name)


def test_public_names_are_exactly_the_public_classes() -> None:
    """The only public (non-underscore) names are the intended classes.

    ``__version__`` is a dunder and excluded by the filter, so the visible
    public names should be exactly the constitutional object model plus the
    result envelope. No internal module (e.g. ``_internal``) or helper leaks.
    """
    public_names = {name for name in dir(intentics.runtime) if not name.startswith("_")}
    assert public_names == set(PUBLIC_CLASSES)


def test_star_import_exposes_only_public_api() -> None:
    """``from intentics.runtime import *`` binds exactly the public API."""
    namespace: dict[str, object] = {}
    exec("from intentics.runtime import *", namespace)
    namespace.pop("__builtins__", None)
    assert set(namespace) == EXPECTED_PUBLIC_API


def test_runtime_version_matches_package_version() -> None:
    """The Runtime re-exports the single source-of-truth package version."""
    assert intentics.runtime.__version__ == intentics.__version__
