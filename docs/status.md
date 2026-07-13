# Project Status — Sprint & RFC Tracker

This is the single source of truth for what has been **built** (implementation
sprints) and what has been **specified** (RFCs). It reflects the repository as of
the latest commit.

**Doctrine.** One module at a time; every module has tests; nothing advances until
tests pass; commit every successful module. The Runtime contains all
constitutional logic; applications only consume it. RFCs are architectural
authority.

**Health (latest):** `pytest` **2379 passed** · `ruff` clean · `black` clean ·
`mypy` clean (170 source files).

---

## Where we are

- The **implementation** has built the *descriptive, non-deciding* substrate of
  the Runtime: a typed object model, a result envelope, a constraint registry, a
  request builder, an intake validator, and an evaluation plan. None of these
  decide anything, evaluate any constraint, or produce a constitutional outcome.
- The **specification** (RFC-0001 … RFC-0006) now defines the full Constitutional
  Computation pipeline end to end — NAct → LegitimacyContext → Constitution (in
  CRL, over a fixed input schema) → Verifier → VerificationResult (μ/ξ) — all
  **Accepted**.
- **No evaluation, verification, scoring, or decision logic is implemented yet.**
  The RFCs specify it; the code does not perform it. This boundary is deliberate.

---

## Implementation sprints

| Sprint | Title | Status | Module(s) | Public API added |
|---|---|---|---|---|
| 1 | Repository Foundation | ✅ Complete | packaging, `intentics/`, `py.typed` | `__version__` |
| 2 | Runtime Package Boundary + Import Contract | ✅ Complete | `intentics/runtime/`, `_internal/` | (API surface + import contract; no domain symbols) |
| 3 | Constitutional Object Model | ✅ Complete | `_internal/model.py` | `ConstitutionalActor`, `ConstitutionalAction`, `ConstitutionalContext`, `ConstitutionalConstraint`, `ConstitutionalBoundary`, `ConstitutionalRequest` |
| 4 | Constitutional Result Envelope | ✅ Complete | `_internal/result.py` | `RuntimeResult`, `RuntimeErrorDetail`, `ResultStatus` |
| 5 | Constitutional Constraint Registry | ✅ Complete | `_internal/registry.py` | `ConstitutionalConstraintRegistry`, `ConstraintRegistryError`, `DuplicateConstraintError`, `ConstraintNotFoundError` |
| 6 | Constitutional Request Builder | ✅ Complete | `_internal/builder.py` | `ConstitutionalRequestBuilder` |
| 7 | Constitutional Intake Validator | ✅ Complete | `_internal/intake.py` | `ConstitutionalIntakeValidator` |
| 8 | Constitutional Evaluation Plan | ✅ Complete | `_internal/plan.py` | `ConstitutionalEvaluationPlan`, `ConstitutionalEvaluationStep` (steps carry order + optional `group`) |
| 9 | CRL Rule Object Model | ✅ Complete | `_internal/crl.py` | `CRLRule`, `CRLExpression`, `CRLOperator`, `CRLValueType`, `CRLResultLabel`, `CRLLiteral`, `CRLSetLiteral`, `CRLFieldReference` |
| 10 | CRL Rule Loader | ✅ Complete | `_internal/crl_loader.py` | `CRLRuleLoader`, `CRLRuleLoadError` |
| 11 | CRL Rule Set | ✅ Complete | `_internal/crl_rule_set.py` | `CRLRuleSet`, `CRLRuleSetError`, `DuplicateCRLRuleError`, `CRLRuleNotFoundError` |
| 12 | RFC-0006 Evaluation Input Projection | ✅ Complete | `_internal/projection.py` | `ConstitutionalEvaluationInput`, `EvaluationInputProjector` |
| 13 | CRL Primitive Evaluator | ✅ Complete | `_internal/evaluator.py` | `CRLPrimitiveEvaluator`, `CRLEvaluationResult`, `CRLEvaluationError` |
| 14 | CRL Composition Evaluation | ✅ Complete | `_internal/evaluator.py` | *(no new symbols; extends `CRLPrimitiveEvaluator`)* |
| 15 | CRL Rule Set Evaluator | ✅ Complete | `_internal/rule_set_evaluator.py` | `CRLRuleSetEvaluator`, `CRLRuleSetEvaluationResult`, `CRLRuleEvaluationOutcome` |
| 16 | Constitutional Evaluation Record | ✅ Complete | `_internal/evaluation_record.py` | `ConstitutionalEvaluationRecord` |
| 17 | Constitutional Evaluation Recorder | ✅ Complete | `_internal/evaluation_recorder.py` | `ConstitutionalEvaluationRecorder` |
| 18 | Canonical Evaluation Record Serialization | ✅ Complete | `_internal/record_canonicalization.py` | `EvaluationRecordCanonicalizer`, `EvaluationRecordCanonicalizationError` |
| 19 | Evaluation Record Digest | ✅ Complete | `_internal/record_digest.py` | `EvaluationRecordDigestor`, `EvaluationRecordDigest`, `EvaluationRecordDigestError` |
| 20 | Evaluation Record Manifest | ✅ Complete | `_internal/record_manifest.py` | `EvaluationRecordManifest`, `EvaluationRecordManifestBuilder` |
| 21 | Evaluation Manifest Canonicalization | ✅ Complete | `_internal/manifest_canonicalization.py` | `EvaluationManifestCanonicalizer`, `EvaluationManifestCanonicalizationError` |
| 22 | Evaluation Manifest Signature Object | ✅ Complete | `_internal/manifest_signature.py` | `EvaluationManifestSignature` |
| 23 | Evaluation Manifest Signer | ✅ Complete | `_internal/manifest_signer.py` | `EvaluationManifestSigner`, `EvaluationManifestSigningError` |
| 24 | Evaluation Manifest Signature Verifier | ✅ Complete | `_internal/manifest_verifier.py` | `EvaluationManifestSignatureVerifier`, `EvaluationManifestSignatureVerificationResult`, `EvaluationManifestVerificationError` |
| 25 | Authority Record Object Model | ✅ Complete | `_internal/authority.py` | `AuthorityRecord`, `AuthorityStatus`, `AuthorityPrincipalReference`, `AuthorityScope`, `AuthorityBoundary`, `AuthorityEvidenceReference`, `AuthorityDelegationReference`, `dominant_authority_status` |
| 26 | Authority Record Registry | ✅ Complete | `_internal/authority_registry.py` | `AuthorityRecordRegistry`, `AuthorityRecordRegistryError`, `DuplicateAuthorityRecordError`, `AuthorityRecordNotFoundError` |
| 27 | Authority Status Combination | ✅ Complete | `_internal/authority_status.py` | `combine_authority_statuses`, `compare_authority_statuses` |
| 28 | Authority Record Query | ✅ Complete | `_internal/authority_query.py` | `AuthorityRecordQuery`, `AuthorityRecordQueryEngine` |
| 29 | Authority Resolution Input | ✅ Complete | `_internal/authority_resolution_input.py` | `AuthorityResolutionInput` |
| 30 | Authority Resolution Result | ✅ Complete | `_internal/authority_resolution_result.py` | `AuthorityResolutionResult`, `AuthorityResolutionReason` |
| 31 | Direct Authority Resolver | ✅ Complete | `_internal/authority_resolver.py` | `DirectAuthorityResolver` |
| 32 | Authority Coverage Matcher | ✅ Complete | `_internal/authority_coverage.py` | `AuthorityCoverageMatcher`, `AuthorityCoverageError` |
| 33 | Coverage-Aware Authority Resolver | ✅ Complete | `_internal/authority_coverage_resolver.py` | `CoverageAwareAuthorityResolver` |
| 34 | Attestation Object Model | ✅ Complete | `_internal/attestation.py` | `Attestation`, `AttestationLifecycleStatus`, `AttestationSubjectType`, `AttestationClaimType`, `AttestationPrincipalReference`, `AttestationSubjectReference`, `AttestationEvidenceReference`, `AttestationSignatureReference`, `dominant_attestation_lifecycle_status` |
| 35 | Attestation Registry | ✅ Complete | `_internal/attestation_registry.py` | `AttestationRegistry`, `AttestationRegistryError`, `DuplicateAttestationError`, `AttestationNotFoundError` |
| 36 | Attestation Query | ✅ Complete | `_internal/attestation_query.py` | `AttestationQuery`, `AttestationQueryEngine` |
| 37 | Attestation Lifecycle Status Combination | ✅ Complete | `_internal/attestation_lifecycle.py` | `combine_attestation_lifecycle_statuses`, `compare_attestation_lifecycle_statuses` |
| 38 | Attestation Validation Input | ✅ Complete | `_internal/attestation_validation_input.py` | `AttestationValidationInput` |
| 39 | Attestation Validation Result | ✅ Complete | `_internal/attestation_validation_result.py` | `AttestationValidationResult`, `AttestationValidationReason`, `AttestationStructuralStatus`, `AttestationTrustStatus` |
| 40 | Direct Attestation Validator | ✅ Complete | `_internal/attestation_validator.py` | `DirectAttestationValidator` |
| 41 | Trust Policy Object Model | ✅ Complete | `_internal/trust_policy.py` | `TrustPolicy`, `TrustPolicyRequirementSet`, `TrustAnchorReference`, `TrustResultStatus` |
| 42 | Trust Policy Registry | ✅ Complete | `_internal/trust_policy_registry.py` | `TrustPolicyRegistry`, `TrustPolicyRegistryError`, `DuplicateTrustPolicyError`, `TrustPolicyNotFoundError` |
| 43 | Trust Policy Query | ✅ Complete | `_internal/trust_policy_query.py` | `TrustPolicyQuery`, `TrustPolicyQueryEngine` |
| 44 | Trust Evaluation Input | ✅ Complete | `_internal/trust_evaluation_input.py` | `TrustEvaluationInput` |
| 45 | Trust Evaluation Result | ✅ Complete | `_internal/trust_evaluation_result.py` | `TrustEvaluationResult`, `TrustEvaluationReason` |
| 46 | Trust Result Status Combination | ✅ Complete | `_internal/trust_result_combination.py` | `combine_trust_result_statuses`, `compare_trust_result_statuses`, `dominant_trust_result_status` |
| 47 | Direct Trust Policy Evaluator | ✅ Complete | `_internal/trust_policy_evaluator.py` | `DirectTrustPolicyEvaluator` |
| 48 | Trust Status Vocabulary Unification | ✅ Complete | `_internal/trust_status.py` | (no new public symbol — `TrustResultStatus` canonicalized; `AttestationTrustStatus` retained as alias) |
| 49 | Constitution Package Object Model | ✅ Complete | `_internal/constitution_package.py` | `ConstitutionPackage`, `ConstitutionPackageAuthorityReference`, `ConstitutionPackageAttestationReference`, `ConstitutionPackageTrustPolicyReference`, `ConstitutionPackageSignatureReference` |
| 50 | Constitution Package Registry | ✅ Complete | `_internal/constitution_package_registry.py` | `ConstitutionPackageRegistry`, `ConstitutionPackageRegistryError`, `DuplicateConstitutionPackageError`, `ConstitutionPackageNotFoundError` |
| 51 | Constitution Package RFC-0008 Alignment | ✅ Complete | `_internal/constitution_package.py` | `ConstitutionPackageIssuerReference` (+ CRL rule corrected, §8 fields `issuer_reference`/`canonicalization`/`boundaries`/`constraints` added) |
| 52 | Constitution Package Query | ✅ Complete | `_internal/constitution_package_query.py` | `ConstitutionPackageQuery`, `ConstitutionPackageQueryEngine` |
| 53 | Constitution Package Validation Input | ✅ Complete | `_internal/constitution_package_validation_input.py` | `ConstitutionPackageValidationInput` |
| 54 | Constitution Package Validation Result | ✅ Complete | `_internal/constitution_package_validation_result.py` | `ConstitutionPackageValidationResult`, `ConstitutionPackageValidationStatus`, `ConstitutionPackageValidationReason` |
| 55 | Direct Constitution Package Validator | ✅ Complete | `_internal/constitution_package_validator.py` | `DirectConstitutionPackageValidator` |
| 56 | Canonical Constitution Package Serialization | ✅ Complete | `_internal/constitution_package_canonicalization.py` | `ConstitutionPackageCanonicalizer`, `ConstitutionPackageCanonicalizationError` |
| 57 | Constitution Package Digest | ✅ Complete | `_internal/constitution_package_digest.py` | `ConstitutionPackageDigestor`, `ConstitutionPackageDigest`, `ConstitutionPackageDigestError` |
| 58 | Constitution Package Manifest | ✅ Complete | `_internal/constitution_package_manifest.py` | `ConstitutionPackageManifest`, `ConstitutionPackageManifestBuilder`, `ConstitutionPackageManifestError` |
| 59 | Constitution Package Manifest Canonicalization | ✅ Complete | `_internal/constitution_package_manifest_canonicalization.py` | `ConstitutionPackageManifestCanonicalizer`, `ConstitutionPackageManifestCanonicalizationError` |
| 60 | Constitution Package Manifest Signature Object | ✅ Complete | `_internal/constitution_package_manifest_signature.py` | `ConstitutionPackageManifestSignature` |
| 61 | Constitution Package Manifest Signing | ✅ Complete | `_internal/constitution_package_manifest_signing.py` | `ConstitutionPackageManifestSigner`, `ConstitutionPackageManifestSigningError` |
| 62 | Constitution Package Manifest Signature Verification | ✅ Complete | `_internal/constitution_package_manifest_verification.py` | `ConstitutionPackageManifestSignatureVerifier`, `ConstitutionPackageManifestSignatureVerificationResult`, `ConstitutionPackageManifestVerificationError` |
| 63 | Constitution Package Integrity Verification | ✅ Complete | `_internal/constitution_package_integrity_verification.py` | `ConstitutionPackageIntegrityVerifier`, `ConstitutionPackageIntegrityVerificationResult`, `ConstitutionPackageIntegrityStatus`, `ConstitutionPackageIntegrityVerificationError` |
| 64 | Constitution Object Model (RFC-0003) | ✅ Complete | `_internal/constitution.py` | `Constitution`, `ConstitutionConstraint`, `ConstitutionBoundary`, `ConstitutionRequirement` |
| 65 | Final Runtime Integration and Phase Completion | ✅ Complete | `tests/test_runtime_integration.py` (+ README/status milestone reconciliation) | *(no new public symbols; end-to-end integration suite + milestone documentation)* |
| 66 | Constitution Canonical Serialization and Content Addressing (RFC-0003) | ✅ Complete | `_internal/constitution_canonicalization.py`, `_internal/constitution_content_address.py` | `ConstitutionCanonicalizer`, `ConstitutionCanonicalizationError`, `ConstitutionContentAddresser`, `ConstitutionContentAddress`, `ConstitutionContentAddressError` |
| 67 | NAct Object Model (RFC-0001) | ✅ Complete | `_internal/nact.py` | `NAct`, `NActSignature`, `NActConstitutionReference`, `NActReference`, `NActAuthorityDemand` |
| 68 | NAct Canonical Identity and Issuer-Key Binding (RFC-0001) | ✅ Complete | `_internal/jcs.py` (shared RFC 8785 foundation), `_internal/nact_identity.py` | `NActIdentifierDeriver`, `IssuerKeyIdentifierDeriver`, `NActIdentifierMatch`, `IssuerKeyIdentifierMatch`, `NActIdentityError` |
| 69 | Constitution Rule-to-CRL Binding (RFC-0003 / RFC-0005) | ✅ Complete | `_internal/constitution_rule_binding.py` | `ConstitutionRuleBinder`, `ConstitutionRuleBindingError` |
| 70 | Constitution Predicate Evaluation (RFC-0003 / RFC-0005 / RFC-0006) | ✅ Complete | `_internal/constitution_predicate_evaluation.py` | `ConstitutionPredicateEvaluator`, `ConstitutionPredicateEvaluationOutcome`, `ConstitutionPredicateKind`, `ConstitutionPredicateEvaluationError` |
| 71 | LegitimacyContext Representational Substrate (RFC-0002) | ✅ Complete | `_internal/legitimacy_context.py` | `LegitimacyContext`, `IssuerTrustRecord`, `IssuerTrustStatus`, `IssuerKeyValidityWindow`, `RevocationFacts`, `NonceLedger` |
| 72 | Verification Input Object Model (RFC-0004) | ✅ Complete | `_internal/verification_input.py` | `VerificationInput` |
| 73 | Verification Result Object Model (RFC-0004) | ✅ Complete | `_internal/verification_result.py` | `VerificationResult`, `VerificationDetermination`, `VerificationScore`, `VerificationReason` |
| 74a | Constitution Deserialization and Trusted Artifact Resolution (RFC-0002/RFC-0003) | ✅ Complete | `_internal/constitution_resolution.py`, `_internal/constitution.py` (`from_dict` + `ConstitutionWeight` erratum) | `TrustedConstitutionResolver`, `ConstitutionResolution`, `ConstitutionResolutionReason`, `ConstitutionResolutionStatus`, `ConstitutionWeight` |
| 74b-1 | Constitution-Wide Verdict Composition (RFC-0003 §4.4) | ✅ Complete | `_internal/constitution_verdict.py` | `ConstitutionRequirementOutcome`, `ConstitutionRequirementStatus`, `ConstitutionComponentKind`, `ConstitutionVerdict`, `ConstitutionVerdictFinding`, `ConstitutionVerdictLabel`, `ConstitutionVerdictComposer`, `ConstitutionVerdictCompositionError` |
| 74b-2 | Requirement Presence/Integrity Evaluation (RFC-0003 §3.4 / RFC-0012 `ea1:`) | ✅ Complete | `_internal/constitution_requirement_evaluation.py`, `_internal/epistemic_artifact_address.py` | `DirectConstitutionRequirementEvaluator`, `ConstitutionRequirementEvaluationInput`, `ConstitutionRequirementEvaluationError`, `EpistemicArtifactContentAddresser`, `EpistemicArtifactAddressError` |
| 74c-1 | Pure Direct-Verification Prerequisites (RFC-0001 §4.3 / RFC-0006 / RFC-0002 §5) | ✅ Complete | `_internal/nact_signature_preimage.py`, `_internal/nact_evaluation_projection.py`, `_internal/issuer_recognition.py` (+ `LegitimacyContext` `ea1:` key correction) | `NActSignaturePreimageDeriver`, `NActSignaturePreimageError`, `NActEvaluationInputProjector`, `NActEvaluationProjectionError`, `IssuerKeyringRecognizer`, `IssuerRecognition`, `IssuerRecognitionStatus` |
| 74c-2 | Direct Verifier Orchestration, D1–D7, Exact μ/ξ (RFC-0004) | ✅ Complete | `_internal/direct_verifier.py` (+ RFC-0004 SC-3 replay narrowing in `_internal/verification_result.py`) | `DirectVerifier`, `DirectVerificationError`, `SignatureVerifier`, `SignatureVerificationOutcome` |

The public API therefore exposes **222 symbols** plus `__version__`, all
re-exported from `intentics.runtime` and covered by an import-boundary test. (Sprint 48
added no new public symbol: it canonicalized the existing `TrustResultStatus` and
retained the existing `AttestationTrustStatus` name as a compatibility alias to it;
Sprint 49 added the five constitution-package object-model types; Sprint 50 added the
four constitution-package-registry types; Sprint 51 added `ConstitutionPackageIssuerReference`
while aligning the model with RFC-0008; Sprint 52 added the two constitution-package-query
types; Sprint 53 added `ConstitutionPackageValidationInput`; Sprint 54 added the three
constitution-package-validation-result types; Sprint 55 added
`DirectConstitutionPackageValidator`; Sprint 56 added the two
constitution-package-canonicalization types; Sprint 57 added the three
constitution-package-digest types; Sprint 58 added the three
constitution-package-manifest types; Sprint 59 added the two
constitution-package-manifest-canonicalization types; Sprint 60 added the single
constitution-package-manifest-signature type; Sprint 61 added the two
constitution-package-manifest-signing types; Sprint 62 added the three
constitution-package-manifest-verification types; Sprint 63 added the four
constitution-package-integrity-verification types; Sprint 64 opened the RFC-0003
Constitution layer with the four constitution object-model types; Sprint 66 added
the five constitution-canonicalization and content-address types; Sprint 67 opened
the RFC-0001 NAct layer with the five NAct object-model types; Sprint 68 added the
five NAct canonical-identity and issuer-key-binding types; Sprint 69 added the two
Constitution rule-to-CRL binding types; Sprint 70 added the four Constitution
predicate-evaluation types; Sprint 71 added the six RFC-0002 LegitimacyContext
object-model types; Sprint 72 added the single RFC-0004 `VerificationInput`
object-model type; Sprint 73 added the four RFC-0004 `VerificationResult`
result-domain types; Sprint 74a added the four RFC-0002 constitution-resolution
types plus the RFC-0003 `ConstitutionWeight` exact-rational weight domain.) The
CRL rule model (Sprint 9) is a typed *representation* of an RFC-0005 rule, the CRL
rule loader (Sprint 10) is its *admission path*, and the CRL rule set (Sprint 11)
is a *descriptive collection* of loaded rules keyed by `rule_id`. The evaluation
input projection (Sprint 12) builds the *closed RFC-0006 input* (`nact`/`context`)
a future evaluator will read — admitting only explicit data, keeping missing data
missing, and mutating no request. Those four are descriptive; they produce no
result label. The **CRL primitive evaluator (Sprint 13)** is the first module that
*evaluates*: it maps a single rule's primitive predicates over the closed input to
`granted` / `not_granted` / `indeterminate` (RFC-0005), never guessing a missing
fact and never coercing a type. **Sprint 14** extends that same evaluator with the
RFC-0005 §16 connectives `all` / `any` / `not`, composing one rule's expression
tree under UNKNOWN-absorbing three-valued logic (a determinate operand never
overrides an indeterminate one, so *indeterminate* dominates *not_granted*
dominates *granted*). **Sprint 15** adds the **rule-set evaluator**: it runs that
single-rule evaluator over every rule in a `CRLRuleSet` (insertion order) and
returns the ordered per-rule outcomes — each a verdict or a structured error
(collect-all-errors) — aggregating nothing and deciding nothing. **Sprint 16**
adds the **constitutional evaluation record**: an immutable audit binding that
references the request/input/rule-set and embeds a rule-set evaluation result
verbatim; it carries a caller-supplied operational timestamp (pure CRL verdicts
stay timestamp-free) and exposes no aggregate or decision surface. **Sprint 17**
adds the **evaluation recorder**: the controlled construction path for those
records, deriving references from the artifacts, enforcing trace/result integrity,
and minting an operational id/timestamp when omitted — it constructs records only.
**Sprint 18** adds **canonical record serialization**: a deterministic canonical
JSON form (UTF-8 bytes, sorted keys) of a record — the stable substrate future
hashing/signing/verifier layers will consume; it is a pure re-encoding, not a hash
and not proof. **Sprint 19** adds the **record digest**: a deterministic SHA-256
fingerprint (lowercase hex) over those canonical bytes, recorded with its algorithm
and canonicalization-policy id — a fingerprint only, not a signature and not proof.
**Sprint 20** adds the **record manifest**: a portable description of a digest's
provenance (record identity, algorithm, digest value, canonicalization policy,
Runtime version, timestamp), built consistently from a digest — a description only,
not a signature and not proof. **Sprint 21** adds **manifest canonicalization**: a
deterministic canonical JSON form (UTF-8 bytes, sorted keys) of a manifest — the
signature-ready payload future signing/verifier layers will consume; a pure
re-encoding, not a signature and not proof. **Sprint 22** adds the **manifest
signature object**: a typed container for future signature material (identity,
algorithm, value, optional signer/public-key references) that performs no
cryptography and holds no key material. **Sprint 23** adds the **manifest signer**:
a controlled signing operation that canonicalizes a manifest and delegates signing
to a caller-supplied callable (keeping all key management outside the Runtime),
returning a signature object — signing is not verification, attestation, or a
decision. None of these is a constitution, verifier, or allow/deny decision. The loader rejects unknown or
misplaced fields (RFC-0005 §17); the set rejects duplicate identifiers; the
projection rejects `null` and unknown observations; the evaluators are pure and
raise/record structured errors on malformed/unsupported rules rather than
returning a verdict.

## RFCs (architectural authority)

| RFC | Title | Status | Version | Notes |
|---|---|---|---|---|
| [0001](rfc/rfc-0001-nact.md) | NAct Constitutional Specification | ✅ Accepted | 1.0 | the signed instrument |
| [0002](rfc/rfc-0002-legitimacy-context.md) | LegitimacyContext Specification | ✅ Accepted | 1.0 | the observable reality; "facts are admitted, not discovered" |
| [0003](rfc/rfc-0003-constitution.md) | Constitution Specification | ✅ Accepted | 1.2 | closed-world three-valued evaluation; optional scoring weights |
| [0004](rfc/rfc-0004-verifier.md) | Verifier and VerificationResult | ✅ Accepted | 1.1 | determination procedure; μ/ξ as exact structural proportions |
| [0005](rfc/rfc-0005-constitutional-rule-language.md) | Constitutional Rule Language (CRL) | ✅ Accepted | 1.1 | minimal deterministic language; indeterminate absorbing |
| [0006](rfc/rfc-0006-evaluation-input-schema.md) | Constitutional Evaluation Input Schema | ✅ Accepted | 1.0 | the closed input a rule reads; resolves RFC-0003 OQ-2 |
| [0007](rfc/rfc-0007-authority-model.md) | Constitutional Authority Model | 📝 Draft | 0.2 | opens Phase 2; authority as a first-class concept; status set + precedence (implemented as the Sprint 25 object model) |
| [0008](rfc/rfc-0008-constitution-package-model.md) | Constitution Package Model | 📝 Draft | 0.3 | portable, versioned constitution carrier |
| [0009](rfc/rfc-0009-attestation-model.md) | Attestation Model | 📝 Draft | 0.2 | bounded claims about constitutional artifacts |
| [0010](rfc/rfc-0010-trust-policy-model.md) | Trust Policy Model | 📝 Draft | 0.2 | explicit, scoped, purpose-bound trust configuration |
| 0011 | Authority Resolution and Revocation | 🔒 Reserved | — | number reserved by the RFC-0007–RFC-0010 forward references (revocation-discovery policy, RFC-0007 OQ-3); no document yet |
| [0012](rfc/rfc-0012-opaque-epistemic-artifact-reference-and-integrity-grammar.md) | Opaque Epistemic Artifact Reference and Integrity Grammar | ✅ Accepted | 1.0 | the 74b bridge: testimony/evidence reference, NFC/UTF-8 type-match, and the domain-separated `ea1:` integrity grammar (RFC 8785 JCS → SHA-256 → base32lower); ratifies R-1/R-2/O-1/O-2/O-3 |

All RFC open questions that were resolved are recorded in each document; the
remaining open questions are non-blocking and deferred to later revisions.

---

## What exists vs. what does not

**Exists (typed, tested):** the object model, result envelope, constraint
registry, request builder, intake validator, evaluation plan, the CRL rule object
model, the CRL rule loader, the CRL rule set, and the RFC-0006 evaluation input
projection (all descriptive) — plus the **CRL evaluator**, which evaluates a
*single* rule over the closed input to `granted` / `not_granted` / `indeterminate`:
its primitive predicates (Sprint 13) and, composing them within one rule, the
RFC-0005 §16 connectives `all` / `any` / `not` (Sprint 14) — and the **rule-set
evaluator** (Sprint 15), which runs that single-rule evaluator over every rule in a
`CRLRuleSet` and returns the ordered per-rule verdicts and structured errors,
aggregating nothing. The **constitutional evaluation record** (Sprint 16) is an
immutable audit binding that preserves such a result alongside references to the
request/input/rule-set, with an operational timestamp and no decision surface, and
the **evaluation recorder** (Sprint 17) is its controlled construction path
(deriving references, enforcing trace/result integrity, minting id/timestamp). The
**record canonicalizer** (Sprint 18) produces a deterministic canonical byte form
of a record, the **record digestor** (Sprint 19) computes a deterministic SHA-256
fingerprint over those bytes, the **record manifest** (Sprint 20) is a portable
description of that digest's provenance, the **manifest canonicalizer** (Sprint 21)
produces the deterministic signature-ready byte form of that manifest, the
**manifest signature object** (Sprint 22) is the typed container that carries a
signature over those bytes, the **manifest signer** (Sprint 23) is the controlled
signing operation that produces one via a caller-supplied callable, and the
**manifest signature verifier** (Sprint 24) is the controlled verification operation
that checks such a signature against the manifest's canonical form (after a
structural binding precheck) via a caller-supplied callable, reporting `verified`
true/false — together the substrate on which future attestation/trust layers will
build. The **authority record object model** (Sprint 25) opens Phase 2: a typed,
immutable representation of RFC-0007 constitutional authority (`AuthorityRecord`
and its typed parts, the closed `AuthorityStatus` set, and the pure §20.3
precedence helper `dominant_authority_status`). It represents authority status
*structurally only* — never computing it from time, revocation, chains,
signatures, or trust — and is not identity, signature, attestation, trust, or an
authorization decision; it resolves no authority and makes no decision. **Sprint
26** adds the **authority record registry**: controlled, in-memory storage that
adds, deduplicates, retrieves, and lists `AuthorityRecord` objects keyed by the
`(authority_id, authority_version)` identity pair (RFC-0007 §22) — the
authority-layer analogue of the constraint registry and CRL rule set. Storing
authority is not resolving it: the registry evaluates no chain, checks no
revocation, selects no superseding version, applies no trust, and makes no
decision. **Sprint 27** adds **authority status combination**: pure helpers
(`compare_authority_statuses`, `combine_authority_statuses`) that order and fold
already-known `AuthorityStatus` values under the RFC-0007 §20.3 precedence,
complementing the Sprint 25 pairwise `dominant_authority_status` (empty sequence →
`indeterminate`; unsupported input fails clearly). Combining status is not
resolving authority: the helpers select no version, evaluate no chain, check no
revocation, read no clock or record, apply no trust, and make no decision. **Sprint
28** adds the **authority record query**: a typed `AuthorityRecordQuery` (filter
criteria over explicit record fields, matched by literal equality/membership and
AND-combined) and an `AuthorityRecordQueryEngine` that returns matching records
from a snapshotted registry/iterable in source order (empty query → all records;
no match → empty tuple; status filtering is exact-value). Querying candidates is
not resolving authority: it selects no version, collapses/supersedes nothing,
evaluates no chain, checks no revocation, computes no status from dates, applies no
trust, and makes no decision. **Sprint 29** adds the **authority resolution
input**: the closed, typed `AuthorityResolutionInput` binding the RFC-0007 §7
authority demand (`subject_principal_id`, `required_purpose`, optional
`required_scope`/`required_jurisdiction`/`evaluation_time`) to the explicitly
admitted `candidate_authority_records`. It is closed by construction (no
registry/network/filesystem/clock access, no hidden context, no inference) and
preserves candidates verbatim and in order — duplicates and versions kept, none
selected or collapsed. Defining the resolution question is not answering it: it
resolves nothing, selects no version, evaluates no chain, applies no precedence or
trust, and makes no decision. **Sprint 30** adds the **authority resolution
result**: the typed output shape (`AuthorityResolutionResult`, with
`AuthorityResolutionReason`) a future resolver will return — echoing the demand and
carrying a `resolved_status` (an RFC-0007 state), the `matched_authority_records`
it was drawn from, optional `unresolved_reasons` (§27–§28), an optional `error`
(`RuntimeErrorDetail`, for a malformed attempt), and metadata. Shape only:
`indeterminate` may carry no matches while a determinate status must cite at least
one (a coherence invariant, not status computation). It computes no status, applies
no precedence, resolves nothing, and carries no trust/attestation/decision/allow/
deny/authorize/score/legitimacy field. **Sprint 31** adds the **direct authority
resolver** (`DirectAuthorityResolver`): the first resolver behavior — it consumes
one closed `AuthorityResolutionInput` and returns one `AuthorityResolutionResult`
using direct matches over the input's candidate records only (literal
subject/purpose/scope/jurisdiction matching, reusing the Sprint 28 query),
combining matched statuses by the RFC-0007 §20.3 precedence (Sprint 27). It reads
only the input (no registry/clock/file/network/app state), evaluates no chain,
checks no revocation, selects no version, applies no supersession or trust, and
makes no decision; no direct match yields `indeterminate` with a structured reason.
**Sprint 32** adds the **authority coverage matcher** (`AuthorityCoverageMatcher`,
`AuthorityCoverageError`): a pure helper for RFC-0007 coverage semantics — wildcard
purpose `*` (§13), wildcard scope operations/resources `*` over an exact domain
(§12), and global jurisdiction `jur:global` (§15), AND-combined. A missing required
scope/jurisdiction is vacuously covered; a missing authority-side value covers
nothing (never guessed); malformed inputs raise the structured error. It matches
declared coverage only — it never inspects `AuthorityStatus`, resolves no authority,
and coverage is neither trust nor authorization. The Sprint 31 direct resolver is
unchanged; a later coverage-aware resolver may consume this matcher. **Sprint 33**
adds the **coverage-aware authority resolver** (`CoverageAwareAuthorityResolver`): a
second resolver behavior (a new class; the Sprint 31 direct resolver is unchanged)
that resolves the same closed input but decides purpose/scope/jurisdiction
applicability with the Sprint 32 matcher (wildcard purpose/scope, global
jurisdiction, AND-combined) while matching subject by exact principal id. It reads
only the input, combines matched statuses by the RFC-0007 §20.3 precedence, reads
status verbatim, and keeps the same no-match/version/matched-record policies. It
evaluates no chain, checks no revocation, selects no version, and applies no
supersession or trust; coverage is neither trust nor authorization. **Sprint 34**
opens the **attestation** half of Phase 2 with the RFC-0009 **attestation object
model** (`Attestation` + its typed parts and closed lifecycle/subject/claim
vocabularies): a descriptive, typed *bounded claim* an attestor makes about a
constitutional artifact. It is deliberately not a signature, not authority, not
trust, not package validity, and not a decision; lifecycle status is represented,
not computed; unsupported subject_type/claim_type fail structurally; a signature
reference is not verification; an `authority_revoked` claim revokes no authority;
`attestor_authority_reference` is never resolved.
`dominant_attestation_lifecycle_status` is a pure precedence helper (withdrawn >
superseded > expired > indeterminate > active). **Sprint 35** adds the
**attestation registry** (`AttestationRegistry` + its errors): infrastructural
storage only (the attestation-layer analogue of the authority record registry),
storing/deduplicating/retrieving/listing `Attestation` objects keyed by the
`(attestation_id, attestation_version)` identity pair, insertion-ordered and
append-only. Storing an attestation is not validating it: it validates no
attestation, verifies no signature, resolves no reference or attestor authority,
applies no trust, and makes no decision. **Sprint 36** adds the **attestation
query** (`AttestationQuery`, `AttestationQueryEngine`): deterministic candidate
selection over explicit attestation fields (literal equality, AND-combined;
object-typed fields matched by their identity sub-field; enum filters exact-value,
no precedence), returning matches from a snapshotted registry/iterable in source
order (empty query returns all; no match returns an empty tuple). Querying
candidates is not validating attestations — it verifies no signature, resolves no
reference or attestor authority, infers no claim meaning, computes no lifecycle
status, and applies no trust. **Sprint 37** adds pure *lifecycle status combination*
(`combine_attestation_lifecycle_statuses`, `compare_attestation_lifecycle_statuses`)
over the RFC-0009 precedence (withdrawn > superseded > expired > indeterminate >
active), complementing the Sprint 34 pairwise `dominant_attestation_lifecycle_status`
(empty sequence → indeterminate). They combine *already-known* status values only:
they compute no lifecycle status, evaluate no validity window, process no
withdrawal/supersession claim, verify no signature, resolve no authority, and apply
no trust — a combined active is neither trusted nor authoritative, and withdrawn is
not authority revocation. **Sprint 38** adds the closed *validation input*
(`AttestationValidationInput`): the typed input a future attestation validator will
consume, binding the attestation under review to its expectations (declared
purpose/jurisdiction, optional subject/expected-type) plus admitted supporting
material (optional supporting attestations, already-computed
`attestor_authority_result` / `signature_verification_result`, optional
`reference_time`). It is closed by construction (no registry/network/filesystem/
clock/hidden context), preserves the attestation and supporting attestations
verbatim, and carries pre-computed results as data (holding them resolves no
authority and verifies no signature). It answers no validation question: it computes
no lifecycle status, verifies no signature, resolves no authority, and applies no
trust. **Sprint 39** adds the *validation result*
(`AttestationValidationResult` + `AttestationValidationReason` and the axis enum
`AttestationStructuralStatus`): the typed output shape a
future validator returns, carrying the four RFC-0009 axes as separate status values
— structural (valid/invalid/indeterminate), lifecycle (Sprint 34), attestor-authority
(existing `AuthorityStatus`, verbatim), and trust (the canonical `TrustResultStatus`
since Sprint 48; no trust evaluator) — plus optional
signature evidence, reasons, and errors. It is representation only: it computes no
status, never collapses the axes into a decision or aggregate boolean, keeps reasons
separate from errors, and treats valid/active/trusted as neither trust nor
authorization. **Sprint 40** adds the **direct attestation validator**
(`DirectAttestationValidator`): the first validator behavior — it consumes one closed
`AttestationValidationInput` and returns one `AttestationValidationResult`, mapping
admitted input material only into the four RFC-0009 axes (structural from admitted
expectation checks, lifecycle mirrored verbatim, attestor-authority from an admitted
result else indeterminate, trust always indeterminate this sprint). It reads only the
input (no registry/query/authority-resolver/clock/signature-verification/package/
trust-policy), carries a present signature result verbatim, keeps mismatches as
reasons, and reaches no decision. **Sprint 41** opens the RFC-0010 **trust layer**
with its *object model* (`TrustPolicy`, `TrustPolicyRequirementSet`,
`TrustAnchorReference`, `TrustResultStatus`): typed, structurally validated data for
trust policies (identity `policy_id` + `policy_version`) carrying three optional
constraint families — closed accepted filters, positive trust grants, and required
material. It models policy only — it evaluates nothing, applies no precedence, and
treats no policy as trust; `None` (unconstrained) is preserved distinct from an empty
tuple, and negative anchors / deny lists / distrust records / composition / policy
lifecycle are deferred. **Sprint 42** adds the **trust policy registry**
(`TrustPolicyRegistry` and its errors): infrastructural storage only — an
insertion-ordered, append-only collection keyed by `(policy_id, policy_version)` that
adds, deduplicates, retrieves, lists, and existence-checks `TrustPolicy` objects.
Storing a policy is not evaluating it: the registry computes no trust, applies no
precedence, resolves no anchor/grant/reference, and treats no policy or grant presence
as trust. **Sprint 43** adds the **trust policy query** (`TrustPolicyQuery` /
`TrustPolicyQueryEngine`): deterministic candidate selection filtering `TrustPolicy`
objects by explicit fields — scalar equality, literal collection membership
(`accepted_*` / `trusted_*` / `trust_anchor`), and requirement-flag equality —
combined with AND, in source order (empty query → all, no match → empty tuple).
Querying candidates is not evaluating trust: it applies no precedence, resolves no
anchor/grant/reference, applies no accepted filter as a gate, evaluates no required
material, composes no policies, and produces no trust result. **Sprint 44** adds the
**trust evaluation input** (`TrustEvaluationInput`): the closed, typed input a future
trust evaluator will consume — binding a `TrustPolicy` to an
`AttestationValidationResult` under a declared purpose, plus optional supporting
material (attestation, subject/claim type, opaque issuer/attestor/authority references,
opaque `trust_anchor_references`, a pre-computed signature result, `reference_time`,
supporting validation results). It is closed (no registry/query/resolver/network/
filesystem/clock/hidden context) and preserves policy, result, supporting results, and
anchor references verbatim (duplicates kept) without evaluating, reinterpreting,
resolving, or mutating them; it produces no trust result. **Sprint 45** adds the
**trust evaluation result** (`TrustEvaluationResult` / `TrustEvaluationReason`): the
typed output shape a future trust evaluator will return, carrying one RFC-0010
`TrustResultStatus` for one policy applied to one attestation judgment, plus the
considered evidence (matched filters/grants, satisfied/unsatisfied/unresolved
requirements, considered trust anchors) and reasons kept separate from errors. It is
representation only — it computes no status, applies no precedence, resolves no
anchor, combines no results, and is not authorization. **Sprint 46** adds pure
RFC-0010 **trust result status combination** (`combine_trust_result_statuses`,
`compare_trust_result_statuses`, `dominant_trust_result_status`): deterministic
precedence helpers (`not_trusted ► indeterminate ► trusted`; empty sequence →
`indeterminate`) over already-known `TrustResultStatus` values. Combining statuses is
not evaluating trust — the helpers inspect no policy/input/result/anchor/registry/
clock, derive no status from filters/grants/requirements/attestations/authority/
signatures, and return a status that is neither authorization (`trusted`) nor an
enforcement decision (`not_trusted`). **Sprint 47** adds the **direct trust policy
evaluator** (`DirectTrustPolicyEvaluator`): the first trust evaluator behavior — it
consumes one closed `TrustEvaluationInput` and returns one `TrustEvaluationResult`,
mapping admitted input material only into an RFC-0010 `TrustResultStatus` (accepted
filters as closed gates, positive grants as required trust evidence with absence →
`indeterminate`, required material against admitted material only), reconciled via
`combine_trust_result_statuses`. It reads only the input (no registry/query/resolver/
clock/anchor-resolution/signature-verification/authority-resolution/package-evaluation/
composition), records opaque evidence tokens and considered anchors, keeps mismatches
as reasons, and produces no authorization. **Sprint 48** performs **trust status
vocabulary unification**: it makes `TrustResultStatus` the single canonical RFC-0010
trust-status vocabulary (`trusted` / `not_trusted` / `indeterminate`) across the
Runtime — extracting it to a foundational module and switching
`AttestationValidationResult.trust_status` and `DirectAttestationValidator` onto it —
and retains the Sprint 39 `AttestationTrustStatus` name only as a compatibility alias
to it (not a second independent enum). It is representation only: it changes the type
used to name trust outcomes, never what is trusted, not_trusted, or indeterminate, and
adds no new public symbol. **Sprint 49** adds the **constitution package object model**
(RFC-0008): `ConstitutionPackage` plus four opaque reference types (authority /
attestation / trust-policy / signature). It is a *descriptive carrier* — a typed,
structurally validated bundle with identity (`package_id` + `package_version`,
exact-match), a required declared purpose and optional free-form jurisdiction, opaque
references to authority/attestation/trust-policy material, at least one CRL material
source (embedded `crl_rule_set` and/or opaque `crl_rule_set_reference`; both may coexist,
embedded authoritative), detached signature
references, and metadata. It resolves no reference (no network/filesystem/registry/
database/external/ambient lookup), evaluates no rule set, validates no authority or
attestation, evaluates no trust policy, verifies no signature, and canonicalizes
nothing; full `AuthorityRecord`/`Attestation`/`TrustPolicy` objects are never embedded
(references only), signatures are detached, and package existence is not validity,
trust, authority, or authorization. **Sprint 50** adds the **constitution package
registry** (`ConstitutionPackageRegistry` and its errors) — *infrastructural storage
only*: an insertion-ordered, append-only collection keyed by the `(package_id,
package_version)` identity that holds, deduplicates, retrieves, and lists
`ConstitutionPackage` objects. Storing a package is not evaluating it: the registry
evaluates no package, loads/evaluates no CRL rule set, resolves no reference, validates
no authority/attestation, evaluates no trust policy, verifies no signature, and creates
no digest/manifest/signature; package existence is not validity, and a stored package is
not trusted, authoritative, or authorized. Duplicate identities and missing lookups fail
clearly; identity is exact-match with no silent substitution. **Sprint 51** *aligns the
constitution package model with RFC-0008*: it corrects the CRL material rule to
**at-least-one** (embedded `crl_rule_set` and/or opaque `crl_rule_set_reference` — both
may coexist with the embedded set authoritative and the reference metadata-only; only
neither fails), and adds the four RFC-0008 §8 REQUIRED fields — `issuer_reference` (opaque
`ConstitutionPackageIssuerReference`, a claim not proof), `canonicalization` (a policy-id
string, descriptor only — no canonical bytes), `boundaries` and `constraints` (the RFC-0003
object-model types, carried explicitly, MAY be empty but MUST be supplied). All four are
**descriptive only**: naming a canonicalization policy produces no bytes, boundaries are not
enforced, constraints are not evaluated, and the issuer reference is not resolved.
`attestation_references` / `trust_policy_references` remain approved opaque extension fields.
**Sprint 52** adds the *constitution package query* (`ConstitutionPackageQuery` /
`ConstitutionPackageQueryEngine`): deterministic candidate selection over
`ConstitutionPackage` objects by explicit fields — scalar equality, issuer identity
(`issuer_reference` vs `principal_id`), literal membership of a singular value against a
collection item's stable identifier (authority / attestation / trust-policy / signature
references, and boundary / constraint identifiers), and CRL-material presence — combined
with AND, preserving source order (empty query → all, no match → empty tuple). It is the
RFC-0008 analogue of the trust-policy (43), attestation (36), and authority (28) queries.
Querying candidates is not validating packages: it resolves no reference, loads/evaluates
no CRL material, canonicalizes nothing, verifies no signature, applies no trust policy,
validates no attestation, and infers no package validity/trust/authority/authorization —
every result is a candidate only.
**Sprint 53** adds the *constitution package validation input*
(`ConstitutionPackageValidationInput`): the closed, typed input a future package validator
will consume, binding a `ConstitutionPackage` to a declared purpose plus optional expected
identity/issuer fields and optional already-computed supporting material (issuer-authority /
authority-resolution / attestation-validation / trust-evaluation results, and opaque
`RuntimeResult` signature-verification / canonicalization / CRL-rule-set-validation
outcomes). It is the RFC-0008 analogue of the attestation validation input (38) and trust
evaluation input (44). It preserves every value verbatim and in order (duplicates kept) and
is input-not-answer: it validates no package, checks no expected-field consistency, enforces
no boundary/constraint identifier uniqueness (RFC-0008 §32 still deferred), evaluates no
boundary/constraint, resolves no reference, loads/evaluates no CRL material, canonicalizes
nothing, verifies no signature, validates no attestation, evaluates no trust policy, resolves
no authority, reads no registry/query/resolver/clock/network/filesystem/ambient context, and
makes no decision.
**Sprint 54** adds the *constitution package validation result*
(`ConstitutionPackageValidationResult` + `ConstitutionPackageValidationStatus` +
`ConstitutionPackageValidationReason`): the typed output shape a future package validator
will return, recording a package-validation outcome across separate axes — structural
(required), issuer-authority and authority (`AuthorityStatus`), attestation / signature /
canonicalization / crl-material / boundary / constraint
(`ConstitutionPackageValidationStatus` = valid/invalid/indeterminate), and trust
(`TrustResultStatus`) — plus matched supporting result material (carried verbatim), opaque
requirement-disposition tokens, and separated reasons vs errors. It is the RFC-0008 analogue
of the attestation validation result (39) and trust evaluation result (45), and is
representation only: it computes no axis, resolves no reference, evaluates no CRL rule,
canonicalizes nothing, verifies no signature, validates no attestation, evaluates no trust,
resolves no authority, enforces/evaluates no boundary/constraint, adds no aggregate
package_valid boolean, and makes no decision. It does not implement the validator itself.
**Sprint 55** adds the *direct constitution package validator*
(`DirectConstitutionPackageValidator`): the first package validator behavior, consuming one
closed `ConstitutionPackageValidationInput` and returning one
`ConstitutionPackageValidationResult`. It performs direct structural expectation checks
(expected package id/version/issuer), enforces the RFC-0008 at-least-one CRL material rule,
checks required descriptive fields, and detects duplicate boundary/constraint identifiers
(RFC-0008 §32 — now permitted as the first validator) — distilling/preserving admitted
authority/attestation/trust/signature/canonicalization/CRL result material into the axes
(combining trust statuses only via the pure RFC-0010 combiner). It is the RFC-0008 analogue of
the direct attestation validator (40) and direct trust policy evaluator (47), and is direct and
closed: it reads no registry, runs no query, resolves no reference, resolves no authority,
validates no attestation, evaluates no trust policy, loads/evaluates no CRL rule set,
canonicalizes nothing, verifies no signature, reads no clock, evaluates no package, adds no
aggregate package_valid boolean, and makes no allow/deny/authorize decision.
**Sprint 56** adds *canonical constitution package serialization*
(`ConstitutionPackageCanonicalizer`, `ConstitutionPackageCanonicalizationError`): the
deterministic UTF-8 canonical-JSON substrate of a `ConstitutionPackage`, produced from its
own `to_dict` under the Phase 1 `intentics-canonical-json/1` policy (recursively sorted
object keys, compact separators, `ensure_ascii=False`, no NaN/Infinity, preserved declared
array order). It begins the RFC-0008 integrity chain (object → canonical serialization →
digest → manifest → signature → verification) reusing the Phase 1 discipline; both CRL
material sources serialize when both are present, absent optionals are explicit nulls, and
empty collections are deterministic. Canonicalization is not proof and not validation: it
computes no digest, creates no manifest, signs nothing, verifies no signature, evaluates no
package, evaluates/loads no CRL rule set, resolves no reference (references stay opaque,
signature references stay detached), evaluates no boundary/constraint, and mutates nothing.
**Sprint 57** adds the *constitution package digest*
(`ConstitutionPackageDigestor`, `ConstitutionPackageDigest`,
`ConstitutionPackageDigestError`): a deterministic SHA-256 fingerprint over a package's
Sprint 56 canonical bytes, recorded as a lowercase-hex value with its fixed algorithm
(`sha-256`), the canonicalization-policy id it was computed against, and the package
revision identity (`package_id` + `package_version` — the RFC-0008 §10 digesting unit).
It is the RFC-0008 §21 digest step of the same integrity chain (object → canonical
serialization → digest → manifest → signature → verification) and the RFC-0008 analogue of
the Sprint 19 evaluation-record digest. A digest is a fingerprint only — not a signature,
signer, public key, manifest, attestation, trust, authority, verifier result, package
validity, or any decision/aggregate surface: the digestor resolves no reference,
evaluates/loads no CRL rule set, validates no authority or attestation, evaluates no trust
policy, verifies no signature, reads no clock, and mutates nothing.
**Sprint 58** adds the *constitution package manifest*
(`ConstitutionPackageManifest`, `ConstitutionPackageManifestBuilder`,
`ConstitutionPackageManifestError`): the RFC-0008 §20 integrity-metadata description of one
versioned package — which package revision (`package_id` + `package_version`, §10) was
digested, with which algorithm and digest value, under which canonicalization policy —
carrying its own `manifest_id` reference handle and none of the package's contents. Per
RFC-0008 OQ-6 it reuses the Phase 1 manifest *pattern* as a package-specific object (not
literal `EvaluationRecordManifest` reuse), with three RFC-justified deviations from the
Sprint 20 record manifest: it names a package revision (not a record/trace id), it is
clock-free and runtime-version-free (RFC-0008 §35/§36 embed no clock — the manifest stays
deterministic and reconstructable from the digest), and it enforces a supported digest
algorithm (the Sprint 57 fixed `sha-256`). The builder derives identity/algorithm/value/
canonicalization from a `ConstitutionPackageDigest` (consistent by construction) and
reconciles any caller-asserted identity field, failing clearly (structured
`ConstitutionPackageManifestError`) on a mismatch or non-digest input; the frozen value
object validates its own fields (plain `TypeError`/`ValueError`). It is a description only —
not proof, not a signature, not attestation, not trust, not authority, not package validity,
and not verification: the builder resolves no reference, canonicalizes nothing,
evaluates/loads no CRL rule set, validates no authority or attestation, evaluates no trust
policy, signs nothing, verifies no signature, reads no clock, and mutates nothing.
**Sprint 59** adds *constitution package manifest canonicalization*
(`ConstitutionPackageManifestCanonicalizer`,
`ConstitutionPackageManifestCanonicalizationError`): the deterministic UTF-8 canonical-JSON
form of a `ConstitutionPackageManifest`, produced from the manifest's own `to_dict` under
the Phase 1 `intentics-canonical-json/1` policy (recursively sorted object keys, compact
separators, `ensure_ascii=False`, no NaN/Infinity, preserved array order). It is the
manifest-canonicalization step of the RFC-0008 integrity chain (object → canonical
serialization → digest → manifest → manifest canonicalization → signature → verification) and
the analogue of the Sprint 21 evaluation-manifest canonicalizer; the produced bytes are the
stable payload a future package signer/verifier will sign and check. It reuses the established
canonical-JSON policy rather than introducing a second format, and the manifest's own
`canonicalization` field (the policy the package *digest* was computed against) is preserved
verbatim as data, never re-derived. Malformed input fails clearly (`invalid_manifest`) and
unserializable content fails clearly (`unserializable_manifest`) rather than leaking a raw
serializer exception. Canonicalization is not a signature, not proof, not attestation, not
trust, not authority, and not verification: it recomputes no digest, resolves no reference,
evaluates/loads no CRL rule set, signs nothing, verifies no signature, reads no clock, and
mutates nothing.
**Sprint 60** adds the *constitution package manifest signature object*
(`ConstitutionPackageManifestSignature`): the RFC-0008 §22 typed, immutable *container* for a
(future) detached cryptographic signature over a canonical `ConstitutionPackageManifest` — the
signed package revision (`package_id` + `package_version`, §10), the `manifest_id` signed, the
canonicalization policy of the signed payload, the signature `algorithm` and `value`, and
optional `signer` / `public_key_reference`. It is the signature-object step of the integrity
chain (object → canonical serialization → digest → manifest → manifest canonicalization →
signature → verification) and the analogue of the Sprint 22 evaluation-manifest signature
object. Per RFC-0008 §22 — which defers the signed payload and signature algorithm to a later
RFC — and matching `EvaluationManifestSignature` / `AttestationSignatureReference`, `algorithm`
is a required non-empty **opaque** label (no closed vocabulary; an unknown algorithm is not
rejected) and `value` is a required non-empty **opaque** string (no encoding enforced); the
object introduces no supported-algorithm vocabulary and no cryptographic policy (CTO ruling).
Following the RFC-0008 package pattern it names a package revision (not a record/trace id) and
is clock-free (no `created_at`; §35/§36 embed no clock) with no metadata map, keeping it
deterministic. It performs NO cryptography, holds NO key material (`signer` /
`public_key_reference` are opaque references, never key bytes and never a private key), and a
well-formed object is not a claim that the signature is valid — it carries no
verification/trust/authority result, certificate/trust chain, decision, or aggregate surface.
Signing and verification are later, separately-reviewed sprints.
**Sprint 61** adds *constitution package manifest signing*
(`ConstitutionPackageManifestSigner`, `ConstitutionPackageManifestSigningError`): the RFC-0008
§22 signing *operation* that canonicalizes a `ConstitutionPackageManifest` via the reused
Sprint 59 canonicalizer (never re-serializing), passes those canonical bytes to a
caller-supplied `signing_function` (`Callable[[bytes], str]`), and returns a
`ConstitutionPackageManifestSignature` bound to the manifest's package/manifest identity — the
analogue of the Sprint 23 evaluation-manifest signer. Key management is out of scope: the signer
never generates, stores, loads, rotates, selects, or discovers keys and calls no external
service; all key material stays in the caller's callable and no Runtime model holds a key.
Consistent with the package layer it is deterministic and clock-free — it mints no `uuid` and
reads no clock, so `signature_id` is caller-supplied (as the Sprint 58 manifest builder requires
`manifest_id`) and the same manifest + `signature_id` + deterministic `signing_function` yields an
identical signature. Per RFC-0008 §22 / the Sprint 60 ruling, `algorithm` is a required non-empty
opaque label (no supported vocabulary, no `unsupported_algorithm` path). Failures are structured,
never raw: `invalid_manifest`, `canonicalization_failed`, `missing_signing_function`,
`signing_failed` (reporting only the exception type — no raw message leaked),
`invalid_signature_value`, and `invalid_signature_fields`; malformed signer output is never
silently repaired. Signing is not verification, not trust, not authority, and not a decision: the
signer verifies nothing, resolves no key/certificate/identity, evaluates no issuer authority,
validates/loads/resolves no package, inspects no package contents, and mutates nothing.
**Sprint 62** adds *constitution package manifest signature verification*
(`ConstitutionPackageManifestSignatureVerifier`,
`ConstitutionPackageManifestSignatureVerificationResult`,
`ConstitutionPackageManifestVerificationError`), **completing the RFC-0008 §22 integrity chain**
(object → canonical serialization → digest → manifest → manifest canonicalization → signature →
verification). It canonicalizes a `ConstitutionPackageManifest` via the reused Sprint 59
canonicalizer and asks a caller-supplied `verification_function`
(`Callable[[bytes, signature], bool]`) whether a `ConstitutionPackageManifestSignature` matches
those canonical bytes — the analogue of the Sprint 24 evaluation-manifest verifier. Verification
establishes exactly one fact — the signature correctly matches the canonical bytes under the
caller's function — and is **not** trust, authority, issuer legitimacy, certificate/CRL
validation, package validity, or a decision: **a correctly signed package may still be completely
untrusted.** Key management stays with the caller (the verifier holds/loads/resolves no key and
calls no external service) and the Runtime stays cryptographically implementation-agnostic. API
misuse (a non-manifest / non-signature input or a missing callable) raises the structured error
(`invalid_manifest` / `invalid_signature` / `missing_verification_function`); every actual attempt
instead returns a result: a structural binding precheck (`package_id` / `package_version` /
`manifest_id` / `canonicalization`) failing yields `verified=False` + `binding_mismatch` (callable
not invoked), a canonicalization failure yields `canonicalization_failed`, a raising callable
yields `verification_failed` (reporting only the exception type — no raw message), a non-bool
return yields `invalid_verification_result`, a clean `False` yields `verified=False` with no error,
and `True` yields `verified=True`. The result carries only the signature/package/manifest identity,
the algorithm, `verified`, and an optional error — no trust/authority/decision/admit surface — and
mutates neither the manifest nor the signature.
**Sprint 63** adds *constitution package integrity verification*
(`ConstitutionPackageIntegrityVerifier`, `ConstitutionPackageIntegrityVerificationResult`,
`ConstitutionPackageIntegrityStatus`, `ConstitutionPackageIntegrityVerificationError`), the
RFC-0008 §21–§22 **composite** operation that *orchestrates* the existing chain components and
introduces **no** new serialization, digest, canonicalization, signing, or cryptographic path. It
checks that a `ConstitutionPackage`, its `ConstitutionPackageManifest`, and its detached
`ConstitutionPackageManifestSignature` form one unbroken binding: the versioned identity
(`package_id` / `package_version`, plus `manifest_id` between manifest and signature) is
consistent, the digest recomputed via the Sprint 57 `ConstitutionPackageDigestor` matches the
manifest's recorded digest metadata (mapping `digest.algorithm`/`value` →
`manifest.digest_algorithm`/`digest_value`), the canonicalization policy agrees, and the signature
verifies via the reused Sprint 62 verifier under a caller-supplied `verification_function`. It
reports a **three-valued** status that is never collapsed: `verified` (every check passed),
`not_verified` (a *determinate* break — `identity_mismatch` / `digest_mismatch` /
`canonicalization_policy_mismatch` / `signature_not_verified`), or `indeterminate` (the binding
could *not* be determined — `digest_calculation_failed` / `signature_verification_failed` /
`integrity_verification_failed`). API misuse (a non-package / non-manifest / non-signature input or
a missing callable) raises the structured error (`invalid_package` / `invalid_manifest` /
`invalid_signature` / `invalid_verifier`); every actual attempt returns a result carrying
`package_id` / `package_version` / `status` / `digest_verified` / `signature_verified` and, for any
non-`verified` status, an error detail reporting only an exception type — never a raw message, so no
serializer or cryptographic detail leaks. Integrity is authenticity of **binding**, never trust or
authority: an intact binding is not issuer legitimacy, certificate/CRL validation, package
validity, or a decision — **a fully intact package may still be completely untrusted**. The
verifier resolves no reference, reads no registry or clock, holds no key, inspects no constitution
content, and mutates nothing.
**Sprint 64** opens the **RFC-0003 Constitution layer** with its object model
(`Constitution`, `ConstitutionConstraint`, `ConstitutionBoundary`, `ConstitutionRequirement`) —
the immutable, versioned normative framework that binds evaluation meaning to a shared identifier
vocabulary. A `Constitution` names an identity (`identifier` + `version`, matched **exactly** per
VS-1/VS-3 — no silent substitution; see `.identity`) and declares its components over that
vocabulary: `constraints` (positive requirements — "must hold"; outcome
satisfied/violated/indeterminate), `boundaries` (limits on the scope of authority — "may not
exceed"; within/exceeded/indeterminate), `requirements` (required testimony/evidence types;
met/unmet/indeterminate), plus optional non-normative `metadata` (which MUST NOT affect a verdict).
Each constraint/boundary carries an **opaque** `rule` — the evaluable predicate in the
constitutional language's concrete syntax, which RFC-0003 defers (OQ-1) — carried verbatim, never
parsed or evaluated; each component MAY carry an optional non-negative `weight` (default `1.0`) used
**only** by a future verifier's μ/ξ scoring and **never** affecting the three-valued verdict (OQ-9,
resolved by RFC-0004). Boundaries are constructs **distinct** from constraints (OQ-8) and group no
constraints — unlike the legacy descriptive `ConstitutionalBoundary`. It is **representation only**
(RFC-0003 §2.4/§7/INV-7): it evaluates nothing, reads no evaluation input, observes/resolves
nothing, renders no determination or score, holds no state, and makes no decision; identifier
uniqueness (INV-6) and other structural validation are deferred to a later constitution-validation
layer, so duplicate identifiers are carried, not rejected.
**Sprint 65** is the **final integration and phase-completion** sprint of the 65-sprint Runtime
plan. It adds **no new constitutional logic and no new public symbol**; instead it delivers an
end-to-end **integration suite** (`tests/test_runtime_integration.py`) that exercises the
components built across Sprints 1–64 **through the public API only** — a constitutional-evaluation
path (request → projection → rule-set evaluation → immutable record), an authority/attestation/trust
path (status precedence preserved; an attestation validation result feeds trust evaluation), and
the full constitution-package pipeline (construction → canonicalization → digest → manifest →
manifest canonicalization → detached signing → signature verification → composite integrity
verification → validation orchestration, using deterministic non-secret fakes) — and confirms
import hygiene (no private helper exported, every export resolvable, no duplicates, no circular
imports), cross-cutting determinism and immutability, structured-error and indeterminacy
propagation, fail-closed integrity, no raw-exception leakage, and that the deterministic core
carries no network, filesystem, wall-clock, or key material. It also reconciles the milestone
documentation (README status; this tracker). All quality gates pass (pytest 1940, ruff, black,
mypy). The milestone is complete; all deferred functionality remains explicitly deferred.

**Sprint 66** opens the **post-milestone RFC-0001–0004 completion track** at its root: the
Constitution's **canonical serialization and content address** (RFC-0003 §3.1, OQ-7;
RFC-0001 §4.2.4). Per CTO Decision A, the constitutional core adopts a **true RFC 8785
(JCS)** canonical form (policy `jcs-rfc8785/1`) — object members ordered by UTF-16 code
unit, numbers per the ES6 `Number::toString` form (`1.0` → `1`) — which is **distinct
from** and leaves **unchanged** the `intentics-canonical-json/1` policy used by the
ConstitutionPackage and evaluation-record integrity chains. `ConstitutionCanonicalizer`
produces the deterministic canonical bytes; `ConstitutionContentAddresser` computes the
address an NAct's `constitution_reference.hash` pins — `b` + unpadded lowercase base32 of a
**SHA2-256 multihash** over those bytes (CTO ruling Q1c/Q2), self-describing so the hash
algorithm is not baked in implicitly. It is substrate only: it canonicalizes and addresses,
but parses no opaque rule, interprets no weight, resolves nothing, evaluates nothing, and
renders no verdict or score. The bespoke NAct `na1:` / issuer `ik1:` schemes are **not**
generalized here; they are deferred to the NAct sprint. No `constitution:` prefix is
introduced. All quality gates pass (pytest 1996, ruff, black, mypy).

**Sprint 67** implements the **RFC-0001 NAct object model** — the immutable,
representational signed instrument that *demands* (does not grant) authority. `NAct`
carries all 13 RFC-0001 §4.2 fields as caller-supplied, structurally-validated **claims**
(`NActSignature`, `NActConstitutionReference`, `NActReference`, `NActAuthorityDemand`, and
an embedded `ConstitutionalRequest` `action_specification` under D-8 reuse). Per the CTO
Option-A ruling it is representation **only**: construction validates field-local structure
— the `na1:` id and `ik1:` issuer grammars, the multibase base32lower SHA2-256-multihash
`constitution_reference.hash`, a 16-byte base64url `nonce`, RFC 3339 UTC `Z` timestamps with
`creation_time` strictly before `expiration_time` — but **derives no identity, recomputes no
id, verifies no signature, resolves/hash-checks no Constitution, resolves no
testimony/evidence, evaluates no demand, and renders no determination or score**. Structural
validity does not imply derivational correctness; that (and the Sprint 66 canonicalizer,
which is **not** invoked here) belongs to the Verifier (RFC-0004) or a later
identity-derivation step. The bespoke `na1:`/`ik1:` *derivation* is deferred with it. All
quality gates pass (pytest 2041, ruff, black, mypy).

**Sprint 68** implements that deferred **NAct canonical identity and issuer-key binding**
(RFC-0001 D-3/D-4) — *derivation and structural comparison only*, changing neither the
Sprint 67 object model nor performing any cryptographic verification, trust, or resolution.
The RFC 8785 (JCS) canonicalizer built in Sprint 66 is first extracted into a shared private
foundation, `_internal/jcs.py` (policy `jcs-rfc8785/1`), which the Constitution canonicalizer
now delegates to byte-for-byte; JCS is implemented once and never reimplemented, and
`intentics-canonical-json/1` is never used here. `NActIdentifierDeriver` derives the `na1:` id
as `"na1:" + base32lower(SHA-256(JCS(the 11 fields minus id and signature)))`, and
`IssuerKeyIdentifierDeriver` derives the `ik1:` issuer-key id as
`"ik1:" + base32lower(SHA-256(raw decoded public_key bytes))` — both over the **raw 32-byte
digest** in RFC 4648 base32, lowercase, unpadded, with **no** multibase `b` prefix and **no**
multihash wrapper (deliberately distinct from the Sprint 66 Constitution address). Each
exposes a `matches`/`matches_nact` comparison returning a frozen `NActIdentifierMatch` /
`IssuerKeyIdentifierMatch` (`supplied`, `derived`, `matches`), and validators that accept only
the exact grammars. All identifiers are locked against **repository-owned fixed vectors —
implementation vectors under the current CTO interpretation, not RFC-published conformance
vectors** (RFC-0001 publishes none). These services **establish no authenticity,
authorization, ownership, trust, signature validity, or constitutional legitimacy** (that is
the Verifier's, RFC-0004), mutate no NAct, hold no key, and resolve nothing. All quality gates
pass (pytest 2096, ruff, black, mypy).

**Sprint 69** implements the **Constitution rule-to-CRL binding** adapter (RFC-0003 /
RFC-0005) — the narrow, *fail-closed* layer that converts a Constitution opaque rule string
into a typed `CRLRule`. Per the CTO Decision-C1 ruling it binds only the two RFC-0003 kinds
that actually carry an opaque CRL rule string — `ConstitutionConstraint.rule` and
`ConstitutionBoundary.rule`; a `ConstitutionRequirement` is a presence/integrity obligation
(RFC-0003 §3.4) and carries no rule, so it is deliberately excluded and the Sprint 64 schema
is unchanged. `ConstitutionRuleBinder.bind(rule)` requires a non-empty string, parses it as
**strict JSON** — rejecting malformed JSON, duplicate object keys, and non-finite numbers
(`NaN`/`Infinity`, including overflow floats), which the loader's own permissive `json.loads`
would silently accept — then delegates projection and structural validation to the existing
Sprint 10 `CRLRuleLoader` (which admits a parsed mapping via `CRLRule.from_dict`, rejecting
unknown/missing fields, RFC-0005 §17). It invents no second CRL schema, adds no operator or
coercion, and returns the `CRLRule` directly (loader convention, no envelope). It is a pure
data adapter: **no `eval`/`exec`, dynamic import, object deserialization, template, or
network/filesystem access**, and an unknown discriminator fails closed through the loader's
operator enum. Structured `ConstitutionRuleBindingError`s preserve the distinction between
malformed JSON, structurally unsupported JSON, valid JSON that is not a valid CRL rule, and an
internal binding failure. **Binding a rule is not evaluating it** — no constraint/boundary
outcome, verdict, μ/ξ score, or authorization is produced (those remain deferred). All quality
gates pass (pytest 2156, ruff, black, mypy).

**Sprint 70** implements **Constitution predicate evaluation** (RFC-0003 / RFC-0005 /
RFC-0006) — the narrow, deterministic, fail-closed layer that evaluates a **single**
predicate-bearing component against a supplied closed input by reusing the pipeline end to
end: the Sprint 69 binder (opaque JSON → `CRLRule`) then the existing RFC-0005
`CRLPrimitiveEvaluator` over a `ConstitutionalEvaluationInput` (RFC-0006). Per the CTO
Decision-C1 / Sprint-70 ruling `ConstitutionPredicateEvaluator.evaluate` accepts only a
`ConstitutionConstraint` or `ConstitutionBoundary` (the closed `ConstitutionPredicateKind`);
a `ConstitutionRequirement` — a presence/integrity obligation with **no** rule (RFC-0003
§3.4) — and any other type are **rejected before binding** with a structured
`unsupported_rule_kind` error, never touching a rule, the binder, or the CRL evaluator (a
requirement's obligation is a separate, future RFC-0004-aligned mechanism). The immutable
`ConstitutionPredicateEvaluationOutcome` preserves the kind, identifier, and inert weight,
and carries **either** the exact RFC-0005 `CRLResultLabel` (`granted`/`not_granted`/
`indeterminate`, with an indeterminate reason) **or** a structured binding/CRL error —
never mapping a binding failure to `not_granted` or an internal failure to `indeterminate`.
Weight is inert (carried, never multiplied/ranked/aggregated; μ/ξ stay deferred). It answers
only *"what is this one predicate's CRL outcome?"*: it aggregates nothing, derives no
Constitution-wide status or NAct verdict, computes no μ/ξ, and authorizes nothing. The
Sprint 69 binder is the **sole** binding path (no second JSON parser), and no `eval`/`exec`,
dynamic import, deserialization, or network/filesystem access exists. All quality gates pass
(pytest 2201, ruff, black, mypy).

**Sprint 71** implements the **RFC-0002 LegitimacyContext representational substrate** — the
immutable object model of the observable constitutional reality supplied to a *future*
RFC-0004 verifier at one `verification_time`. Per the CTO Decision-D1 ruling it is
**represent-only**: `LegitimacyContext` carries the RFC-0002 §4 fields — `identifier`,
`verification_time` (RFC 3339 UTC `Z`), `skew_tolerance` (non-negative seconds),
`trusted_constitutions` / `resolved_testimony` / `resolved_evidence` (opaque,
content-addressed artifacts kept as immutable JSON), `issuer_keyring`, optional
`revocation_facts` / `nonce_ledger`, and `metadata` — with the value objects
`IssuerTrustRecord`, the closed `IssuerTrustStatus` (`trusted`/`untrusted`/`revoked`),
`IssuerKeyValidityWindow`, `RevocationFacts`, and `NonceLedger`. Construction validates only
**local structural** invariants (non-empty identifier; valid UTC `Z` timestamps; non-negative
skew; well-formed content-address / `ik1:` / `na1:` / nonce values reusing the Sprint 66–68
validators; JSON-only artifacts rejecting NaN/∞ and arbitrary objects). It **evaluates
nothing**: it resolves no reference, **recomputes no artifact hash** (OM-5 / INV-5 content
integrity is a verifier obligation, deferred — artifacts are opaque and no content address is
computed here), infers no fact, never turns absence into false, preserves supplied order and
duplicates, keeps every RFC-0002 axis independent (**no aggregate context status**), and
derives no legitimacy verdict or μ/ξ. Context identity (OQ-1), attestation (OQ-2), and the
keyring/revocation/nonce-scope semantics (OQ-3–5) remain deferred. All quality gates pass
(pytest 2247, ruff, black, mypy).

**Sprint 72** implements the **RFC-0004 Verification Input object model** — the immutable
aggregate of the materials supplied for *one* future verification attempt. RFC-0004 defines
the verifier as the two-argument function `verify(NAct, LegitimacyContext) →
VerificationResult` (§3, INV-1); per the CTO **Option-A ruling** `VerificationInput` carries
exactly those two arguments — `nact` and `legitimacy_context` — and nothing more. The
constitution the verifier evaluates is **not** a separate input: it is resolved from the
LegitimacyContext's `trusted_constitutions` by the NAct's `constitution_reference` (§4 D3,
RFC-0002 §4.2.4/§5), so a standalone Constitution field would contradict the signature,
duplicate the context, and break RFC-0002 closure (INV-9). It is **represent-only**: it
stores both artifacts verbatim, validates only that each is the correct public domain type
(`NAct` / `LegitimacyContext`), and performs **no** verification — it recomputes no NAct or
issuer-key `id`, verifies no signature, recomputes no content address, resolves no reference,
compares the NAct's constitution reference to nothing, evaluates no predicate or requirement,
derives no determination, and computes no μ/ξ. Inconsistent, mismatched, or incomplete
combinations remain fully representable so the future Verifier can render structured findings;
there is **no aggregate input status**. All quality gates pass (pytest 2275, ruff, black,
mypy).

**Sprint 73** implements the **RFC-0004 Verification Result object model** — the immutable
record a *future* Verifier returns from `verify(NAct, LegitimacyContext)` (§5). It exposes
`VerificationResult` plus three subordinate types: `VerificationDetermination` (the closed
six-value RFC-0001 §5 vocabulary — *valid*, *invalid*, *expired*, *revoked*, *tampered*,
*unverifiable*), `VerificationScore` (an exact reduced-fraction `{num, den}` rational in
`[0, 1]` per §6.5), and `VerificationReason` (a `{code, message, details}` structured entry,
reused for both `reasons` and `warnings`; the reason-code taxonomy stays deferred as OQ-4).
The result carries `determination`, the `valid` boolean, the `legitimacy_score` (μ) and
`coherence_score` (ξ) or null, ordered `reasons` / `warnings`, the observed `timestamp`, and
provenance (`verifier_version`, `nact_id`, `context_identifier`, and — when a constitution
was resolved — the **reused** `ConstitutionContentAddress`). Per RFC-0004 OQ-7 (open) it
embeds **no** per-axis outcomes (signature/identity/authority/trust/per-constraint/-boundary/
-requirement). It is **represent-only**: every value is caller-supplied and construction
computes nothing — it recomputes no id, verifies no signature, resolves/inspects no
constitution, evaluates nothing, derives no determination, computes no score, and reads no
clock. Following the `RuntimeResult` precedent it *validates* (never derives) the four
RFC-0004 normative cross-field invariants: `valid` iff *valid* (§5.2/INV-4); scores present
iff `determination ∈ {valid, invalid}` and null otherwise (§6.3/INV-5, so an *unverifiable*
NAct is never scored `0`); μ = ξ = 1 for *valid* and μ < 1 or ξ < 1 for *invalid* (SC-3);
and `reasons` non-empty for any non-*valid* determination (§5.5). The determination and both
scores remain independent inputs — the checks reject RFC-forbidden combinations without
deriving one field from another. All quality gates pass (pytest 2333, ruff, black, mypy).

**Sprint 74a** implements the first prerequisite for the RFC-0004 Direct Verifier (see the
**Sprint 74 re-scope** note below): **Constitution deserialization and trusted-artifact
resolution**. It adds `Constitution.from_dict` (and component `from_dict` classmethods) — a
strict closed-schema inverse of `to_dict` that rejects unknown/malformed fields and
reconstructs *structure only*, binding no rule and evaluating nothing — and
`TrustedConstitutionResolver`, which realizes the RFC-0002 §5 resolve-constitution
observation: it looks up an NAct's `constitution_reference.hash` in
`legitimacy_context.trusted_constitutions`, deserializes the opaque artifact, **verifies
content integrity** by recomputing the content address and confirming it equals the
reference hash (OM-5/INV-5; a mismatched artifact is treated as absent), honors the version
pin (VS-1/VS-3), and returns a `ConstitutionResolution` (`RESOLVED` with the constitution,
or one of `NOT_FOUND` / `MALFORMED_ARTIFACT` / `INTEGRITY_FAILURE` / `VERSION_MISMATCH` with
a structured reason). Resolution is deterministic and closed: no network, filesystem,
registry, clock, or environment access, and it mutates nothing. This sprint also lands the
**RFC-0003 weight-domain erratum** (CTO Ruling B1): a constitution component's `weight` is
now the exact-rational `ConstitutionWeight` (`{num, den}`, reduced, non-negative) instead of
a binary `float`, so the `μ`/`ξ` scores it feeds (RFC-0004 §6.5) can be computed
deterministically as exact rationals. The change is inert with respect to the verdict
(weights never affect the three-valued outcome) but changes the JCS canonical bytes — and
therefore the content address — of every constitution that has weighted components; the
affected canonical/address fixtures were migrated accordingly. No verifier, signature
verification, authority/trust evaluation, predicate/requirement evaluation, verdict
composition, or μ/ξ computation is introduced. All quality gates pass (pytest 2379, ruff,
black, mypy).

**Does not exist yet (specified by RFCs, not implemented):** the **Verifier** itself
(Sprints 72–73 supply its input and result object models and Sprint 74a supplies
constitution resolution, but not the verifier's behavior — no D1–D7 determination
procedure, signature/identity/authority/trust verification, constitution-wide predicate/
requirement evaluation, verdict composition, or μ/ξ computation), the **LegitimacyContext
assembler/attestor** (Sprint 71 supplies the object model, not its acquisition or
attestation), **constitution-level evaluation** (composing constraint/boundary/requirement
results under a constitution's structure — the Sprint 64 Constitution object model is
representation only and evaluates nothing); and therefore no μ/ξ *computation* (Sprint 73
supplies only the result's score representation, not the scoring functions) and no allow /
deny / grant / escalate / verify / execute behaviour.
The rule-set evaluator reports **what each rule says** — a collection of
independent results — and the record merely *preserves* that; neither makes a
**constitutional decision**. There is **no key management, attestation, or trust
policy** — canonical serialization, the digest, the manifest, the canonical
manifest payload, the signature *container*, the *signer*, and the *signature
verifier* are the deterministic substrate, fingerprint, provenance description,
signature-ready bytes, typed signature data-model, callable-delegated signing
operation, and callable-delegated verification operation those layers will consume;
signer and verifier hold no key material (keys stay in the caller's callable) and
call no external service. Signature verification answers only whether a signature
matches a canonical payload — it is not attestation, not trust, and not a decision.
Composing results into a verdict, and deciding whether a *verified* signer is
authoritative, are later, separately-reviewed layers. Sprint 25 adds the
authority *representation* (`AuthorityRecord`), Sprint 26 adds its controlled
*storage* (`AuthorityRecordRegistry`), Sprint 27 adds pure *status combination*
over the RFC-0007 precedence, Sprint 28 adds deterministic *candidate query*
(`AuthorityRecordQuery` / `AuthorityRecordQueryEngine`), Sprint 29 adds the closed
*resolver input* (`AuthorityResolutionInput`), Sprint 30 adds the *resolver
output shape* (`AuthorityResolutionResult` / `AuthorityResolutionReason`),
Sprint 31 adds the first *resolver behavior* (`DirectAuthorityResolver`, direct
candidate matches only), Sprint 32 adds the pure *coverage matcher*
(`AuthorityCoverageMatcher`, RFC-0007 wildcard/global coverage semantics), and
Sprint 33 adds the *coverage-aware resolver* (`CoverageAwareAuthorityResolver`,
which consumes that matcher), Sprint 34 adds the RFC-0009 *attestation
representation* (`Attestation` and its typed parts), Sprint 35 adds its
controlled *storage* (`AttestationRegistry`), Sprint 36 adds deterministic
*candidate query* (`AttestationQuery` / `AttestationQueryEngine`), Sprint 37
adds pure *lifecycle status combination* over the RFC-0009 precedence, Sprint 38
adds the closed *validation input* (`AttestationValidationInput`), Sprint 39
adds the *validation result* shape (`AttestationValidationResult`), Sprint 40
adds the first *direct attestation validator* (`DirectAttestationValidator`, mapping
admitted input into the four axes), Sprint 41 adds the RFC-0010 *trust policy
object model* (`TrustPolicy` and its parts, descriptive only), Sprint 42 adds its
controlled *storage* (`TrustPolicyRegistry`), Sprint 43 adds deterministic
*candidate query* (`TrustPolicyQuery` / `TrustPolicyQueryEngine`), Sprint 44 adds
the closed *evaluation input* (`TrustEvaluationInput`), Sprint 45 adds the
*evaluation result* shape (`TrustEvaluationResult` / `TrustEvaluationReason`),
Sprint 46 adds pure *trust result status combination* over the RFC-0010 precedence,
Sprint 47 adds the first *direct trust policy evaluator*
(`DirectTrustPolicyEvaluator`, one policy over admitted material), Sprint 48
*unifies the trust-status vocabulary* (`TrustResultStatus` canonical across both the
trust and attestation layers; `AttestationTrustStatus` a compatibility alias),
Sprint 49 adds the RFC-0008 *constitution package object model* (`ConstitutionPackage`
and its opaque reference types, descriptive carrier only), Sprint 50 adds its
controlled *storage* (`ConstitutionPackageRegistry`, insertion-ordered, keyed by
`(package_id, package_version)`), Sprint 51 *aligns that model with RFC-0008* (CRL
rule corrected to at-least-one; §8 required fields issuer_reference/canonicalization/
boundaries/constraints added, descriptive only), Sprint 52 adds its *candidate query*
(`ConstitutionPackageQuery` / `ConstitutionPackageQueryEngine`, deterministic candidate
selection only), Sprint 53 adds its *closed validator input*
(`ConstitutionPackageValidationInput`, input contract only), and Sprint 54 adds its
*validator result shape* (`ConstitutionPackageValidationResult`, representation only), and
Sprint 55 adds the *direct package validator*
(`DirectConstitutionPackageValidator`, direct closed-input validation), Sprint 56 adds
*canonical package serialization* (`ConstitutionPackageCanonicalizer`, deterministic bytes
only), Sprint 57 adds the *package digest*
(`ConstitutionPackageDigestor`, deterministic SHA-256 fingerprint over those bytes), and
Sprint 58 adds the *package manifest* (`ConstitutionPackageManifest` /
`ConstitutionPackageManifestBuilder`, deterministic integrity-metadata description over that
digest), Sprint 59 adds *package manifest canonicalization*
(`ConstitutionPackageManifestCanonicalizer`, deterministic canonical bytes of that manifest —
the signing-ready payload), Sprint 60 adds the *package manifest signature object*
(`ConstitutionPackageManifestSignature`, the typed container for detached signature material
over that canonical manifest — data only, no cryptography), Sprint 61 adds *package manifest
signing* (`ConstitutionPackageManifestSigner`, the callable-delegated signing operation that
produces such a signature — key management stays with the caller), Sprint 62 adds *package
manifest signature verification* (`ConstitutionPackageManifestSignatureVerifier`, the
callable-delegated byte-match check that completes the RFC-0008 integrity chain — authenticity,
never trust), and Sprint 63 adds *package integrity verification*
(`ConstitutionPackageIntegrityVerifier`, the composite operation that orchestrates the chain —
recompute-and-compare digest, identity/canonicalization-policy consistency, and signature
verification — into a single three-valued `verified` / `not_verified` / `indeterminate` binding
outcome, still authenticity and never trust). With RFC-0008 complete, **Sprint 64 opens the
RFC-0003 Constitution layer** with its object model (`Constitution` + `ConstitutionConstraint` /
`ConstitutionBoundary` / `ConstitutionRequirement`, the immutable versioned framework that declares
constraints, boundaries, and requirements over a shared identifier vocabulary with opaque rules and
optional scoring weights — representation only, evaluating nothing) —
but **no package evaluation /
package reference resolution, trust anchor resolution,
negative trust anchors
/ deny lists / distrust records, multi-policy composition, lifecycle computation,
validity-window evaluation, withdrawal/supersession processing, delegation-chain
evaluation, version selection, supersession resolution, revocation/suspension lookup,
attestation canonicalization / signing / signature verification, attestor-authority
resolution, or constitutional decisioning** — those
remain specified (RFC-0007–RFC-0010, draft) and unimplemented.

---

## Next

**The 65-sprint Runtime milestone is complete.** Sprint 65 integrated and validated the
substrate built across Sprints 1–64 into a coherent, importable, tested
constitutional-computation library, and confirmed that every subsystem composes through the
public API while all deferred functionality stays deferred. The implemented representation
substrate now spans RFC-0005/RFC-0006 (evaluation + record integrity), RFC-0007 (Authority),
RFC-0009 (Attestation), RFC-0010 (Trust Policy), RFC-0008 (Constitution Package), the
RFC-0003 Constitution object model and its canonical form/content address (Sprint 66), the
RFC-0001 NAct object model (Sprint 67) with its canonical `na1:`/`ik1:` identity and
issuer-key binding (Sprint 68), the Constitution rule-to-CRL binding adapter (Sprint 69,
projecting `ConstitutionConstraint.rule` / `ConstitutionBoundary.rule` strings into typed
`CRLRule` objects, RFC-0003 / RFC-0005), single-predicate Constitution evaluation
(Sprint 70, binding then CRL-evaluating one constraint or boundary over a closed RFC-0006
input — no aggregation, no verdict), the RFC-0002 LegitimacyContext representational
substrate (Sprint 71, the immutable observed-reality object model — no evaluation, no verdict),
the RFC-0004 `VerificationInput` object model (Sprint 72, the immutable two-argument
`(nact, legitimacy_context)` verifier input — represent-only, no verification), the
RFC-0004 `VerificationResult` object model (Sprint 73, the immutable determination + μ/ξ
scores + reasons/warnings + provenance record — represent-only, computing no determination
or score), RFC-0002 trusted-Constitution resolution + content integrity (Sprint 74a,
plus `Constitution.from_dict` and the RFC-0003 `ConstitutionWeight` exact-rational erratum),
RFC-0003 §4.4 Constitution-wide verdict composition (Sprint 74b-1, the
`ConstitutionVerdictComposer` folding already-produced constraint/boundary/requirement
outcomes into a three-valued verdict under `indeterminate ► not_granted ► granted`, plus the
`ConstitutionRequirementOutcome` model — composing only, evaluating no requirement), and
RFC-0003 §3.4 / RFC-0012 requirement presence/integrity evaluation (Sprint 74b-2, the
`DirectConstitutionRequirementEvaluator` deciding *met* / *unmet* / *indeterminate* over the
domain-separated `ea1:` epistemic-artifact content address — deterministic and fail-closed,
binding no rule and computing no μ/ξ).

**Sprint 74 re-scope — ✅ COMPLETE.** The original single Sprint 74 (RFC-0004 Direct
Verifier) was **blocked** by seven prerequisite gaps found in scope verification (no NAct
signature verifier, no Constitution deserialization, no artifact content-integrity check, no
constitution-wide three-valued verdict, no requirement evaluation, a float-typed weight
domain incompatible with exact-rational μ/ξ, and no recognized alg/version sets). Per the CTO
ruling it was replaced by an ordered prerequisite sequence, **all sub-sprints now complete and
closed** (closure audit passed: 2623 tests green, ruff/black/mypy clean, no skips, no residual
address-family conflation). The RFC-0004 `DirectVerifier` renders D1–D7 with exact μ/ξ.
Four normative contradictions surfaced during the sprint were each **resolved explicitly**:
RFC-0012 `ea1:` epistemic addressing (Accepted 1.0); the `resolved_testimony`/`resolved_evidence`
`ea1:` key correction; the third `recognized_compiler_versions` set; and the SC-3 replay
narrowing. The clause-by-clause RFC-0001–RFC-0004
**[closure matrix](rfc-0001-0004-closure-matrix.md)** confirms no undisclosed normative gap.
Residual **non-blocking, out-of-sprint** items: any arc-completion release tag and the
Constitutional Rule Language surface grammar (RFC-0003 OQ-1 / RFC-0005). The sequence:
- **Sprint 74a — Constitution Deserialization and Trusted Artifact Resolution** (✅ this
  sprint; includes Ruling B1, the `ConstitutionWeight` erratum);
- **Sprint 74b — Constitution Verdict Composition and Requirement Evaluation**, split by CTO
  ruling:
  - **74b-1 — Constitution-wide verdict composition** (RFC-0003 §4.4 three-valued verdict +
    the requirement-outcome model) — ✅ done;
  - **Specification bridge — Opaque Epistemic Artifact Reference and Integrity Grammar**
    ([RFC-0012](rfc/rfc-0012-opaque-epistemic-artifact-reference-and-integrity-grammar.md),
    the RFC-0002/RFC-0003 amendment defining how testimony/evidence artifacts are
    referenced, typed, matched, hashed, and integrity-checked; resolves OQ-3's
    requirement-matching slice and rulings R-1/R-2/O-1/O-2/O-3) — ✅ **Accepted 1.0**;
  - **74b-2 — requirement presence/integrity evaluator** (RFC-0003 §4.3 / RFC-0012: the
    `DirectConstitutionRequirementEvaluator` deciding *met* / *unmet* / *indeterminate*
    over the `ea1:` content-address grammar, fail-closed) — ✅ this sprint;
- **Sprint 74c — Direct Verifier, Exact Scoring, and RFC-0001–RFC-0004 Closure** (the D1–D7
  orchestrator with a constructor-injected signature-verification callable per Ruling A1, and
  exact μ/ξ over the corrected rational weight domain; consumes requirement outcomes from a
  real 74b-2 evaluator — never manufactured or bypassed), split by CTO ruling:
  - **74c-1 — pure Direct-Verification prerequisites** (the RFC-0001 §4.3 signature preimage
    `NActSignaturePreimageDeriver`; the complete NAct→RFC-0006 projection
    `NActEvaluationInputProjector`; and the RFC-0002 §5 issuer-keyring recognizer
    `IssuerKeyringRecognizer` — all pure, deterministic, non-adjudicating: no signature
    verification, legitimacy determination, or result composition) — ✅ this sprint. Includes a
    **normative defect correction** aligning `LegitimacyContext.resolved_testimony` /
    `resolved_evidence` **key** validation with RFC-0012 (`ea1:` epistemic artifact addresses,
    not the constitution `b…` grammar; `trusted_constitutions` unchanged);
  - **74c-2 — the D1–D7 DirectVerifier orchestration, exact μ/ξ scoring, and closure** —
    ✅ this sprint. `DirectVerifier` is crypto/policy-neutral (constructor-injected
    signature callable + three recognized sets: algs, versions, **compiler versions**);
    the demand-reference ruling makes an absent identifier a determinate *invalid* and an
    ambiguous one *unverifiable*. Includes a **normative defect correction** narrowing
    RFC-0004 SC-3 so replay invalidity (orthogonal to μ/ξ) may carry μ = ξ = 1.

The RFC-0004 **Verifier** behavior — the determination procedure D1–D7 and μ/ξ
*computation* over the Sprint 72 `VerificationInput` producing the Sprint 73
`VerificationResult` — is now **implemented** (`DirectVerifier`, Sprint 74c-2), as is
**constitution-level evaluation** (composing constraint/boundary/requirement outcomes into
a three-valued verdict per RFC-0003 §4 with μ/ξ scoring, Sprint 74b). The clause-by-clause
RFC-0001–RFC-0004 **[closure matrix](rfc-0001-0004-closure-matrix.md)** is complete (no
undisclosed normative gap). Future milestones — **out of scope here** — are LegitimacyContext
assembly/attestation (RFC-0002 OQ-2) and the Constitutional Rule Language surface grammar.
The **Local Verifier is therefore no longer suspended for the direct-verification path.**
RFC-0003's
**content-addressed canonical form (OQ-7)** is now **implemented** (Sprint 66, true RFC 8785
JCS + SHA2-256-multihash multibase base32lower address, per CTO Decision A). Under CTO
Decision C1 a Constitution rule string is serialized JSON denoting a CRL rule, and Sprint 69
**binds** it to a typed `CRLRule` (parse + project + structural validate); its evaluation
semantics (§4) remain for later, separately-reviewed work — as do key management, external
reference resolution, and revocation. Each future layer stays strictly
a *representation* fixed before the layers that consume it.
