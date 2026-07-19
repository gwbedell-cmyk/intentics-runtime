"""Public API of the Intentics Runtime.

The Runtime is the **sole** location for constitutional computation. All
constitutional logic — now and in the future — lives inside this package.
Applications and examples are *consumers* of the Runtime; they contain no
constitutional logic of their own. See ``docs/architecture.md`` for the full
boundary rules.

Import contract
---------------
* Consumers must import the Runtime only through this public API
  (``intentics.runtime``).
* Anything defined in an underscore-prefixed submodule — for example
  ``intentics.runtime._internal`` — is **private**. It is not part of the
  public API and may change without notice. Consumers must not import it.
* The public API is exactly the names listed in ``__all__`` below. Nothing
  else should be relied upon.

Status (Sprint 2)
-----------------
This package currently defines the package **boundary** and the **import
contract** only. It does not implement constitutional computation. No
testimony, evidence, compiler, verifier, or execution behaviour exists yet;
each of those will be designed and built in a later, individually reviewed
sprint.

Note: this module intentionally does not use ``from __future__ import
annotations``. That statement would bind a public ``annotations`` name into
this namespace, which must remain limited to the declared public API.
"""

from intentics import __version__
from intentics.runtime._internal.attestation import (
    Attestation,
    AttestationClaimType,
    AttestationEvidenceReference,
    AttestationLifecycleStatus,
    AttestationPrincipalReference,
    AttestationSignatureReference,
    AttestationSubjectReference,
    AttestationSubjectType,
    dominant_attestation_lifecycle_status,
)
from intentics.runtime._internal.attestation_lifecycle import (
    combine_attestation_lifecycle_statuses,
    compare_attestation_lifecycle_statuses,
)
from intentics.runtime._internal.attestation_query import (
    AttestationQuery,
    AttestationQueryEngine,
)
from intentics.runtime._internal.attestation_registry import (
    AttestationNotFoundError,
    AttestationRegistry,
    AttestationRegistryError,
    DuplicateAttestationError,
)
from intentics.runtime._internal.attestation_validation_input import (
    AttestationValidationInput,
)
from intentics.runtime._internal.attestation_validation_result import (
    AttestationStructuralStatus,
    AttestationTrustStatus,
    AttestationValidationReason,
    AttestationValidationResult,
)
from intentics.runtime._internal.attestation_validator import (
    DirectAttestationValidator,
)
from intentics.runtime._internal.authority import (
    AuthorityBoundary,
    AuthorityDelegationReference,
    AuthorityEvidenceReference,
    AuthorityPrincipalReference,
    AuthorityRecord,
    AuthorityScope,
    AuthorityStatus,
    dominant_authority_status,
)
from intentics.runtime._internal.authority_coverage import (
    AuthorityCoverageError,
    AuthorityCoverageMatcher,
)
from intentics.runtime._internal.authority_coverage_resolver import (
    CoverageAwareAuthorityResolver,
)
from intentics.runtime._internal.authority_query import (
    AuthorityRecordQuery,
    AuthorityRecordQueryEngine,
)
from intentics.runtime._internal.authority_registry import (
    AuthorityRecordNotFoundError,
    AuthorityRecordRegistry,
    AuthorityRecordRegistryError,
    DuplicateAuthorityRecordError,
)
from intentics.runtime._internal.authority_resolution_input import (
    AuthorityResolutionInput,
)
from intentics.runtime._internal.authority_resolution_result import (
    AuthorityResolutionReason,
    AuthorityResolutionResult,
)
from intentics.runtime._internal.authority_resolver import DirectAuthorityResolver
from intentics.runtime._internal.authority_status import (
    combine_authority_statuses,
    compare_authority_statuses,
)
from intentics.runtime._internal.builder import ConstitutionalRequestBuilder
from intentics.runtime._internal.constitution import (
    Constitution,
    ConstitutionBoundary,
    ConstitutionConstraint,
    ConstitutionRequirement,
    ConstitutionWeight,
)
from intentics.runtime._internal.constitution_canonicalization import (
    ConstitutionCanonicalizationError,
    ConstitutionCanonicalizer,
)
from intentics.runtime._internal.constitution_content_address import (
    ConstitutionContentAddress,
    ConstitutionContentAddresser,
    ConstitutionContentAddressError,
)
from intentics.runtime._internal.constitution_package import (
    ConstitutionPackage,
    ConstitutionPackageAttestationReference,
    ConstitutionPackageAuthorityReference,
    ConstitutionPackageIssuerReference,
    ConstitutionPackageSignatureReference,
    ConstitutionPackageTrustPolicyReference,
)
from intentics.runtime._internal.constitution_package_canonicalization import (
    ConstitutionPackageCanonicalizationError,
    ConstitutionPackageCanonicalizer,
)
from intentics.runtime._internal.constitution_package_digest import (
    ConstitutionPackageDigest,
    ConstitutionPackageDigestError,
    ConstitutionPackageDigestor,
)
from intentics.runtime._internal.constitution_package_integrity_verification import (
    ConstitutionPackageIntegrityStatus,
    ConstitutionPackageIntegrityVerificationError,
    ConstitutionPackageIntegrityVerificationResult,
    ConstitutionPackageIntegrityVerifier,
)
from intentics.runtime._internal.constitution_package_manifest import (
    ConstitutionPackageManifest,
    ConstitutionPackageManifestBuilder,
    ConstitutionPackageManifestError,
)
from intentics.runtime._internal.constitution_package_manifest_canonicalization import (
    ConstitutionPackageManifestCanonicalizationError,
    ConstitutionPackageManifestCanonicalizer,
)
from intentics.runtime._internal.constitution_package_manifest_signature import (
    ConstitutionPackageManifestSignature,
)
from intentics.runtime._internal.constitution_package_manifest_signing import (
    ConstitutionPackageManifestSigner,
    ConstitutionPackageManifestSigningError,
)
from intentics.runtime._internal.constitution_package_manifest_verification import (
    ConstitutionPackageManifestSignatureVerificationResult,
    ConstitutionPackageManifestSignatureVerifier,
    ConstitutionPackageManifestVerificationError,
)
from intentics.runtime._internal.constitution_package_query import (
    ConstitutionPackageQuery,
    ConstitutionPackageQueryEngine,
)
from intentics.runtime._internal.constitution_package_registry import (
    ConstitutionPackageNotFoundError,
    ConstitutionPackageRegistry,
    ConstitutionPackageRegistryError,
    DuplicateConstitutionPackageError,
)
from intentics.runtime._internal.constitution_package_validation_input import (
    ConstitutionPackageValidationInput,
)
from intentics.runtime._internal.constitution_package_validation_result import (
    ConstitutionPackageValidationReason,
    ConstitutionPackageValidationResult,
    ConstitutionPackageValidationStatus,
)
from intentics.runtime._internal.constitution_package_validator import (
    DirectConstitutionPackageValidator,
)
from intentics.runtime._internal.constitution_predicate_evaluation import (
    ConstitutionPredicateEvaluationError,
    ConstitutionPredicateEvaluationOutcome,
    ConstitutionPredicateEvaluator,
    ConstitutionPredicateKind,
)
from intentics.runtime._internal.constitution_requirement_evaluation import (
    ConstitutionRequirementEvaluationError,
    ConstitutionRequirementEvaluationInput,
    DirectConstitutionRequirementEvaluator,
)
from intentics.runtime._internal.constitution_resolution import (
    ConstitutionResolution,
    ConstitutionResolutionReason,
    ConstitutionResolutionStatus,
    TrustedConstitutionResolver,
)
from intentics.runtime._internal.constitution_rule_binding import (
    ConstitutionRuleBinder,
    ConstitutionRuleBindingError,
)
from intentics.runtime._internal.constitution_verdict import (
    ConstitutionComponentKind,
    ConstitutionRequirementOutcome,
    ConstitutionRequirementStatus,
    ConstitutionVerdict,
    ConstitutionVerdictComposer,
    ConstitutionVerdictCompositionError,
    ConstitutionVerdictFinding,
    ConstitutionVerdictLabel,
)
from intentics.runtime._internal.crl import (
    CRLExpression,
    CRLFieldReference,
    CRLLiteral,
    CRLOperator,
    CRLResultLabel,
    CRLRule,
    CRLSetLiteral,
    CRLValueType,
)
from intentics.runtime._internal.crl_loader import CRLRuleLoader, CRLRuleLoadError
from intentics.runtime._internal.crl_rule_set import (
    CRLRuleNotFoundError,
    CRLRuleSet,
    CRLRuleSetError,
    DuplicateCRLRuleError,
)
from intentics.runtime._internal.delegated_authority import (
    DELEGATED_AUTHORITY_CANONICALIZATION_V1,
    REPRESENTATIVE_NACT_PROFILE_V1,
    RFC_0035_CONTRACT_VERSION,
    AuthorityResolutionOutcome,
    AuthorityStateEvidence,
    DelegatedAuthorityResolver,
    HistoricalArtifactLoadResult,
    HistoricalDelegatedAuthorityLoader,
    RepresentativeNActProfileV1,
)
from intentics.runtime._internal.delegated_authority import (
    AuthorityResolutionInput as DelegatedAuthorityResolutionInput,
)
from intentics.runtime._internal.delegated_authority import (
    AuthorityResolutionResult as DelegatedAuthorityResolutionResult,
)
from intentics.runtime._internal.delegated_authority_history import (
    DELEGATED_ASSURANCE_SCHEMA,
    DELEGATED_PROOF_SCHEMA,
    DelegatedAuthorityAssuranceEnvelope,
    DelegatedAuthorityProofCore,
    HistoricalArtifact,
    HistoricalArtifactClass,
    HistoricalArtifactFailure,
    HistoricalArtifactRequest,
    HistoricalArtifactStore,
    HistoricalDelegatedAuthorityVerifier,
    HistoricalVerificationOutcome,
    HistoricalVerificationResult,
    build_proof_core,
)
from intentics.runtime._internal.delegated_authority_nact import (
    REPRESENTATIVE_NACT_SCHEMA_VERSION,
    RepresentativeIssuanceGate,
    RepresentativeIssuanceOutcome,
    RepresentativeIssuanceResult,
    RepresentativeNActDraft,
    RepresentativeNActService,
    RepresentativeNActSignatureVerifier,
    RepresentativeNActSigner,
    RepresentativeNActVerificationResult,
    RepresentativeVerificationMaterial,
    RepresentativeVerificationOutcome,
    canonical_digest,
    canonical_payload,
    parse_profile,
)
from intentics.runtime._internal.delegated_authority_service import (
    MAX_REDELEGATION_DEPTH,
    AncestorEdgeEvidence,
    AncestorStateEvaluator,
    AncestorStateResult,
    ArtifactState,
    AuthoritySourceRecord,
    Availability,
    ConfirmationEvidence,
    DelegatedAuthorityMaterial,
    DirectDelegatedAuthorityResolver,
    JointApprovalRecord,
    JointAuthoritySetRecord,
    JointOutcome,
    MandateAcceptanceRecord,
    MandateActivationRecord,
    MandateEdge,
    PrincipalAuthorityRecord,
    ReasonCode,
    RedelegationVerificationResult,
    RedelegationVerifier,
    RepresentativeActBindingRecord,
    RuntimeDecision,
    RuntimeResultRecord,
    StatusFact,
    UsageEvidence,
    VerificationState,
    dominant_outcome,
    reject_synthetic_authority_booleans,
)
from intentics.runtime._internal.direct_verifier import (
    DirectVerificationError,
    DirectVerifier,
    SignatureVerificationOutcome,
    SignatureVerifier,
)
from intentics.runtime._internal.epistemic_artifact_address import (
    EpistemicArtifactAddressError,
    EpistemicArtifactContentAddresser,
)
from intentics.runtime._internal.evaluation_record import (
    ConstitutionalEvaluationRecord,
)
from intentics.runtime._internal.evaluation_recorder import (
    ConstitutionalEvaluationRecorder,
)
from intentics.runtime._internal.evaluator import (
    CRLEvaluationError,
    CRLEvaluationResult,
    CRLPrimitiveEvaluator,
)
from intentics.runtime._internal.identity_recovery_contract import (
    IDENTITY_CANONICALIZATION_V1,
    RFC_0036_CONTRACT_VERSION,
    AuthenticationEventBinding,
    AuthenticationStatus,
    AuthenticatorBinding,
    AuthenticatorRecord,
    BindingLifecycleStatus,
    CompromiseEvaluationResult,
    CompromiseReport,
    ContinuityOutcome,
    ContinuityResolutionInput,
    ContinuityResolver,
    DeviceBinding,
    DeviceRecord,
    HistoricalArtifactReference,
    HistoricalIdentityOutcome,
    HistoricalIdentityVerificationResult,
    HistoricalIdentityVerifier,
    HistoricalVerificationRequest,
    IdentityArtifact,
    IdentityContinuityResult,
    IdentityLifecycleService,
    IdentityReasonCode,
    IdentityRecord,
    IdentityRecoveryAssuranceEnvelope,
    IdentityRecoveryProofCore,
    LifecycleVerificationResult,
    QuarantineRecord,
    QuarantineRequirement,
    ReconciliationEvaluator,
    ReconciliationOutcome,
    ReconciliationResult,
    RecoveryApprovalBinding,
    RecoveryApprovalDecision,
    RecoveryEvidenceBinding,
    RecoveryOutcome,
    RecoveryPolicyCore,
    RecoveryRequestCore,
    RecoveryResolutionInput,
    RecoveryResolutionResult,
    RecoveryResolver,
    ReplacementBinding,
    build_identity_recovery_proof,
    dominant_recovery_outcome,
    identity_reason_outcome,
    verify_identity_artifact,
)
from intentics.runtime._internal.identity_recovery_contract import (
    HistoricalArtifactStore as HistoricalIdentityArtifactStore,
)
from intentics.runtime._internal.intake import ConstitutionalIntakeValidator
from intentics.runtime._internal.issuer_recognition import (
    IssuerKeyringRecognizer,
    IssuerRecognition,
    IssuerRecognitionStatus,
)
from intentics.runtime._internal.legitimacy_context import (
    IssuerKeyValidityWindow,
    IssuerTrustRecord,
    IssuerTrustStatus,
    LegitimacyContext,
    NonceLedger,
    RevocationFacts,
)
from intentics.runtime._internal.manifest_canonicalization import (
    EvaluationManifestCanonicalizationError,
    EvaluationManifestCanonicalizer,
)
from intentics.runtime._internal.manifest_signature import (
    EvaluationManifestSignature,
)
from intentics.runtime._internal.manifest_signer import (
    EvaluationManifestSigner,
    EvaluationManifestSigningError,
)
from intentics.runtime._internal.manifest_verifier import (
    EvaluationManifestSignatureVerificationResult,
    EvaluationManifestSignatureVerifier,
    EvaluationManifestVerificationError,
)
from intentics.runtime._internal.model import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionalContext,
    ConstitutionalRequest,
)
from intentics.runtime._internal.nact import (
    NAct,
    NActAuthorityDemand,
    NActConstitutionReference,
    NActReference,
    NActSignature,
)
from intentics.runtime._internal.nact_evaluation_projection import (
    NActEvaluationInputProjector,
    NActEvaluationProjectionError,
)
from intentics.runtime._internal.nact_identity import (
    IssuerKeyIdentifierDeriver,
    IssuerKeyIdentifierMatch,
    NActIdentifierDeriver,
    NActIdentifierMatch,
    NActIdentityError,
)
from intentics.runtime._internal.nact_signature_preimage import (
    NActSignaturePreimageDeriver,
    NActSignaturePreimageError,
)
from intentics.runtime._internal.plan import (
    ConstitutionalEvaluationPlan,
    ConstitutionalEvaluationStep,
)
from intentics.runtime._internal.projection import (
    ConstitutionalEvaluationInput,
    EvaluationInputProjector,
)
from intentics.runtime._internal.record_canonicalization import (
    EvaluationRecordCanonicalizationError,
    EvaluationRecordCanonicalizer,
)
from intentics.runtime._internal.record_digest import (
    EvaluationRecordDigest,
    EvaluationRecordDigestError,
    EvaluationRecordDigestor,
)
from intentics.runtime._internal.record_manifest import (
    EvaluationRecordManifest,
    EvaluationRecordManifestBuilder,
)
from intentics.runtime._internal.registry import (
    ConstitutionalConstraintRegistry,
    ConstraintNotFoundError,
    ConstraintRegistryError,
    DuplicateConstraintError,
)
from intentics.runtime._internal.result import (
    ResultStatus,
    RuntimeErrorDetail,
    RuntimeResult,
)
from intentics.runtime._internal.rule_set_evaluator import (
    CRLRuleEvaluationOutcome,
    CRLRuleSetEvaluationResult,
    CRLRuleSetEvaluator,
)
from intentics.runtime._internal.trust_evaluation_input import TrustEvaluationInput
from intentics.runtime._internal.trust_evaluation_result import (
    TrustEvaluationReason,
    TrustEvaluationResult,
)
from intentics.runtime._internal.trust_policy import (
    TrustAnchorReference,
    TrustPolicy,
    TrustPolicyRequirementSet,
)
from intentics.runtime._internal.trust_policy_evaluator import (
    DirectTrustPolicyEvaluator,
)
from intentics.runtime._internal.trust_policy_query import (
    TrustPolicyQuery,
    TrustPolicyQueryEngine,
)
from intentics.runtime._internal.trust_policy_registry import (
    DuplicateTrustPolicyError,
    TrustPolicyNotFoundError,
    TrustPolicyRegistry,
    TrustPolicyRegistryError,
)
from intentics.runtime._internal.trust_result_combination import (
    combine_trust_result_statuses,
    compare_trust_result_statuses,
    dominant_trust_result_status,
)
from intentics.runtime._internal.trust_status import TrustResultStatus
from intentics.runtime._internal.verification_input import VerificationInput
from intentics.runtime._internal.verification_result import (
    VerificationDetermination,
    VerificationReason,
    VerificationResult,
    VerificationScore,
)

# The public API surface of the Runtime.
#
# Every name a consumer is permitted to rely on must appear here explicitly;
# adding a symbol to the Runtime's public API is a deliberate act, reviewed like
# any other.
#
# The constitutional object model is *descriptive only* — typed data structures
# for constitutional inputs and boundaries. The result envelope
# (RuntimeResult / RuntimeErrorDetail / ResultStatus) is *infrastructural only*
# — a typed container for the outcome of future Runtime operations. The
# constraint registry (ConstitutionalConstraintRegistry and its errors) is
# *infrastructural storage only* — it holds and retrieves constraints but never
# evaluates them. The request builder (ConstitutionalRequestBuilder) is
# *infrastructural construction only* — it assembles a ConstitutionalRequest but
# never evaluates it. The intake validator (ConstitutionalIntakeValidator) is
# *structural intake only* — it reports whether a request is structurally
# admissible, and makes no constitutional decision. None of these implement any
# decision, verification, testimony, evidence, compiler, scoring, escalation, or
# enforcement behaviour. The evaluation plan (ConstitutionalEvaluationPlan and
# ConstitutionalEvaluationStep) is *descriptive only* — it records the intended
# order of a future constraint evaluation but performs none of it. The CRL rule
# model (CRLRule, CRLExpression, CRLOperator, CRLValueType, CRLResultLabel,
# CRLLiteral, CRLSetLiteral, CRLFieldReference) is a *descriptive representation*
# of a Constitutional Rule Language rule (RFC-0005): it is typed and structurally
# validated but parses nothing, compiles nothing, and evaluates nothing.
# CRLResultLabel names the RFC-0005 result labels structurally; no code produces
# one, because producing a result is evaluation. The CRL rule loader
# (CRLRuleLoader, CRLRuleLoadError) is the *admission path* that turns serialized
# rule data into typed CRLRule objects (RFC-0005): it validates structure and
# rejects unknown fields (RFC-0005 §17) but evaluates nothing. Loading a rule is
# not evaluating a rule. The CRL rule set (CRLRuleSet and its errors) is a
# descriptive, in-memory collection of loaded CRLRule objects keyed by rule_id —
# the CRL analogue of the constraint registry; it stores and retrieves rules but
# evaluates none of them. The CRL primitive evaluator (CRLPrimitiveEvaluator,
# CRLEvaluationResult, CRLEvaluationError) is the first module that performs
# actual CRL evaluation: it evaluates a *single* rule's primitive predicates
# against the closed RFC-0006 input and returns granted / not_granted /
# indeterminate. It is pure, never guesses a missing fact, never coerces types,
# and is not a rule-set/constitution evaluation, verifier, or allow/deny decision.
# The CRL rule set evaluator (CRLRuleSetEvaluator, CRLRuleSetEvaluationResult,
# CRLRuleEvaluationOutcome) runs that single-rule evaluator over every rule in a
# CRLRuleSet, in insertion order, and returns the ordered per-rule outcomes — each
# a verdict or a structured error (collect-all-errors). It preserves per-rule
# results faithfully; it aggregates nothing and decides nothing. It is not a
# constitution evaluation, a verifier, or an allow/deny/authorize decision, and a
# malformed/unsupported rule remains an error, never a verdict.
# The constitutional evaluation record (ConstitutionalEvaluationRecord) is an
# immutable, in-memory *audit record*: it binds references to the request, the
# closed input, and the rule set, and embeds a CRLRuleSetEvaluationResult verbatim.
# It carries a caller-supplied operational timestamp for the record (pure CRL
# verdicts stay timestamp-free) and interprets nothing: no aggregate verdict, no
# summary/counts, and no allow/deny/authorize/score/decision surface. Recording an
# evaluation is not deciding it. The constitutional evaluation recorder
# (ConstitutionalEvaluationRecorder) is the controlled construction path for those
# records: it derives the references from a closed input and a rule-set result,
# enforces trace/result integrity, and mints an operational record id/timestamp
# when omitted. It constructs records only — it never persists, hashes, signs,
# verifies, interprets, evaluates, or decides. The evaluation-record canonicalizer
# (EvaluationRecordCanonicalizer, EvaluationRecordCanonicalizationError) produces
# the deterministic canonical UTF-8 JSON form of a record — sorted object keys,
# stable separators — the stable substrate future hashing/signing/verifier layers
# will consume. It is a pure re-encoding: it mutates nothing and adds nothing (no
# hash, signature, attestation, verifier result, decision, or aggregate surface).
# Canonicalization is not proof. The evaluation-record digestor
# (EvaluationRecordDigestor, EvaluationRecordDigest, EvaluationRecordDigestError)
# computes a deterministic SHA-256 fingerprint over those canonical bytes, recorded
# as a lowercase-hex value with its algorithm and canonicalization-policy id. It is
# a fingerprint only — not a signature, signer, public key, attestation, verifier
# result, or any decision/aggregate surface. A digest is not proof and not
# verification. The evaluation-record manifest (EvaluationRecordManifest,
# EvaluationRecordManifestBuilder) is a portable description of digest provenance —
# which record was digested, under which canonicalization policy, with which
# algorithm, yielding which digest value, plus the Runtime version and an
# operational timestamp. The builder derives those fields from a digest (and
# reconciles any asserted identity against it, failing clearly on a mismatch). A
# manifest is a description only — no signature, signer, key, attestation, verifier
# result, or any decision/aggregate surface. A manifest is not proof and not
# verification. The evaluation-manifest canonicalizer
# (EvaluationManifestCanonicalizer, EvaluationManifestCanonicalizationError)
# produces the deterministic canonical UTF-8 JSON form of a manifest — sorted
# object keys, stable separators — the stable payload future signing/verifier
# layers will consume (a manifest is signed by signing its canonical bytes). It is
# a pure re-encoding: it mutates nothing and adds nothing (no signature, signer,
# key, attestation, verifier result, decision, or aggregate surface). Canonical
# manifest serialization is not a signature and not proof. The evaluation-manifest
# signature object (EvaluationManifestSignature) is a typed container for future
# signature material over a canonical manifest payload — manifest/record identity,
# canonicalization policy, algorithm, signature value, optional signer/public-key
# references, and provenance. It performs NO cryptography: it neither signs nor
# verifies, never checks whether the value is cryptographically correct, never
# inspects the canonical bytes, and holds no private key or secret material. It is
# a data object, not an operation. The evaluation-manifest signer
# (EvaluationManifestSigner, EvaluationManifestSigningError) is the controlled
# signing operation: it canonicalizes a manifest (Sprint 21), asks a
# caller-supplied signing callable (bytes -> str) to sign those bytes, and returns
# an EvaluationManifestSignature. Key management is out of scope — the signer never
# generates, stores, loads, or sees keys (they stay with the caller's callable) and
# never calls an external service. Signing is not verification, not attestation,
# and not a constitutional decision. The evaluation-manifest signature verifier
# (EvaluationManifestSignatureVerifier, EvaluationManifestSignatureVerificationResult,
# EvaluationManifestVerificationError) is the controlled verification operation: it
# checks a signature against a manifest's canonical form (Sprint 21) using a
# caller-supplied verification callable (bytes, signature -> bool), after a
# structural binding precheck (manifest/record/trace identity and canonicalization
# policy). It returns a verification result reporting verified true/false with a
# structured error detail when the attempt cannot complete. Key management is out of
# scope — the verifier never generates, stores, loads, or sees keys (they stay with
# the caller's callable) and never calls an external service. Verification answers
# only whether a signature verifies against a canonical payload: it is not
# attestation, not trust, not constitutional legitimacy, and not a decision; it never
# inspects constitutional verdicts and evaluates no rule or constitution.
# The evaluation input projection
# (ConstitutionalEvaluationInput, EvaluationInputProjector) builds the *closed*
# RFC-0006 input (the nact/context namespaces) that a future CRL evaluator will
# read: it admits only explicit data, keeps missing data missing, mutates no
# request, and evaluates nothing. Projecting an input is not evaluating one.
# The authority record object model (AuthorityRecord and its typed parts —
# AuthorityStatus, AuthorityPrincipalReference, AuthorityScope, AuthorityBoundary,
# AuthorityEvidenceReference, AuthorityDelegationReference) is the first Phase 2
# module: a *descriptive, typed representation* of RFC-0007 constitutional
# authority — a grant binding an issuer to a subject over scopes/purposes, within
# optional boundaries/jurisdiction/window, with optional delegation/evidence
# references. Authority is a first-class Runtime concept and is deliberately NOT
# identity, signature, attestation, trust, or an authorization decision: an
# `active` record is not "trusted" and not "authorized", and a valid signature is
# not authority. Status is *represented, not computed* — the caller supplies an
# AuthorityStatus; nothing here derives active/expired/revoked/suspended/
# indeterminate from time, revocation material, delegation chains, or external
# records (the window is validated for structural consistency only). It resolves
# no authority, evaluates no chain, checks no revocation, applies no trust,
# validates no attestation, evaluates no package, and makes no decision.
# dominant_authority_status is a pure ordering helper over the RFC-0007 §20.3
# status precedence (revoked ► suspended ► expired ► indeterminate ► active): it
# combines two already-supplied status values and resolves nothing from external
# facts. The authority record registry (AuthorityRecordRegistry and its errors —
# AuthorityRecordRegistryError, DuplicateAuthorityRecordError,
# AuthorityRecordNotFoundError) is *infrastructural storage only* — the
# authority-layer analogue of the constraint registry and CRL rule set. It stores,
# deduplicates, retrieves, and lists AuthorityRecord objects keyed by the
# (authority_id, authority_version) identity pair (RFC-0007 §22), preserves
# insertion order, and is append-only. It resolves no authority, evaluates no
# delegation chain, checks no revocation, selects no superseding version, applies
# no trust, and makes no decision: storing authority is not resolving it, and a
# held `active` record is neither trusted nor authorized. The authority status
# combination helpers (combine_authority_statuses, compare_authority_statuses)
# are pure functions over the RFC-0007 §20.3 precedence
# (revoked ► suspended ► expired ► indeterminate ► active), complementing the
# Sprint 25 pairwise dominant_authority_status: compare orders two known statuses,
# and combine folds a sequence of known statuses into the single dominant one
# (an empty sequence yields indeterminate — nothing to determine from). They
# combine *already-known* status values only: they resolve no authority, select no
# version, evaluate no chain, check no revocation, apply no trust, read no clock or
# record, and make no decision. The authority record query (AuthorityRecordQuery,
# AuthorityRecordQueryEngine) is *deterministic candidate selection only*: the
# query is typed filter criteria over explicit record fields (matched by literal
# equality/membership, AND-combined), and the engine returns the matching records
# from a snapshotted registry/iterable in source order. An empty query returns all
# records; no match returns an empty tuple; status filtering is exact-value (no
# precedence). Querying candidates is not resolving authority: it selects no
# version, collapses/supersedes nothing, evaluates no chain, checks no revocation,
# computes no status from dates, applies no trust, and makes no decision. The
# authority resolution input (AuthorityResolutionInput) is the *closed, typed input*
# a future authority resolver may consume: it binds the RFC-0007 §7 authority demand
# (subject_principal_id, required_purpose, optional required_scope/jurisdiction/
# evaluation_time) to the explicitly admitted candidate_authority_records. It is
# closed by construction — no registry/network/filesystem/clock access, no hidden
# context, no inference from missing data — and it preserves candidate records
# verbatim and in order (duplicates and versions kept). evaluation_time is optional
# input data only (never sourced from a clock). It answers no authority question: it
# selects no version, collapses/supersedes nothing, evaluates no chain, checks no
# revocation, computes no status, applies no precedence or trust, and makes no
# decision. The authority resolution result (AuthorityResolutionResult, and its
# AuthorityResolutionReason) is the *typed output shape* a future resolver will
# return: it echoes the demand and carries a resolved_status (an RFC-0007 state),
# the matched_authority_records the status was drawn from, optional
# unresolved_reasons (why an outcome is indeterminate/negative, §27-§28), an
# optional error (RuntimeErrorDetail, for a malformed attempt), and metadata. It is
# shape only — it validates structure and preserves matched records verbatim
# (indeterminate may carry no matches; a determinate status must cite at least one,
# a coherence invariant, not status computation). It computes no status, applies no
# precedence, resolves nothing, and carries no trust status, attestation status,
# decision, allow/deny/authorize/enforce/escalate, score, or legitimacy field. The
# direct authority resolver (DirectAuthorityResolver) is the first resolver
# behavior: it consumes one closed AuthorityResolutionInput and returns one
# AuthorityResolutionResult using *direct matches over the input's candidate records
# only* (literal subject/purpose/scope/jurisdiction matching, the Sprint 28 query
# semantics), combining matched statuses under the RFC-0007 §20.3 precedence (the
# Sprint 27 helper). It reads only the input - no registry, query-of-registry,
# clock, file, network, or app state - and evaluates no delegation chain, checks no
# revocation, selects no version, applies no supersession or trust, and makes no
# decision. No direct match yields indeterminate with a structured reason (never
# "denied"/"revoked"); a matched active record is neither trusted nor authorized.
# The authority coverage matcher (AuthorityCoverageMatcher, AuthorityCoverageError)
# isolates RFC-0007 *coverage* semantics into a pure helper: wildcard purpose "*"
# (§13), wildcard scope operations/resources "*" over an exact domain (§12), and
# global jurisdiction "jur:global" (§15), AND-combined across the demanded
# dimensions. A missing required scope/jurisdiction is vacuously covered; a missing
# authority-side value covers nothing (never guessed); malformed inputs raise the
# structured AuthorityCoverageError. It matches declared coverage only - it does not
# resolve authority, inspect or combine AuthorityStatus, select a version, apply
# supersession, evaluate chains, check revocation, compute expiry, or apply trust,
# and coverage is neither trust nor authorization. The Sprint 31 direct resolver is
# unchanged; a later coverage-aware resolver may consume this matcher. The
# coverage-aware authority resolver (CoverageAwareAuthorityResolver) is the second
# resolver behavior: a new class (Sprint 31's direct resolver is unchanged) that
# resolves the same closed AuthorityResolutionInput but decides purpose/scope/
# jurisdiction applicability with the Sprint 32 AuthorityCoverageMatcher (wildcard
# purpose/scope, global jurisdiction, AND-combined) while matching subject by exact
# principal id. It reads only the input, combines matched statuses under the
# RFC-0007 §20.3 precedence (Sprint 27), reads status verbatim, and keeps the same
# no-match/version/matched-record policies. It evaluates no chain, checks no
# revocation, selects no version, applies no supersession or trust, and makes no
# decision; coverage is neither trust nor authorization, and a covering active
# record is neither trusted nor authorized. The attestation object model
# (Attestation and its typed parts - AttestationLifecycleStatus,
# AttestationSubjectType, AttestationClaimType, AttestationPrincipalReference,
# AttestationSubjectReference, AttestationEvidenceReference,
# AttestationSignatureReference) is the first Phase 2 *attestation* module: a
# descriptive, typed representation of an RFC-0009 attestation - a bounded claim an
# attestor makes about a constitutional artifact, within a claim scope / declared
# purpose / optional jurisdiction / window. An attestation is deliberately NOT a
# signature, NOT authority, NOT trust, NOT package validity, and NOT a decision: a
# structurally valid attestation is neither trusted nor authoritative, a present
# signature_reference is an opaque locator (not a verified or even checked
# signature), an authority_revoked/granted/suspended claim_type is a descriptive
# claim (never an actual authority state change), and attestor_authority_reference
# is never resolved. Lifecycle status is *represented, not computed* - the caller
# supplies an AttestationLifecycleStatus; nothing here derives
# active/expired/withdrawn/superseded/indeterminate from the window,
# withdrawal/supersession records, signatures, trust, or authority (the window is
# validated for structural consistency only). The subject_type and claim_type v1
# vocabularies are closed; unsupported values fail structurally. It validates no
# attestation, canonicalizes/signs/verifies nothing, resolves nothing, evaluates no
# package, and makes no decision. dominant_attestation_lifecycle_status is a pure
# ordering helper over the RFC-0009 lifecycle precedence (withdrawn > superseded >
# expired > indeterminate > active): it combines two already-supplied status values
# and computes nothing from external facts. The attestation registry
# (AttestationRegistry and its errors - AttestationRegistryError,
# DuplicateAttestationError, AttestationNotFoundError) is *infrastructural storage
# only* - the attestation-layer analogue of the authority record registry. It
# stores, deduplicates, retrieves, and lists Attestation objects keyed by the
# (attestation_id, attestation_version) identity pair, preserves insertion order,
# and is append-only. It validates no attestation, verifies no signature, resolves
# no reference or attestor authority, applies no trust, and makes no decision:
# storing an attestation is not validating it, a held structurally valid
# attestation is neither trusted nor authoritative, a signature_reference is not a
# verified signature, and an authority_revoked claim revokes no authority. The
# attestation query (AttestationQuery, AttestationQueryEngine) is *deterministic
# candidate selection only*: the query is typed filter criteria over explicit
# attestation fields (matched by literal equality, AND-combined; object-typed fields
# matched by their identity sub-field - attestor by principal_id, subject by
# reference_id, signature by its opaque reference locator), and the engine returns
# the matching attestations from a snapshotted registry/iterable in source order. An
# empty query returns all attestations; no match returns an empty tuple; enum
# filtering (subject_type / claim_type / lifecycle_status) is exact-value (no
# precedence). Querying candidates is not validating attestations: it verifies no
# signature, resolves no reference or attestor authority, infers no claim meaning,
# computes no lifecycle status, applies no trust, and makes no decision - and a
# returned attestation is neither trusted nor authoritative. The attestation
# lifecycle status combination helpers (combine_attestation_lifecycle_statuses,
# compare_attestation_lifecycle_statuses) are pure functions over the RFC-0009
# lifecycle precedence (withdrawn > superseded > expired > indeterminate > active),
# complementing the Sprint 34 pairwise dominant_attestation_lifecycle_status:
# compare orders two known statuses, and combine folds a sequence of known statuses
# into the single dominant one (an empty sequence yields indeterminate - nothing to
# determine a lifecycle from). They combine *already-known* status values only: they
# compute no lifecycle status, evaluate no validity window, process no
# withdrawal/supersession claim, verify no signature, resolve no attestor authority,
# apply no trust, read no clock or attestation, and make no decision; a combined
# active status is neither trusted nor authoritative, and withdrawn is not authority
# revocation. The attestation validation input (AttestationValidationInput) is the
# *closed, typed input* a future attestation validator may consume: it binds the
# attestation under review to the expectations it is checked against (declared
# purpose/jurisdiction, optional subject_reference/expected_subject_type/
# expected_claim_type) plus admitted supporting material (optional supporting
# attestations, an optional already-computed attestor_authority_result
# (AuthorityResolutionResult) and signature_verification_result (RuntimeResult), and
# an optional reference_time). It is closed by construction - no registry/network/
# filesystem/clock access, no hidden context, no inference from missing data - and
# preserves the attestation and supporting attestations verbatim and in order
# (duplicates/versions kept). Pre-computed results are carried as data: holding an
# AuthorityResolutionResult resolves no authority and holding a RuntimeResult
# verifies no signature. It answers no validation question: it computes no lifecycle
# status, applies no precedence, verifies no signature, resolves no authority,
# applies no trust, and makes no decision; a structurally valid attestation is
# neither trusted nor authoritative. The attestation validation result
# (AttestationValidationResult, its AttestationValidationReason, and the axis enums
# AttestationStructuralStatus, and the canonical TrustResultStatus) is the *typed
# output shape* a future attestation validator will return: it carries the four
# RFC-0009 judgment axes as separate status values - structural_status
# (valid/invalid/indeterminate), lifecycle_status (Sprint 34
# AttestationLifecycleStatus), attestor_authority_status (existing AuthorityStatus,
# carried verbatim - authority is not re-resolved), and trust_status (the canonical
# RFC-0010 TrustResultStatus: trusted/not_trusted/indeterminate, carried verbatim; no
# trust-policy evaluator) - plus optional signature evidence
# (RuntimeResult), reasons, errors, and metadata. It is representation only: it
# computes no status, never collapses the axes into an allow/deny/authorize decision
# or an aggregate valid_attestation boolean, and keeps reasons (honest
# conditions/indeterminacy) separate from errors (malformed result / failed
# process). structural valid is not trust, active lifecycle is not trust,
# attestor-authority active is not trust, trusted is not authorization, and a
# signature result is neither trust nor authorization. The direct attestation
# validator (DirectAttestationValidator) is the first validator behavior: it
# consumes one closed AttestationValidationInput and returns one
# AttestationValidationResult, mapping *admitted input material only* into the four
# RFC-0009 axes - structural (valid unless an admitted expectation mismatches:
# subject/claim type, subject_reference by identity sub-field, declared_purpose by
# literal equality, or declared_jurisdiction; a required-but-absent attestation
# jurisdiction is indeterminate), lifecycle (mirrored verbatim from the attestation,
# never computed), attestor-authority (the distilled status of an admitted
# attestor_authority_result, else indeterminate with a reason), and trust (always
# indeterminate this sprint). It reads only the input - no registry, query, authority
# resolver, clock, signature verification, package evaluation, or trust policy - and
# carries a present signature_verification_result verbatim. Mismatches are reasons,
# not errors; it emits no allow/deny/authorize decision and no aggregate boolean.
# The trust policy object model (TrustPolicy, TrustPolicyRequirementSet,
# TrustAnchorReference) is the *descriptive* RFC-0010 trust layer:
# typed, structurally validated data for trust policies (identity policy_id +
# policy_version) carrying three optional constraint families - closed accepted
# filters (accepted_*), positive trust grants (trusted_* / trust_anchors), and
# required material (a TrustPolicyRequirementSet of six require_* flags). It models
# policy only and evaluates nothing: it computes no trusted/not_trusted/indeterminate,
# applies no RFC-0010 precedence, resolves no anchor, and is not authority,
# attestation validation, signature verification, or authorization. None (missing,
# unconstrained) is preserved distinctly from an empty tuple (supplied but empty).
# The canonical RFC-0010 result vocabulary is TrustResultStatus (represented only);
# negative trust anchors, deny lists, distrust records, multi-policy composition, and
# policy lifecycle are deferred, and a structurally valid policy is neither active nor
# trusted. TrustResultStatus (trusted / not_trusted / indeterminate) is the *single
# canonical trust-status type* across the whole Runtime - used by the trust layer
# (trust policy / evaluation result / status combination / direct evaluator) and by the
# attestation layer (AttestationValidationResult.trust_status,
# DirectAttestationValidator). Sprint 39's AttestationTrustStatus is retained only as a
# compatibility alias to TrustResultStatus (the identical object, same members), not a
# second independent vocabulary; new code should use TrustResultStatus. Naming a status
# is not computing trust: TrustResultStatus applies no RFC-0010 precedence and trusted
# is not authorization / not_trusted is not enforcement.
# The trust policy registry (TrustPolicyRegistry and its errors
# TrustPolicyRegistryError / DuplicateTrustPolicyError / TrustPolicyNotFoundError) is
# *infrastructural storage only* - an insertion-ordered, append-only collection keyed
# by the (policy_id, policy_version) identity that holds, deduplicates, retrieves, and
# lists TrustPolicy objects. Storing a policy is not evaluating it: the registry
# computes no trusted/not_trusted/indeterminate, applies no precedence, resolves no
# anchor/grant/reference, and treats no policy (or grant/issuer/attestor/anchor)
# presence as trust. The trust policy query (TrustPolicyQuery / TrustPolicyQueryEngine)
# is *deterministic candidate selection only*: it filters TrustPolicy objects by
# explicit fields - scalar equality (policy_id / policy_version / declared_purpose /
# declared_jurisdiction), literal membership of a singular value in the policy's plural
# collection (accepted_* / trusted_* / trust_anchor), and requirement-flag equality -
# combined with AND, preserving source order (empty query -> all, no match -> empty
# tuple). Querying candidates is not evaluating trust: it applies no precedence,
# resolves no anchor/grant/reference, applies no accepted filter as a trust gate,
# evaluates no required material, composes no policies, and produces no trust result.
# The trust evaluation input (TrustEvaluationInput) is the *closed, typed input* a
# future trust evaluator will consume: it binds a TrustPolicy to an
# AttestationValidationResult under a declared purpose, plus optional supporting
# material (attestation, subject/claim type, opaque issuer/attestor/authority
# references, opaque trust_anchor_references, a pre-computed signature result,
# reference_time, and supporting AttestationValidationResults). It is closed - no
# registry/query/resolver/network/filesystem/clock/hidden context - and preserves the
# policy, result, supporting results, and anchor references verbatim and in order
# (duplicates kept) without evaluating, reinterpreting, resolving, or mutating any of
# them; it produces no trust result. The trust evaluation result
# (TrustEvaluationResult / TrustEvaluationReason) is the *typed output shape* a future
# trust evaluator will return: it carries one RFC-0010 TrustResultStatus (trusted /
# not_trusted / indeterminate) for one policy applied to one attestation judgment, plus
# the *considered* evidence (matched_filters / matched_grants, satisfied /
# unsatisfied / unresolved requirements, considered_trust_anchors) and reasons
# (honest condition / indeterminacy) kept separate from errors (malformed / failed
# process). It is representation only: it computes no status, applies no RFC-0010
# precedence, resolves no anchor, combines no results, and is not authorization -
# trusted is not authorization, a matched grant is not authorization, and a considered
# anchor is neither trust nor authorization. It does not use or unify the Sprint 39
# AttestationTrustStatus placeholder. The trust result status combination helpers
# (combine_trust_result_statuses, compare_trust_result_statuses,
# dominant_trust_result_status) are *pure RFC-0010 precedence* over already-known
# TrustResultStatus values: not_trusted ► indeterminate ► trusted (empty sequence ->
# indeterminate). Combining statuses is not evaluating trust: the helpers inspect no
# policy/input/result/anchor/registry/clock, derive no status from filters/grants/
# requirements/attestations/authority/signatures, and return a TrustResultStatus that
# is neither authorization (trusted) nor an enforcement/denial decision (not_trusted).
# The direct trust policy evaluator (DirectTrustPolicyEvaluator) is the first trust
# evaluator behavior: it consumes one closed TrustEvaluationInput and returns one
# TrustEvaluationResult, mapping *admitted input material only* into an RFC-0010
# TrustResultStatus - accepted filters as closed gates (missing=unconstrained,
# out-of-set/empty=not_trusted, missing input=indeterminate), positive grants as
# required trust evidence (no category or no match=indeterminate, never not_trusted for
# mere absence), and required material against admitted material only
# (present-passing=satisfied, present-failing=not_trusted, missing=indeterminate),
# reconciled via combine_trust_result_statuses. It reads only the input - no
# registry/query/resolver/clock/anchor-resolution/signature-verification/authority-
# resolution/package-evaluation/composition - records opaque evidence tokens and
# considered TrustAnchorReference objects, keeps mismatches as reasons (not errors),
# and produces no authorization (trusted is not authorization; not_trusted is not
# enforcement).
# The constitution package object model (ConstitutionPackage and its opaque reference
# types ConstitutionPackageIssuerReference / ConstitutionPackageAuthorityReference /
# ConstitutionPackageAttestationReference / ConstitutionPackageTrustPolicyReference /
# ConstitutionPackageSignatureReference) is the *descriptive* RFC-0008 carrier of
# constitutional material: a typed, structurally validated package with identity
# (package_id + package_version, matched exactly - no silent minor-version
# substitution), a required declared_purpose and optional declared_jurisdiction, a
# required opaque issuer_reference, a required canonicalization policy id (descriptive),
# required-but-may-be-empty boundaries and constraints (the RFC-0003 object-model types,
# carried explicitly), opaque references to authority/attestation/trust-policy
# material, at least one CRL material source (an embedded crl_rule_set and/or an opaque
# crl_rule_set_reference; both may coexist with the embedded set authoritative and the
# reference metadata-only; only neither present fails structurally), detached
# signature references, and descriptive metadata. It models package data only and
# evaluates nothing: it does not evaluate the package, evaluate/load the CRL rule set,
# resolve any reference (no network/filesystem/registry/database/external/ambient
# lookup), validate package authority, resolve authority or compute authority status,
# validate an attestation, evaluate a trust policy, verify a signature, canonicalize
# the package, or generate a package digest/manifest/signature. Full AuthorityRecord /
# Attestation / TrustPolicy objects are never embedded (references only); signatures are
# detached (referenced, never embedded); the embedded CRL rule set is the one material
# carried inline (as data, never run). The canonicalization field names a policy but
# produces no canonical bytes; boundaries are carried but not enforced; constraints are
# carried but not evaluated; issuer_reference is not resolved. Package existence is not
# package validity, and a structurally valid package is not trusted, not authoritative,
# and not authorization - a referenced signature is not verification and a declared
# issuer/authority reference is not authority. A package query/evaluator/canonicalizer/
# manifest does not exist.
# The constitution package registry (ConstitutionPackageRegistry and its errors
# ConstitutionPackageRegistryError / DuplicateConstitutionPackageError /
# ConstitutionPackageNotFoundError) is *infrastructural storage only* - an
# insertion-ordered, append-only collection keyed by the (package_id, package_version)
# identity that holds, deduplicates, retrieves, and lists ConstitutionPackage objects.
# Storing a package is not evaluating it: the registry evaluates no package, evaluates
# or loads no CRL rule set, resolves no reference (crl_rule_set_reference or any
# authority/attestation/trust-policy/signature reference), validates no authority or
# attestation, evaluates no trust policy, verifies no signature, canonicalizes nothing,
# and creates no digest/manifest/signature/verifier. Package existence is not package
# validity: a stored, structurally valid package is not thereby trusted, authoritative,
# or authorized. Identity is exact-match (no silent minor-version substitution); a
# duplicate identity is rejected and a missing lookup fails clearly.
# The constitution package query (ConstitutionPackageQuery /
# ConstitutionPackageQueryEngine) is *deterministic candidate selection only*: it
# filters ConstitutionPackage objects by explicit fields - scalar equality (package_id,
# package_version, declared_purpose, declared_jurisdiction, canonicalization, the
# package's own crl_rule_set_reference), issuer identity (issuer_reference vs the
# issuer's principal_id), literal membership of a singular value against a collection
# item's stable identity sub-field (authority_reference / attestation_reference /
# trust_policy_reference / signature_reference match authority_id / attestation_id /
# policy_id / signature_id; boundary / constraint match identifier), and CRL-material
# presence (has_embedded_crl_rule_set / has_crl_rule_set_reference) - combined with AND,
# preserving source order (empty query -> all, no match -> empty tuple). Querying
# candidates is not validating packages: it resolves no reference (issuer, authority,
# attestation, trust-policy, signature, crl_rule_set_reference), loads/evaluates no CRL
# rule set, canonicalizes nothing, verifies no signature, applies no trust policy,
# validates no attestation, and infers no package validity, trust, authority, or
# authorization. A returned package is a candidate only.
# The constitution package validation input (ConstitutionPackageValidationInput) is the
# *closed, typed input* a future package validator may consume: it binds the
# ConstitutionPackage under consideration to the declared purpose, optional expected
# identity/issuer, and optional already-computed supporting material (issuer-authority,
# authority-resolution, attestation-validation, trust-evaluation results, plus opaque
# RuntimeResult signature-verification / canonicalization / CRL-rule-set-validation
# outcomes). It is structurally validated and preserves every value verbatim and in
# order (duplicates kept). It is input, not answer: it validates no package, checks no
# expected-field consistency (expected_package_id / expected_package_version /
# expected_issuer_reference are never compared to the package), enforces no
# boundary/constraint identifier uniqueness, evaluates no boundary/constraint, resolves
# no reference (issuer / authority / attestation / trust-policy / signature /
# crl_rule_set_reference), loads/evaluates no CRL rule set, canonicalizes nothing,
# generates no digest/manifest/signature, verifies no signature, validates no
# attestation, evaluates no trust policy, resolves no authority, and reads no
# registry / query / resolver / clock / network / filesystem / ambient context.
# The constitution package validation result (ConstitutionPackageValidationResult, plus
# ConstitutionPackageValidationStatus and ConstitutionPackageValidationReason) is the
# typed *output shape* a future package validator may return: it echoes the validation
# and package identity and records each outcome axis SEPARATELY - structural_status
# (required) and the optional attestation / signature / canonicalization / crl_material
# / boundary / constraint axes use the package-scoped
# ConstitutionPackageValidationStatus (valid / invalid / indeterminate);
# issuer_authority_status and authority_statuses reuse the canonical AuthorityStatus;
# trust_status reuses the canonical TrustResultStatus -
# alongside matched supporting result material (authority / attestation / trust /
# signature-verification / canonicalization / CRL results, carried verbatim), opaque
# requirement-disposition tokens, and separated reasons vs errors. It is representation
# only: it computes no axis, resolves no reference, evaluates no CRL rule, canonicalizes
# nothing, verifies no signature, validates no attestation, evaluates no trust, resolves
# no authority, enforces/evaluates no boundary/constraint, and adds no aggregate
# package_valid boolean - each axis means only itself (valid structure is not authority
# or trust, trusted is not authorization, signature status is not trust).
# The direct constitution package validator (DirectConstitutionPackageValidator) is the
# first package validator behavior: it consumes exactly one closed
# ConstitutionPackageValidationInput and returns exactly one
# ConstitutionPackageValidationResult, mapping the admitted input material into the
# result axes. It performs direct structural expectation checks (expected_package_id /
# expected_package_version / expected_issuer_reference), enforces the RFC-0008
# at-least-one CRL material rule, checks the required descriptive fields, and detects
# duplicate boundary/constraint identifiers (RFC-0008 §32) - and it distills/preserves
# admitted authority / attestation / trust / signature / canonicalization / CRL result
# material into the axes (combining trust statuses only via the pure RFC-0010 combiner).
# It is direct and closed: it reads no registry, runs no query, resolves no reference,
# resolves no authority, validates no attestation, evaluates no trust policy, loads or
# evaluates no CRL rule set, canonicalizes nothing, verifies no signature, reads no
# clock, evaluates no package, emits no allow/deny/authorize/enforce/escalate, and adds
# no aggregate package_valid boolean.
# The canonical constitution package serializer (ConstitutionPackageCanonicalizer,
# ConstitutionPackageCanonicalizationError) produces the deterministic canonical form of
# a ConstitutionPackage - UTF-8 canonical-JSON bytes from the package's own to_dict
# under the Phase 1 intentics-canonical-json/1 policy (recursively sorted object keys,
# compact separators, ensure_ascii=False, no NaN/Infinity, preserved declared array
# order). It is the RFC-0008 start of the same integrity chain Phase 1 established
# (object -> canonical serialization -> digest -> manifest -> signature -> verify).
# Canonicalization is not proof and not validation: it computes no digest, creates no
# manifest, signs nothing, verifies no signature, evaluates no package, evaluates/loads
# no CRL rule set, resolves no reference (references stay opaque; signature references
# stay detached), evaluates no boundary/constraint, reads no
# registry/clock/network/filesystem, and mutates nothing. Both CRL material sources are
# serialized when both are present; absent optionals are explicit nulls; empty
# collections serialize deterministically.
# The constitution package digestor (ConstitutionPackageDigestor,
# ConstitutionPackageDigest, ConstitutionPackageDigestError) computes a deterministic
# SHA-256 fingerprint over the Sprint 56 canonical bytes of a ConstitutionPackage,
# recorded as a lowercase-hex value with its algorithm ("sha-256") and
# canonicalization-policy id, carrying the package revision identity
# (package_id + package_version - the RFC-0008 §10 digesting unit). It is the RFC-0008
# §21 digest step of the same integrity chain Phase 1 established
# (object -> canonical serialization -> digest -> manifest -> signature -> verify), and
# the RFC-0008 analogue of the Sprint 19 evaluation-record digest. A digest is a
# fingerprint only - not a signature, signer, public key, manifest, attestation, trust,
# authority, verifier result, or any decision/aggregate surface. A digest is not proof,
# not package validity, and not verification: the digestor resolves no reference,
# evaluates/loads no CRL rule set, validates no authority or attestation, evaluates no
# trust policy, verifies no signature, reads no clock, and mutates nothing.
# The constitution package manifest (ConstitutionPackageManifest,
# ConstitutionPackageManifestBuilder, ConstitutionPackageManifestError) is the RFC-0008
# §20 integrity-metadata description of one versioned package: which package revision
# (package_id + package_version, RFC-0008 §10) was digested, with which algorithm and
# digest value, under which canonicalization policy - carrying its own manifest_id
# reference handle, and NOTHING of the package's contents. Per RFC-0008 OQ-6 it reuses
# the Phase 1 manifest *pattern* as a package-specific object (not literal
# EvaluationRecordManifest reuse), with three RFC-justified deviations from the
# Sprint 20 record manifest: it names a package revision (not a record/trace id), it is
# clock-free and runtime-version-free (RFC-0008 §35/§36 embed no clock; the manifest
# stays deterministic and reconstructable from the digest), and it enforces a supported
# digest algorithm (the Sprint 57 fixed sha-256). The builder derives identity /
# algorithm / value / canonicalization from a ConstitutionPackageDigest so a built
# manifest is consistent by construction, and reconciles any caller-asserted identity
# field against the digest, failing clearly (ConstitutionPackageManifestError) on a
# mismatch or a non-digest input; the frozen value object validates its own fields
# (plain TypeError/ValueError, like ConstitutionPackageDigest). It is the RFC-0008 §20
# manifest step of the integrity chain (object -> canonical serialization -> digest ->
# manifest -> signature -> verify) and the analogue of the Sprint 20 evaluation-record
# manifest. A manifest is a description only -
# not proof, not a signature, not attestation, not trust, not authority, not package
# validity, and not verification: the builder resolves no reference, canonicalizes
# nothing, evaluates/loads no CRL rule set, validates no authority or attestation,
# evaluates no trust policy, signs nothing, verifies no signature, reads no clock, and
# mutates nothing. It carries no signature/signer/key, timestamp, runtime version,
# decision, or aggregate surface.
# The constitution package manifest canonicalizer
# (ConstitutionPackageManifestCanonicalizer,
# ConstitutionPackageManifestCanonicalizationError) produces the deterministic canonical
# form of a ConstitutionPackageManifest - UTF-8 canonical-JSON bytes from the manifest's
# own to_dict under the Phase 1 intentics-canonical-json/1 policy (recursively sorted
# object keys, compact separators, ensure_ascii=False, no NaN/Infinity, preserved array
# order). It is the RFC-0008 manifest-canonicalization step of the same integrity chain
# (object -> canonical serialization -> digest -> manifest -> manifest canonicalization
# -> signature -> verify) and the analogue of the Sprint 21 evaluation-manifest
# canonicalizer; the produced bytes are the stable payload a future package
# signer/verifier will sign and check. It reuses the established canonical-JSON policy
# rather than introducing a second serialization format, and the manifest's own
# canonicalization field (the policy the package *digest* was computed against) is
# preserved verbatim as data, never re-derived. Canonicalization is not a signature, not
# proof, not attestation, not trust, not authority, and not verification: it recomputes
# no digest, resolves no reference, evaluates/loads no CRL rule set, signs nothing,
# verifies no signature, reads no clock/registry/network/filesystem, adds no field,
# omits no identity/integrity field, normalizes no value, and mutates nothing. Malformed
# input fails clearly (invalid_manifest); unserializable content fails clearly
# (unserializable_manifest) rather than leaking a raw serializer exception.
# The constitution package manifest signature object
# (ConstitutionPackageManifestSignature) is the RFC-0008 §22 typed, immutable
# *container* for a (future) cryptographic signature over a canonical
# ConstitutionPackageManifest payload: the signed package revision (package_id +
# package_version, §10), which manifest_id was signed, the canonicalization policy of
# the signed payload (so a verifier reproduces the bytes), the signature algorithm and
# value, and optional signer / public_key_reference. It is the signature-object step of
# the integrity chain (object -> canonical serialization -> digest -> manifest ->
# manifest canonicalization -> signature -> verify) and the analogue of the Sprint 22
# evaluation-manifest signature object. It performs NO cryptography: it neither signs
# nor verifies, never checks whether value is cryptographically correct (only that it is
# present), never inspects the canonical bytes, and holds no key material (signer /
# public_key_reference are opaque references, never key bytes and never a private key).
# Per RFC-0008 §22 the signed payload and algorithm are deferred to a later RFC, so -
# matching EvaluationManifestSignature and AttestationSignatureReference - algorithm is
# a required non-empty *opaque* label (no closed vocabulary; an unknown algorithm is not
# rejected) and value is a required non-empty *opaque* string (no encoding enforced).
# Following the RFC-0008 package pattern it names a package revision (not a record/trace
# id) and is clock-free (no created_at; §35/§36 embed no clock) with no metadata map,
# keeping it deterministic. It is a data object, not an operation: a well-formed
# signature object is not a claim that the signature is valid, and it carries no
# verification/trust/authority result,
# certificate/trust chain, decision, or aggregate surface. Signing and verification are
# later, separately-reviewed sprints.
# The constitution package manifest signer (ConstitutionPackageManifestSigner,
# ConstitutionPackageManifestSigningError) is the RFC-0008 §22 signing *operation*: it
# canonicalizes a ConstitutionPackageManifest via the reused Sprint 59 manifest
# canonicalizer (never re-serializing), passes those canonical
# bytes to a caller-supplied signing_function (a Callable[[bytes], str]), and returns a
# ConstitutionPackageManifestSignature binding the returned value to the manifest's
# package/manifest identity. It is the analogue of the Sprint 23 evaluation-manifest
# signer. Key management is out of scope: the signer never generates, stores, loads,
# rotates, selects, or discovers keys and calls no external service - all key material
# stays in the caller's callable, and no Runtime model holds a key. Consistent with the
# package layer it is deterministic and clock-free: it mints no uuid and reads no clock,
# so signature_id is caller-supplied (like the Sprint 58 manifest builder's manifest_id)
# and the same manifest + signature_id + deterministic signing_function yields an
# identical signature. Per RFC-0008 §22 / the Sprint 60 ruling algorithm is a required
# non-empty opaque label (no supported vocabulary, no unsupported_algorithm path).
# Failures are structured, never raw: an invalid manifest (invalid_manifest), a
# canonicalization failure (canonicalization_failed), a missing signing callable
# (missing_signing_function), a raising callable (signing_failed, reporting only the
# exception type - no raw message leaked), an empty/non-str return
# (invalid_signature_value), or invalid signature fields incl. an empty
# algorithm/signer/key reference (invalid_signature_fields). Malformed signer output is
# never silently repaired. Signing is not verification, not trust, not authority, and
# not a decision: the signer verifies nothing, resolves no key/certificate/identity,
# evaluates no issuer authority, validates/loads/resolves no package, inspects no
# package contents, and mutates nothing; a signature is not a claim of validity.
# The constitution package manifest signature verifier
# (ConstitutionPackageManifestSignatureVerifier,
# ConstitutionPackageManifestSignatureVerificationResult,
# ConstitutionPackageManifestVerificationError) is the RFC-0008 §22 verification
# *operation* that completes the integrity chain (object -> canonical serialization ->
# digest -> manifest -> manifest canonicalization -> signature -> verification): it
# canonicalizes a ConstitutionPackageManifest via the reused Sprint 59 canonicalizer
# and asks a caller-supplied verification_function (a Callable[[bytes, signature],
# bool]) whether a ConstitutionPackageManifestSignature matches those canonical bytes,
# returning a structured result. It is the analogue of the Sprint 24 evaluation-manifest
# verifier. Verification establishes exactly ONE fact - the signature correctly matches
# the canonical bytes under the caller's function - and is NOT trust, authority,
# issuer legitimacy, certificate/CRL validation, package validity, or a decision: a
# correctly signed package may still be completely untrusted. Key management is out of
# scope (all key material stays in the caller's callable; the verifier holds/loads/
# resolves no key and calls no external service), and the Runtime stays crypto-
# agnostic. API misuse - a non-manifest / non-signature input or a missing
# callable - RAISES the structured error (invalid_manifest / invalid_signature /
# missing_verification_function); every actual attempt instead RETURNS a result: a
# structural binding precheck (package_id / package_version / manifest_id /
# canonicalization) failing yields verified=False + binding_mismatch (callable not
# invoked), a canonicalization failure yields verified=False + canonicalization_failed,
# a raising callable yields verified=False + verification_failed (reporting only the
# exception type, no raw message), a non-bool return yields verified=False +
# invalid_verification_result, a clean False yields verified=False with no error, and
# True yields verified=True. The result carries the signature/package/manifest identity,
# algorithm, verified, and an optional error, and never a trust/authority/decision/admit
# surface; it mutates neither the manifest nor the signature.
# The constitution package integrity verifier (ConstitutionPackageIntegrityVerifier,
# ConstitutionPackageIntegrityVerificationResult, ConstitutionPackageIntegrityStatus,
# ConstitutionPackageIntegrityVerificationError) is the RFC-0008 §21-§22 composite
# integrity-verification *operation* that ORCHESTRATES the existing chain components -
# introducing no new serialization, digest, canonicalization, signing, or crypto path.
# It checks that a ConstitutionPackage, its ConstitutionPackageManifest, and its
# detached ConstitutionPackageManifestSignature form one unbroken binding: the
# versioned identity (package_id / package_version, plus manifest_id manifest<->
# signature) is consistent, the digest recomputed via the Sprint 57
# ConstitutionPackageDigestor matches the manifest's recorded digest metadata (mapping
# digest.algorithm/value -> manifest.digest_algorithm/digest_value), the
# canonicalization policy agrees, and the signature verifies via the reused Sprint 62
# verifier under a caller-supplied verification_function. It reports a THREE-valued
# status (never collapsed): verified (every check passed), not_verified (a DETERMINATE
# break - identity_mismatch / digest_mismatch / canonicalization_policy_mismatch /
# signature_not_verified), or indeterminate (the binding could NOT be determined -
# digest_calculation_failed / signature_verification_failed /
# integrity_verification_failed). API misuse - a non-package / non-manifest /
# non-signature input or a missing callable - RAISES the structured error
# (invalid_package / invalid_manifest / invalid_signature / invalid_verifier); every
# actual attempt RETURNS a result carrying package_id / package_version / status /
# digest_verified / signature_verified and, for any non-verified status, an error
# detail (reporting only an exception type, never a raw message, so no serializer/crypto
# detail leaks). Integrity is authenticity of BINDING, never trust or authority: an
# intact binding is NOT issuer legitimacy, certificate/CRL validation, package validity,
# or a decision - a fully intact package may still be completely untrusted. The verifier
# resolves no reference, reads no registry/clock, holds no key, inspects no constitution
# content, and mutates nothing.
# The RFC-0003 constitution object model (Constitution, ConstitutionConstraint,
# ConstitutionBoundary, ConstitutionRequirement) opens the Constitution layer: the
# immutable, versioned normative framework that binds evaluation meaning to a shared
# identifier vocabulary. A Constitution names an identity (identifier + version, matched
# EXACTLY per VS-1/VS-3 - no silent substitution; see .identity) and declares its
# components over that vocabulary: constraints (positive requirements - "must hold";
# outcome satisfied/violated/indeterminate), boundaries (limits on the scope of
# authority - "may not exceed"; within/exceeded/indeterminate), requirements (required
# testimony/evidence types; met/unmet/indeterminate), plus optional non-normative
# metadata (MUST NOT affect a verdict). Each constraint/boundary carries an OPAQUE
# rule - the evaluable predicate in the constitutional language's concrete syntax,
# which RFC-0003 defers (OQ-1) - carried verbatim, never parsed or evaluated. Each
# constraint/boundary/requirement MAY carry an optional non-negative weight (default
# 1.0) used ONLY by a future verifier's mu/xi scoring and NEVER affecting the
# verdict (OQ-9, resolved by RFC-0004). Boundaries are constructs DISTINCT from
# constraints (OQ-8) and group no constraints - unlike the legacy descriptive
# ConstitutionalBoundary. This is representation ONLY (RFC-0003 §2.4/§7/INV-7): it
# evaluates nothing, reads no evaluation input, observes/resolves nothing, renders no
# determination or score, holds no state, and makes no decision. Identifier uniqueness
# (INV-6) and any other structural validation are deferred to a later
# constitution-validation layer, so duplicate identifiers are carried, not rejected;
# construction validates only individual fields (non-empty identifier/version/rule,
# well-typed components, a valid weight).
# The Constitution canonical serializer (ConstitutionCanonicalizer,
# ConstitutionCanonicalizationError) produces the deterministic canonical form of a
# Constitution using TRUE RFC 8785 JCS (policy jcs-rfc8785/1) - object members ordered
# by UTF-16 code unit, numbers per the ES6 Number::toString form (1.0 -> 1). This is a
# DISTINCT artifact contract from the intentics-canonical-json/1 policy used by the
# ConstitutionPackage and evaluation-record chains, which are unchanged. It is substrate
# only: it digests, addresses, evaluates, and decides nothing. The Constitution content
# addresser (ConstitutionContentAddresser, ConstitutionContentAddress,
# ConstitutionContentAddressError) computes the address an NAct's
# constitution_reference.hash pins (RFC-0001 §4.2.4, RFC-0003 §3.1): it canonicalizes,
# SHA-256 digests, wraps the digest as a SHA2-256 multihash, and multibase base32lower
# encodes it (b + unpadded lowercase base32; CTO ruling Q1c/Q2). It is Constitution-
# specific and is NOT the bespoke NAct na1: or issuer ik1: scheme (those are built with
# the NAct later); it addresses only and signs/manifests/resolves/evaluates/decides
# nothing.
# The RFC-0001 NAct object model (NAct, NActSignature, NActConstitutionReference,
# NActReference, NActAuthorityDemand) opens the core-evaluation input layer: the
# representational signed instrument that DEMANDS (does not grant) authority. It carries
# the 13 RFC-0001 §4.2 fields as caller-supplied, structurally-validated CLAIMS - the
# na1: id, ik1: issuer, constitution_reference pin (multibase base32lower SHA2-256
# multihash), optional testimony/evidence references, authority_demand, an embedded
# ConstitutionalRequest action_specification (D-8 reuse), nonce, creation/expiration
# timestamps (RFC 3339 UTC Z, creation < expiration), and signature. Per the CTO
# Option-A ruling it is representation ONLY: construction validates field-local
# structure but
# DERIVES no identity, RECOMPUTES no id, VERIFIES no signature, RESOLVES/hash-checks no
# Constitution, resolves no testimony/evidence, evaluates no demand, and renders no
# determination or score. Structural validity does not imply derivational correctness;
# identity derivation and verification belong to RFC-0004 (Verifier) or a later
# identity-derivation sprint. The Sprint 66 canonicalizer is NOT invoked here.
# The NAct canonical identity services (NActIdentifierDeriver,
# IssuerKeyIdentifierDeriver, NActIdentifierMatch, IssuerKeyIdentifierMatch,
# NActIdentityError) DERIVE and structurally compare the two RFC-0001
# content-addressed identifiers, reusing the shared RFC 8785 JCS foundation (never
# intentics-canonical-json/1). The na1: id (D-3) is
# "na1:" + base32lower(SHA-256(JCS(fields minus id and signature))); the ik1:
# issuer-key id (D-4) is "ik1:" + base32lower(SHA-256(raw public_key bytes)). Both
# use the raw 32-byte digest, RFC 4648 base32, lowercase, no padding, no multibase
# prefix, no multihash wrapper - distinct from the Constitution address. These
# services derive and compare only: they establish NO authenticity, authorization,
# ownership, trust, signature validity, or legitimacy (that is the Verifier's,
# RFC-0004), mutate no NAct, and hold no key. Their repository-owned fixed test
# vectors are implementation vectors under the current CTO interpretation, NOT
# RFC-published conformance vectors (RFC-0001 publishes none).
# The Constitution rule binder (ConstitutionRuleBinder, ConstitutionRuleBindingError)
# is the narrow, fail-closed adapter that converts a Constitution opaque rule string
# (a ConstitutionConstraint.rule or ConstitutionBoundary.rule — per CTO Decision C1;
# a ConstitutionRequirement carries no rule, RFC-0003 §3.4) into a typed CRLRule. It
# strictly parses the string as JSON (rejecting malformed JSON, duplicate object keys,
# and non-finite numbers) and delegates projection and structural validation to the
# existing CRLRuleLoader — inventing no second CRL schema and adding no operator or
# coercion. It answers only "can this string be represented as a valid CRL rule?": it
# runs no dynamic import/eval/exec/deserialization, touches no network/filesystem, and
# evaluates nothing (binding a rule is not evaluating it). Structured failures preserve
# malformed-JSON vs unsupported-shape vs invalid-CRL-rule vs internal-failure.
# The Constitution predicate evaluator (ConstitutionPredicateEvaluator,
# ConstitutionPredicateEvaluationOutcome, ConstitutionPredicateKind,
# ConstitutionPredicateEvaluationError) evaluates a single RFC-0003 predicate-bearing
# component — a ConstitutionConstraint or ConstitutionBoundary (the closed
# ConstitutionPredicateKind; a ConstitutionRequirement is a presence/integrity
# obligation, RFC-0003 §3.4, rejected with unsupported_rule_kind before any binding).
# It reuses the pipeline end to end: Sprint 69 binder (opaque JSON -> CRLRule) then the
# existing RFC-0005 CRL evaluator over a closed ConstitutionalEvaluationInput, returning
# an immutable outcome that preserves the kind, identifier, inert weight, and either the
# RFC-0005 CRLResultLabel (granted/not_granted/indeterminate, with an indeterminate
# reason) or a structured binding/CRL error. It answers only "what is this one
# predicate's CRL outcome?": it aggregates nothing, derives no Constitution-wide status
# or NAct verdict, computes no μ/ξ, lets weight affect nothing, and never maps a binding
# failure to not_granted or an internal failure to indeterminate.
# The Constitution-wide verdict composition (ConstitutionVerdictComposer plus the
# ConstitutionRequirementOutcome / ConstitutionRequirementStatus requirement-outcome
# model, and the ConstitutionVerdict / ConstitutionVerdictFinding /
# ConstitutionVerdictLabel / ConstitutionComponentKind result vocabulary) folds
# already-produced per-component outcomes into a single RFC-0003 §4.4 verdict on one
# authority demand. The caller supplies the outcomes of the demand-referenced
# constraints and boundaries plus all requirements; the composer selects nothing and
# evaluates nothing (a requirement evaluator is deliberately absent — deciding met/
# unmet/indeterminate is deferred pending RFC-0003 OQ-3 and the opaque testimony/
# evidence reference and integrity grammar). It applies the normative precedence
# indeterminate ► not_granted ► granted (indeterminacy dominates), composes an empty
# referenced set to a vacuous grant, attaches to every non-granted verdict the
# deterministic responsible-component findings (violated/exceeded/unmet or
# indeterminate) and none to a grant, ignores weight, and fails closed
# (ConstitutionVerdictCompositionError) on a wrong-typed, mislabeled, or un-evaluated
# component rather than inventing a §4.4 status. It renders no verifier determination
# and computes no μ/ξ.
# The RFC-0003 §3.4 requirement presence/integrity evaluation (RFC-0012) decides one
# ConstitutionRequirement's three-valued outcome. DirectConstitutionRequirementEvaluator
# consumes a narrow ConstitutionRequirementEvaluationInput (the requirement plus the
# NAct's testimony/evidence references and the two resolved artifact collections — never
# the whole VerificationInput) and returns a ConstitutionRequirementOutcome via the
# RFC-0012 §7 mapping: met only when exactly one applicable reference (its type matching
# under the NFC + UTF-8 byte-equality rule) resolves to an integrity-valid candidate
# under the EpistemicArtifactContentAddresser's ea1: content address (RFC 8785 JCS ->
# domain-separated preimage -> SHA-256 -> lowercase unpadded base32); unmet for absence,
# ambiguity/duplication, or a verified address mismatch; indeterminate for a malformed
# type token or address, an unsupported address version, or an uncanonicalizable
# candidate. Family is fixed by collection (testimony refs resolve only against
# resolved_testimony, evidence only against resolved_evidence). It is deterministic,
# fail-closed (no ambiguous/malformed/unverifiable input yields met), binds no rule,
# CRL-evaluates nothing, adds no requirement to ConstitutionPredicateKind, computes no
# μ/ξ, and renders no verdict; wrong-typed arguments raise a structured
# ConstitutionRequirementEvaluationError. The ea1: address family is domain-separated
# from the Constitution and na1:/ik1: grammars and reuses (never reimplements) the JCS
# and SHA-256 primitives.
# The RFC-0002 LegitimacyContext object model (LegitimacyContext plus the
# IssuerTrustRecord, IssuerTrustStatus, IssuerKeyValidityWindow, RevocationFacts, and
# NonceLedger value objects) is the immutable, represent-only substrate of the
# observable constitutional reality supplied to a future RFC-0004 verifier at one
# verification_time: trusted_constitutions / resolved_testimony / resolved_evidence
# (opaque content-addressed artifacts), the issuer_keyring, and the optional
# revocation_facts / nonce_ledger, plus skew_tolerance and metadata. Per the CTO
# Decision-D1 ruling it records supplied facts faithfully and evaluates nothing: it
# resolves no reference, recomputes no artifact hash (OM-5 content integrity is the
# verifier's), reconciles no conflict, infers no fact, never turns absence into false,
# keeps every axis independent (no aggregate status), and derives no legitimacy verdict
# or μ/ξ. Construction checks only local structural invariants.
# The RFC-0004 VerificationInput aggregates the two arguments of
# verify(NAct, LegitimacyContext) - a nact and a legitimacy_context - into one immutable
# supplied input for a future verification attempt. Per the CTO Option-A ruling it
# carries exactly those two (the constitution is resolved from the context's
# trusted_constitutions by the future Verifier, not supplied separately, preserving
# RFC-0002 closure). It is represent-only: it stores both artifacts verbatim, validates
# only that each is the right domain type, and performs no verification - no
# id/issuer/address recomputation, no signature check, no reference resolution, no
# predicate/requirement evaluation, no determination, and no mu/xi scoring. Inconsistent
# combinations stay representable for later structured findings; no aggregate status.
# The RFC-0004 VerificationResult is the immutable record a future Verifier returns
# from verify(NAct, LegitimacyContext) (Sec. 5): a single determination
# (VerificationDetermination, the closed six-value RFC-0001 Sec. 5 vocabulary), its
# valid boolean projection, the legitimacy (mu) and coherence (xi) scores as exact
# reduced-fraction VerificationScore values or null, ordered VerificationReason
# reasons/warnings, the observed timestamp, and provenance (verifier_version, nact_id,
# context_identifier, and - when resolved - the reused ConstitutionContentAddress). It
# is represent-only: every value is caller-supplied and construction validates only
# local structure plus the RFC-0004 normative cross-field invariants (valid iff
# determination is valid, Sec. 5.2; scores present iff determination is valid/invalid,
# Sec. 6.3; mu = xi = 1 for valid and mu < 1 or xi < 1 for invalid, SC-3; reasons
# non-empty for non-valid, Sec. 5.5). It runs no verification - no id/signature/
# reference/predicate/requirement/authority/trust work, no constitution resolution, no
# score or determination computation, no clock read - and embeds no per-axis outcomes
# (RFC-0004 OQ-7 is open). The checks reject RFC-forbidden combinations; derive nothing.
__all__ = [
    "DELEGATED_ASSURANCE_SCHEMA",
    "DELEGATED_AUTHORITY_CANONICALIZATION_V1",
    "DELEGATED_PROOF_SCHEMA",
    # RFC-0036 identity continuity, lifecycle, recovery, proof, and history.
    "IDENTITY_CANONICALIZATION_V1",
    # RFC-0035 executable delegated-authority services (public Runtime boundary).
    "MAX_REDELEGATION_DEPTH",
    "REPRESENTATIVE_NACT_PROFILE_V1",
    "REPRESENTATIVE_NACT_SCHEMA_VERSION",
    "RFC_0035_CONTRACT_VERSION",
    "RFC_0036_CONTRACT_VERSION",
    "AncestorEdgeEvidence",
    "AncestorStateEvaluator",
    "AncestorStateResult",
    "ArtifactState",
    "Attestation",
    "AttestationClaimType",
    "AttestationEvidenceReference",
    "AttestationLifecycleStatus",
    "AttestationNotFoundError",
    "AttestationPrincipalReference",
    "AttestationQuery",
    "AttestationQueryEngine",
    "AttestationRegistry",
    "AttestationRegistryError",
    "AttestationSignatureReference",
    "AttestationStructuralStatus",
    "AttestationSubjectReference",
    "AttestationSubjectType",
    "AttestationTrustStatus",
    "AttestationValidationInput",
    "AttestationValidationReason",
    "AttestationValidationResult",
    "AuthenticationEventBinding",
    "AuthenticationStatus",
    "AuthenticatorBinding",
    "AuthenticatorRecord",
    "AuthorityBoundary",
    "AuthorityCoverageError",
    "AuthorityCoverageMatcher",
    "AuthorityDelegationReference",
    "AuthorityEvidenceReference",
    "AuthorityPrincipalReference",
    "AuthorityRecord",
    "AuthorityRecordNotFoundError",
    "AuthorityRecordQuery",
    "AuthorityRecordQueryEngine",
    "AuthorityRecordRegistry",
    "AuthorityRecordRegistryError",
    "AuthorityResolutionInput",
    "AuthorityResolutionOutcome",
    "AuthorityResolutionReason",
    "AuthorityResolutionResult",
    "AuthorityScope",
    "AuthoritySourceRecord",
    "AuthorityStateEvidence",
    "AuthorityStatus",
    "Availability",
    "BindingLifecycleStatus",
    "CRLEvaluationError",
    "CRLEvaluationResult",
    "CRLExpression",
    "CRLFieldReference",
    "CRLLiteral",
    "CRLOperator",
    "CRLPrimitiveEvaluator",
    "CRLResultLabel",
    "CRLRule",
    "CRLRuleEvaluationOutcome",
    "CRLRuleLoadError",
    "CRLRuleLoader",
    "CRLRuleNotFoundError",
    "CRLRuleSet",
    "CRLRuleSetError",
    "CRLRuleSetEvaluationResult",
    "CRLRuleSetEvaluator",
    "CRLSetLiteral",
    "CRLValueType",
    "CompromiseEvaluationResult",
    "CompromiseReport",
    "ConfirmationEvidence",
    "Constitution",
    "ConstitutionBoundary",
    "ConstitutionCanonicalizationError",
    "ConstitutionCanonicalizer",
    "ConstitutionComponentKind",
    "ConstitutionConstraint",
    "ConstitutionContentAddress",
    "ConstitutionContentAddressError",
    "ConstitutionContentAddresser",
    "ConstitutionPackage",
    "ConstitutionPackageAttestationReference",
    "ConstitutionPackageAuthorityReference",
    "ConstitutionPackageCanonicalizationError",
    "ConstitutionPackageCanonicalizer",
    "ConstitutionPackageDigest",
    "ConstitutionPackageDigestError",
    "ConstitutionPackageDigestor",
    "ConstitutionPackageIntegrityStatus",
    "ConstitutionPackageIntegrityVerificationError",
    "ConstitutionPackageIntegrityVerificationResult",
    "ConstitutionPackageIntegrityVerifier",
    "ConstitutionPackageIssuerReference",
    "ConstitutionPackageManifest",
    "ConstitutionPackageManifestBuilder",
    "ConstitutionPackageManifestCanonicalizationError",
    "ConstitutionPackageManifestCanonicalizer",
    "ConstitutionPackageManifestError",
    "ConstitutionPackageManifestSignature",
    "ConstitutionPackageManifestSignatureVerificationResult",
    "ConstitutionPackageManifestSignatureVerifier",
    "ConstitutionPackageManifestSigner",
    "ConstitutionPackageManifestSigningError",
    "ConstitutionPackageManifestVerificationError",
    "ConstitutionPackageNotFoundError",
    "ConstitutionPackageQuery",
    "ConstitutionPackageQueryEngine",
    "ConstitutionPackageRegistry",
    "ConstitutionPackageRegistryError",
    "ConstitutionPackageSignatureReference",
    "ConstitutionPackageTrustPolicyReference",
    "ConstitutionPackageValidationInput",
    "ConstitutionPackageValidationReason",
    "ConstitutionPackageValidationResult",
    "ConstitutionPackageValidationStatus",
    "ConstitutionPredicateEvaluationError",
    "ConstitutionPredicateEvaluationOutcome",
    "ConstitutionPredicateEvaluator",
    "ConstitutionPredicateKind",
    "ConstitutionRequirement",
    "ConstitutionRequirementEvaluationError",
    "ConstitutionRequirementEvaluationInput",
    "ConstitutionRequirementOutcome",
    "ConstitutionRequirementStatus",
    "ConstitutionResolution",
    "ConstitutionResolutionReason",
    "ConstitutionResolutionStatus",
    "ConstitutionRuleBinder",
    "ConstitutionRuleBindingError",
    "ConstitutionVerdict",
    "ConstitutionVerdictComposer",
    "ConstitutionVerdictCompositionError",
    "ConstitutionVerdictFinding",
    "ConstitutionVerdictLabel",
    "ConstitutionWeight",
    "ConstitutionalAction",
    "ConstitutionalActor",
    "ConstitutionalBoundary",
    "ConstitutionalConstraint",
    "ConstitutionalConstraintRegistry",
    "ConstitutionalContext",
    "ConstitutionalEvaluationInput",
    "ConstitutionalEvaluationPlan",
    "ConstitutionalEvaluationRecord",
    "ConstitutionalEvaluationRecorder",
    "ConstitutionalEvaluationStep",
    "ConstitutionalIntakeValidator",
    "ConstitutionalRequest",
    "ConstitutionalRequestBuilder",
    "ConstraintNotFoundError",
    "ConstraintRegistryError",
    "ContinuityOutcome",
    "ContinuityResolutionInput",
    "ContinuityResolver",
    "CoverageAwareAuthorityResolver",
    "DelegatedAuthorityAssuranceEnvelope",
    "DelegatedAuthorityMaterial",
    "DelegatedAuthorityProofCore",
    "DelegatedAuthorityResolutionInput",
    "DelegatedAuthorityResolutionResult",
    "DelegatedAuthorityResolver",
    "DeviceBinding",
    "DeviceRecord",
    "DirectAttestationValidator",
    "DirectAuthorityResolver",
    "DirectConstitutionPackageValidator",
    "DirectConstitutionRequirementEvaluator",
    "DirectDelegatedAuthorityResolver",
    "DirectTrustPolicyEvaluator",
    "DirectVerificationError",
    "DirectVerifier",
    "DuplicateAttestationError",
    "DuplicateAuthorityRecordError",
    "DuplicateCRLRuleError",
    "DuplicateConstitutionPackageError",
    "DuplicateConstraintError",
    "DuplicateTrustPolicyError",
    "EpistemicArtifactAddressError",
    "EpistemicArtifactContentAddresser",
    "EvaluationInputProjector",
    "EvaluationManifestCanonicalizationError",
    "EvaluationManifestCanonicalizer",
    "EvaluationManifestSignature",
    "EvaluationManifestSignatureVerificationResult",
    "EvaluationManifestSignatureVerifier",
    "EvaluationManifestSigner",
    "EvaluationManifestSigningError",
    "EvaluationManifestVerificationError",
    "EvaluationRecordCanonicalizationError",
    "EvaluationRecordCanonicalizer",
    "EvaluationRecordDigest",
    "EvaluationRecordDigestError",
    "EvaluationRecordDigestor",
    "EvaluationRecordManifest",
    "EvaluationRecordManifestBuilder",
    "HistoricalArtifact",
    "HistoricalArtifactClass",
    "HistoricalArtifactFailure",
    "HistoricalArtifactLoadResult",
    "HistoricalArtifactReference",
    "HistoricalArtifactRequest",
    "HistoricalArtifactStore",
    "HistoricalDelegatedAuthorityLoader",
    "HistoricalDelegatedAuthorityVerifier",
    "HistoricalIdentityArtifactStore",
    "HistoricalIdentityOutcome",
    "HistoricalIdentityVerificationResult",
    "HistoricalIdentityVerifier",
    "HistoricalVerificationOutcome",
    "HistoricalVerificationRequest",
    "HistoricalVerificationResult",
    "IdentityArtifact",
    "IdentityContinuityResult",
    "IdentityLifecycleService",
    "IdentityReasonCode",
    "IdentityRecord",
    "IdentityRecoveryAssuranceEnvelope",
    "IdentityRecoveryProofCore",
    "IssuerKeyIdentifierDeriver",
    "IssuerKeyIdentifierMatch",
    "IssuerKeyValidityWindow",
    "IssuerKeyringRecognizer",
    "IssuerRecognition",
    "IssuerRecognitionStatus",
    "IssuerTrustRecord",
    "IssuerTrustStatus",
    "JointApprovalRecord",
    "JointAuthoritySetRecord",
    "JointOutcome",
    "LegitimacyContext",
    "LifecycleVerificationResult",
    "MandateAcceptanceRecord",
    "MandateActivationRecord",
    "MandateEdge",
    "NAct",
    "NActAuthorityDemand",
    "NActConstitutionReference",
    "NActEvaluationInputProjector",
    "NActEvaluationProjectionError",
    "NActIdentifierDeriver",
    "NActIdentifierMatch",
    "NActIdentityError",
    "NActReference",
    "NActSignature",
    "NActSignaturePreimageDeriver",
    "NActSignaturePreimageError",
    "NonceLedger",
    "PrincipalAuthorityRecord",
    "QuarantineRecord",
    "QuarantineRequirement",
    "ReasonCode",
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
    "RedelegationVerificationResult",
    "RedelegationVerifier",
    "ReplacementBinding",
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
    "ResultStatus",
    "RevocationFacts",
    "RuntimeDecision",
    "RuntimeErrorDetail",
    "RuntimeResult",
    "RuntimeResultRecord",
    "SignatureVerificationOutcome",
    "SignatureVerifier",
    "StatusFact",
    "TrustAnchorReference",
    "TrustEvaluationInput",
    "TrustEvaluationReason",
    "TrustEvaluationResult",
    "TrustPolicy",
    "TrustPolicyNotFoundError",
    "TrustPolicyQuery",
    "TrustPolicyQueryEngine",
    "TrustPolicyRegistry",
    "TrustPolicyRegistryError",
    "TrustPolicyRequirementSet",
    "TrustResultStatus",
    "TrustedConstitutionResolver",
    "UsageEvidence",
    "VerificationDetermination",
    "VerificationInput",
    "VerificationReason",
    "VerificationResult",
    "VerificationScore",
    "VerificationState",
    "__version__",
    "build_identity_recovery_proof",
    "build_proof_core",
    "canonical_digest",
    "canonical_payload",
    "combine_attestation_lifecycle_statuses",
    "combine_authority_statuses",
    "combine_trust_result_statuses",
    "compare_attestation_lifecycle_statuses",
    "compare_authority_statuses",
    "compare_trust_result_statuses",
    "dominant_attestation_lifecycle_status",
    "dominant_authority_status",
    "dominant_outcome",
    "dominant_recovery_outcome",
    "dominant_trust_result_status",
    "identity_reason_outcome",
    "parse_profile",
    "reject_synthetic_authority_booleans",
    "verify_identity_artifact",
]
