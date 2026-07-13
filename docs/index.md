# Intentics Runtime — Documentation

Welcome to the documentation for the **Intentics Runtime**, the reference
implementation of **Constitutional Computation**.

## Current status

This project is in its **foundation** phase. The documentation in this folder
will grow alongside the implementation. At present there is no Runtime API to
document — this is intentional. See the
[project README](../README.md#status) for the reasoning behind this staged
approach.

We follow one rule strictly here: **documentation describes what exists.** No
page in this folder will describe an API that has not been implemented or
promise behaviour that has not been built. As each engineering sprint lands,
its concepts and interfaces will be documented here.

## Contents

- **[Project status — sprint & RFC tracker](status.md)** — the single source of
  truth for what has been built (Sprints 1–56) and specified (RFC-0001–0010).
- **[RFC-0001–0004 verification-arc closure matrix](rfc-0001-0004-closure-matrix.md)** —
  the clause-by-clause audit mapping every normative requirement of the direct-verification
  arc to its implementation and tests; confirms no undisclosed normative gap (Sprint 74).

Architecture:

- **[Architecture — Runtime boundary and import contract](architecture.md)** —
  where constitutional logic will live, and the rules governing how
  applications consume the Runtime.
- **[The Constitutional Object Model](object-model.md)** — the descriptive,
  typed objects that represent constitutional inputs and boundaries (Sprint 3).
- **[The Runtime Result Envelope](result-envelope.md)** — the infrastructural,
  typed container future Runtime operations will return (Sprint 4).
- **[The Constitutional Constraint Registry](constraint-registry.md)** — typed
  storage that holds and retrieves constraints without evaluating them
  (Sprint 5).
- **[The Constitutional Request Builder](request-builder.md)** — a typed builder
  that assembles requests without evaluating them (Sprint 6).
- **[Constitutional Intake Validation](intake-validation.md)** — a structural
  gate that reports whether a request is admissible, without deciding anything
  (Sprint 7).
- **[The Constitutional Evaluation Plan](evaluation-plan.md)** — a descriptive,
  ordered plan for a future evaluation that evaluates nothing (Sprint 8).
- **[The CRL Rule Object Model](crl-rule-model.md)** — a typed, descriptive
  representation of a Constitutional Rule Language rule (RFC-0005) that represents
  a rule but evaluates nothing (Sprint 9).
- **[The CRL Rule Loader](crl-rule-loader.md)** — the admission path that turns
  serialized rule data into a typed `CRLRule`, rejecting unknown fields
  (RFC-0005 §17) but evaluating nothing (Sprint 10).
- **[The CRL Rule Set](crl-rule-set.md)** — a descriptive, in-memory collection
  that stores, deduplicates, lists, and retrieves loaded `CRLRule` objects by
  `rule_id`, but evaluates nothing (Sprint 11).
- **[The Evaluation Input Projection](evaluation-input-projection.md)** — the
  RFC-0006 layer that projects an admitted request and admitted observations into
  a closed `nact` / `context` input for a future evaluator, keeping missing data
  missing and evaluating nothing (Sprint 12).
- **[The CRL Primitive Evaluator](crl-primitive-evaluator.md)** — the first actual
  CRL evaluation: evaluates a single rule's primitive predicates against the closed
  RFC-0006 input and returns granted / not_granted / indeterminate, never guessing
  and never deciding (Sprint 13).
- **[CRL Composition Evaluation](crl-composition-evaluation.md)** — extends the
  evaluator with the RFC-0005 §16 connectives `all` / `any` / `not`, composing a
  single rule's expression tree under UNKNOWN-absorbing three-valued semantics —
  still single-rule, still no decision (Sprint 14).
- **[The CRL Rule Set Evaluator](crl-rule-set-evaluator.md)** — evaluates a whole
  `CRLRuleSet` against one closed input via the single-rule evaluator, returning
  the ordered per-rule verdicts and structured errors (collect-all-errors), with
  no aggregation and no decision (Sprint 15).
- **[The Constitutional Evaluation Record](constitutional-evaluation-record.md)** —
  an immutable audit record binding references to the request, input, and rule set
  and embedding a rule-set evaluation result; it carries an operational timestamp
  while pure CRL verdicts stay timestamp-free, and exposes no aggregate or decision
  surface (Sprint 16).
- **[The Constitutional Evaluation Recorder](constitutional-evaluation-recorder.md)**
  — the controlled construction path for those records: it derives references from
  a closed input and a rule-set result, enforces trace/result integrity, and mints
  an operational id/timestamp when omitted; it constructs records only — no
  persistence, verification, interpretation, or decision (Sprint 17).
- **[Canonical Evaluation Record Serialization](canonical-evaluation-record-serialization.md)**
  — deterministic canonical JSON (UTF-8 bytes, sorted keys) for an evaluation
  record: the stable substrate future hashing/signing/verifier layers will consume.
  It is not a hash and not proof (Sprint 18).
- **[The Evaluation Record Digest](evaluation-record-digest.md)** — a deterministic
  SHA-256 fingerprint (lowercase hex) over the canonical form, recorded with its
  algorithm and canonicalization-policy id. A digest is a fingerprint only — not a
  signature, attestation, verification, or decision (Sprint 19).
- **[The Evaluation Record Manifest](evaluation-record-manifest.md)** — a portable
  description of a digest's provenance (record identity, algorithm, digest value,
  canonicalization policy, Runtime version, timestamp), built consistently from a
  digest. A manifest is a description only — not a signature, attestation,
  verification, or decision (Sprint 20).
- **[Evaluation Manifest Canonicalization](evaluation-manifest-canonicalization.md)**
  — deterministic canonical JSON (UTF-8 bytes, sorted keys) for a manifest: the
  signature-ready payload future signing/verifier layers will consume. It is not a
  signature and not proof (Sprint 21).
- **[The Evaluation Manifest Signature Object](evaluation-manifest-signature.md)** —
  a typed container for future signature material over a canonical manifest
  (identity, algorithm, value, optional signer/public-key references). It performs
  no cryptography, holds no key material, and is not signing or verification
  (Sprint 22).
- **[The Evaluation Manifest Signer](evaluation-manifest-signer.md)** — a controlled
  signing operation that canonicalizes a manifest and delegates signing to a
  caller-supplied callable (keeping all key management outside the Runtime),
  returning a signature object. It is not verification, attestation, or decisioning
  (Sprint 23).
- **[The Evaluation Manifest Signature Verifier](evaluation-manifest-signature-verifier.md)**
  — a controlled verification operation that checks a signature against a manifest's
  canonical form via a caller-supplied callable, after a structural binding
  precheck, returning a `verified` true/false result. It is not attestation, trust,
  or constitutional decisioning (Sprint 24).
- **[The Authority Record Object Model](authority-record-object-model.md)** — the
  first Phase 2 module: a typed, immutable representation of RFC-0007
  constitutional authority (a grant binding an issuer to a subject over
  scopes/purposes, within optional boundaries/jurisdiction/window, with optional
  delegation/evidence references) plus the closed `AuthorityStatus` set and a pure
  §20.3 precedence helper. Authority is a first-class concept and is not identity,
  signature, attestation, trust, or an authorization decision; status is
  *represented, not computed*. It resolves no authority, evaluates no chain, checks
  no revocation, applies no trust, and makes no decision (Sprint 25).
- **[The Authority Record Registry](authority-record-registry.md)** — a typed,
  in-memory collection that stores, deduplicates, retrieves, and lists
  `AuthorityRecord` objects keyed by the `(authority_id, authority_version)`
  identity pair (RFC-0007 §22) — the authority-layer analogue of the constraint
  registry and CRL rule set. It preserves insertion order, rejects duplicate
  identities, and is append-only. Storing authority is not resolving it: it
  evaluates no chain, checks no revocation, selects no superseding version,
  applies no trust, and makes no decision; a held `active` record is neither
  trusted nor authorized (Sprint 26).
- **[Authority Status Combination](authority-status-combination.md)** — pure
  helpers (`compare_authority_statuses`, `combine_authority_statuses`) for
  comparing and folding already-known `AuthorityStatus` values under the RFC-0007
  §20.3 precedence (`revoked ► suspended ► expired ► indeterminate ► active`),
  complementing the Sprint 25 pairwise `dominant_authority_status`. An empty
  sequence combines to `indeterminate`; unsupported input fails clearly. Combining
  status is not resolving authority: the helpers select no version, evaluate no
  chain, check no revocation, read no clock or record, apply no trust, and make no
  decision (Sprint 27).
- **[The Authority Record Query](authority-record-query.md)** — deterministic
  candidate selection: a typed `AuthorityRecordQuery` (filter criteria over
  explicit record fields, matched by literal equality/membership and AND-combined)
  and an `AuthorityRecordQueryEngine` that returns the matching records from a
  snapshotted registry/iterable in source order. An empty query returns all
  records; no match returns an empty tuple; status filtering is exact-value.
  Querying candidates is not resolving authority: it selects no version, collapses
  or supersedes nothing, evaluates no chain, checks no revocation, computes no
  status from dates, applies no trust, and makes no decision (Sprint 28).
- **[The Authority Resolution Input](authority-resolution-input.md)** — the closed,
  typed input a future authority resolver may consume: it binds the RFC-0007 §7
  authority demand (`subject_principal_id`, `required_purpose`, optional
  `required_scope`/`required_jurisdiction`/`evaluation_time`) to the explicitly
  admitted `candidate_authority_records`. It is closed by construction (no
  registry/network/filesystem/clock access, no hidden context, no inference from
  missing data) and preserves candidate records verbatim and in order — duplicates
  and versions kept, none selected or collapsed. `evaluation_time` is optional
  input data only. It answers no authority question: it resolves nothing, selects
  no version, evaluates no chain, checks no revocation, applies no precedence or
  trust, and makes no decision (Sprint 29).
- **[The Authority Resolution Result](authority-resolution-result.md)** — the typed
  output shape a future resolver will return: it echoes the demand and carries a
  `resolved_status` (an RFC-0007 state), the `matched_authority_records` the status
  was drawn from, optional `unresolved_reasons` (an `AuthorityResolutionReason` per
  §27–§28), an optional `error` (`RuntimeErrorDetail`, for a malformed attempt), and
  metadata. Shape only: `indeterminate` may carry no matches while a determinate
  status must cite at least one (a coherence invariant). It computes no status,
  applies no precedence, resolves nothing, and carries no trust status, attestation
  status, decision, allow/deny/authorize/enforce/escalate, score, or legitimacy
  field (Sprint 30).
- **[The Direct Authority Resolver](direct-authority-resolver.md)** — the first
  resolver behavior: `DirectAuthorityResolver` consumes one closed
  `AuthorityResolutionInput` and returns one `AuthorityResolutionResult` using
  *direct matches over the input's candidate records only* (literal
  subject/purpose/scope/jurisdiction matching, the Sprint 28 query semantics),
  combining matched statuses under the RFC-0007 §20.3 precedence (Sprint 27). It
  reads only the input — no registry, clock, file, network, or app state — and
  evaluates no delegation chain, checks no revocation, selects no version, applies
  no supersession or trust, and makes no decision. No direct match yields
  `indeterminate` with a structured reason; a matched `active` record is neither
  trusted nor authorized (Sprint 31).
- **[The Authority Coverage Matcher](authority-coverage-matcher.md)** — a pure
  helper implementing RFC-0007 coverage semantics: wildcard purpose `*` (§13),
  wildcard scope operations/resources `*` over an exact domain (§12), and global
  jurisdiction `jur:global` (§15), AND-combined across the demanded dimensions.
  A missing required scope/jurisdiction is vacuously covered; a missing
  authority-side value covers nothing (never guessed); malformed inputs raise the
  structured `AuthorityCoverageError`. It matches declared coverage only — it does
  not resolve authority, inspect or combine `AuthorityStatus`, select a version,
  evaluate chains, check revocation, compute expiry, or apply trust, and coverage
  is neither trust nor authorization. The Sprint 31 direct resolver is unchanged
  (Sprint 32).
- **[The Coverage-Aware Authority Resolver](coverage-aware-authority-resolver.md)**
  — a second resolver behavior: `CoverageAwareAuthorityResolver` resolves the same
  closed `AuthorityResolutionInput` but decides purpose/scope/jurisdiction
  applicability with the Sprint 32 `AuthorityCoverageMatcher` (wildcard purpose/
  scope, global jurisdiction, AND-combined), matching subject by exact principal
  id. It reads only the input, combines matched statuses under the RFC-0007 §20.3
  precedence (Sprint 27), reads status verbatim, and keeps the same
  no-match/version/matched-record policies. It evaluates no chain, checks no
  revocation, selects no version, applies no supersession or trust, and makes no
  decision; coverage is neither trust nor authorization. The Sprint 31 direct
  resolver is unchanged (Sprint 33).
- **[The Attestation Object Model](attestation-object-model.md)** — the first
  Phase 2 *attestation* module: a descriptive, typed representation of an RFC-0009
  attestation (`Attestation` and its parts — `AttestationLifecycleStatus`,
  `AttestationSubjectType`, `AttestationClaimType`, `AttestationPrincipalReference`,
  `AttestationSubjectReference`, `AttestationEvidenceReference`,
  `AttestationSignatureReference`). An attestation is a *bounded claim* an attestor
  makes about a constitutional artifact — deliberately not a signature, not
  authority, not trust, not package validity, and not a decision. Lifecycle status
  is represented, not computed; the closed v1 subject_type/claim_type vocabularies
  fail structurally on unsupported values;
  `dominant_attestation_lifecycle_status` is a pure precedence helper (Sprint 34).
- **[The Attestation Registry](attestation-registry.md)** — infrastructural storage
  only: `AttestationRegistry` (and its errors `AttestationRegistryError`,
  `DuplicateAttestationError`, `AttestationNotFoundError`) stores, deduplicates,
  retrieves, and lists `Attestation` objects keyed by the `(attestation_id,
  attestation_version)` identity pair, preserving insertion order and appending
  only. Storing an attestation is not validating it: it validates no attestation,
  verifies no signature, resolves no reference or attestor authority, applies no
  trust, and makes no decision (Sprint 35).
- **[The Attestation Query](attestation-query.md)** — deterministic candidate
  selection only: `AttestationQuery` (typed filter criteria over explicit
  attestation fields) and `AttestationQueryEngine` (returns the matching
  attestations from a snapshotted registry/iterable in source order). Filters are
  literal-equality and AND-combined; object-typed fields are matched by their
  identity sub-field (attestor by `principal_id`, subject by `reference_id`,
  signature by its opaque locator); enum filters are exact-value (no precedence). An
  empty query returns all; no match returns an empty tuple. Querying candidates is
  not validating attestations — it verifies no signature, resolves no reference or
  attestor authority, infers no claim meaning, computes no lifecycle status, and
  applies no trust (Sprint 36).
- **[Attestation Lifecycle Status Combination](attestation-lifecycle-combination.md)**
  — pure RFC-0009 lifecycle-precedence helpers
  (`combine_attestation_lifecycle_statuses`,
  `compare_attestation_lifecycle_statuses`) over the order `withdrawn > superseded >
  expired > indeterminate > active`, complementing the Sprint 34 pairwise
  `dominant_attestation_lifecycle_status`. They combine *already-known* status
  values only (empty sequence → `indeterminate`); they compute no status, evaluate
  no validity window, process no withdrawal/supersession claim, verify no signature,
  resolve no authority, and apply no trust — a combined `active` is neither trusted
  nor authoritative, and `withdrawn` is not authority revocation (Sprint 37).
- **[The Attestation Validation Input](attestation-validation-input.md)** — the
  closed, typed input a future attestation validator will consume:
  `AttestationValidationInput` binds the attestation under review to what it is
  checked against (declared purpose/jurisdiction, optional subject/expected-type
  expectations) plus admitted supporting material (optional supporting attestations,
  already-computed `attestor_authority_result` / `signature_verification_result`,
  and an optional `reference_time`). It is closed by construction (no
  registry/network/filesystem/clock/hidden context) and preserves the attestation
  and supporting attestations verbatim. It answers no validation question — it
  computes no lifecycle status, verifies no signature, resolves no authority, and
  applies no trust (Sprint 38).
- **[The Attestation Validation Result](attestation-validation-result.md)** — the
  typed output shape a future attestation validator returns
  (`AttestationValidationResult`, its `AttestationValidationReason`, and the axis
  enum `AttestationStructuralStatus`). It carries the
  four RFC-0009 judgment axes as separate status values — structural, lifecycle
  (Sprint 34), attestor-authority (existing `AuthorityStatus`, verbatim), and trust
  (the canonical `TrustResultStatus` since Sprint 48) — plus optional signature evidence,
  reasons, and errors. It is representation only: it computes no status, never
  collapses the axes into a decision or an aggregate boolean, keeps reasons separate
  from errors, and never treats valid/active/trusted as authorization (Sprint 39).
- **[The Direct Attestation Validator](direct-attestation-validator.md)** — the
  first validator behavior: `DirectAttestationValidator` consumes one closed
  `AttestationValidationInput` and returns one `AttestationValidationResult`, mapping
  *admitted input material only* into the four RFC-0009 axes — structural (valid
  unless an admitted expectation mismatches), lifecycle (mirrored verbatim from the
  attestation, never computed), attestor-authority (the distilled status of an
  admitted `attestor_authority_result`, else indeterminate), and trust (always
  indeterminate this sprint). It reads only the input — no registry, query, authority
  resolver, clock, signature verification, package evaluation, or trust policy —
  carries a present signature result verbatim, keeps mismatches as reasons (not
  errors), and reaches no decision (Sprint 40).
- **[The Trust Policy Object Model](trust-policy-object-model.md)** — the descriptive
  RFC-0010 trust layer: `TrustPolicy` (identity `policy_id` + `policy_version`) with
  three optional constraint families — closed accepted filters (`accepted_*`),
  positive trust grants (`trusted_*` / `trust_anchors`), and required material (a
  `TrustPolicyRequirementSet`) — plus `TrustAnchorReference` and the represented-only
  `TrustResultStatus` (`trusted` / `not_trusted` / `indeterminate`). It models policy
  only: it evaluates nothing, applies no precedence, and treats no policy as trust;
  `None` (unconstrained) is preserved distinct from an empty tuple, and negative
  anchors / deny lists / composition are deferred (Sprint 41).
- **[The Trust Policy Registry](trust-policy-registry.md)** — infrastructural storage
  for `TrustPolicy` objects: an insertion-ordered, append-only `TrustPolicyRegistry`
  keyed by `(policy_id, policy_version)` that adds, deduplicates
  (`DuplicateTrustPolicyError`), retrieves (`TrustPolicyNotFoundError` when absent),
  lists, and existence-checks policies. Storing a policy is not evaluating it: it
  computes no trust, applies no precedence, resolves no anchor/grant/reference, and
  treats no policy or grant presence as trust (Sprint 42).
- **[The Trust Policy Query](trust-policy-query.md)** — deterministic candidate
  selection over `TrustPolicy` objects: `TrustPolicyQuery` / `TrustPolicyQueryEngine`
  filter by explicit fields — scalar equality (`policy_id` / `policy_version` /
  `declared_purpose` / `declared_jurisdiction`), literal membership of a value in the
  policy's collection (`accepted_*` / `trusted_*` / `trust_anchor`), and
  requirement-flag equality — combined with AND, in source order (empty query → all,
  no match → empty tuple). Querying candidates is not evaluating trust: no precedence,
  no anchor/grant resolution, no accepted-filter gating, no required-material rules,
  no composition, no trust result (Sprint 43).
- **[The Trust Evaluation Input](trust-evaluation-input.md)** — the closed, typed input
  a future trust evaluator will consume: `TrustEvaluationInput` binds a `TrustPolicy`
  to an `AttestationValidationResult` under a declared purpose, plus optional
  supporting material (attestation, subject/claim type, opaque issuer/attestor/authority
  references, opaque `trust_anchor_references`, a pre-computed signature result,
  `reference_time`, and supporting validation results). It is closed — no
  registry/query/resolver/network/filesystem/clock/hidden context — and preserves the
  policy, result, supporting results, and anchor references verbatim (duplicates kept)
  without evaluating, reinterpreting, resolving, or mutating any of them; it produces
  no trust result (Sprint 44).
- **[The Trust Evaluation Result](trust-evaluation-result.md)** — the typed output
  shape a future trust evaluator will return: `TrustEvaluationResult` /
  `TrustEvaluationReason` carry one RFC-0010 `TrustResultStatus` (`trusted` /
  `not_trusted` / `indeterminate`) for one policy applied to one attestation judgment,
  plus the *considered* evidence (matched filters/grants, satisfied/unsatisfied/
  unresolved requirements, considered trust anchors) and reasons kept separate from
  errors. Representation only: it computes no status, applies no precedence, resolves
  no anchor, combines no results, and is not authorization — trusted is not
  authorization, a matched grant is not authorization, a considered anchor is neither
  trust nor authorization (Sprint 45).
- **[Trust Result Status Combination](trust-result-status-combination.md)** — pure
  RFC-0010 precedence helpers (`compare_trust_result_statuses`,
  `dominant_trust_result_status`, `combine_trust_result_statuses`) over already-known
  `TrustResultStatus` values: `not_trusted ► indeterminate ► trusted` (empty sequence
  → `indeterminate`). Combining statuses is not evaluating trust — the helpers inspect
  no policy/input/result/anchor/registry/clock, and return a status that is neither
  authorization (`trusted`) nor an enforcement decision (`not_trusted`) (Sprint 46).
- **[The Direct Trust Policy Evaluator](direct-trust-policy-evaluator.md)** — the first
  trust evaluator behavior: `DirectTrustPolicyEvaluator` consumes one closed
  `TrustEvaluationInput` and returns one `TrustEvaluationResult`, mapping *admitted
  input material only* into an RFC-0010 `TrustResultStatus` — accepted filters as
  closed gates, positive grants as required trust evidence (absence → `indeterminate`,
  never `not_trusted`), and required material against admitted material only —
  reconciled via `combine_trust_result_statuses`. It reads only the input (no
  registry/query/resolver/clock/anchor-resolution/verification/composition), records
  opaque evidence tokens and considered anchors, keeps mismatches as reasons, and
  produces no authorization (Sprint 47).
- **[Trust Status Vocabulary Unification](trust-status-unification.md)** — makes
  `TrustResultStatus` the **single canonical** RFC-0010 trust-status vocabulary
  (`trusted` / `not_trusted` / `indeterminate`) across the Runtime, used by both the
  trust layer and the attestation layer (`AttestationValidationResult.trust_status`,
  `DirectAttestationValidator`). It resolves the deliberate Sprint 39 duplication:
  `TrustResultStatus` is extracted to a foundational module and the Sprint 39
  `AttestationTrustStatus` is retained only as a compatibility alias to it — not a
  second independent enum. Representation only: it changes the type used to name trust
  outcomes, never what is trusted, not_trusted, or indeterminate (Sprint 48).
- **[The Constitution Package Object Model](constitution-package-object-model.md)** — the
  RFC-0008 *descriptive carrier* of constitutional material: `ConstitutionPackage` plus
  five opaque reference types (issuer / authority / attestation / trust-policy / signature).
  A typed, structurally validated package with identity (`package_id` + `package_version`,
  exact-match — no silent substitution), a required declared purpose and optional
  free-form jurisdiction, a required opaque issuer reference, a required canonicalization
  policy id (descriptive), required-but-may-be-empty boundaries and constraints (the RFC-0003
  object-model types, carried explicitly), opaque references to authority/attestation/
  trust-policy material, at least one CRL material source (an embedded `crl_rule_set` and/or
  an opaque `crl_rule_set_reference`; both may coexist, embedded authoritative), detached
  signature references, and metadata. It models data only: it resolves no reference, evaluates
  no rule set, validates no authority/attestation, evaluates no trust policy, verifies no
  signature, canonicalizes nothing, enforces no boundaries, and evaluates no constraints.
  Package existence is not validity; a structurally valid package is not trusted,
  authoritative, or authorized (Sprint 49; RFC-0008-aligned in Sprint 51: CRL rule corrected
  to at-least-one, and the §8 required fields issuer_reference/canonicalization/boundaries/
  constraints added).
- **[The Constitution Package Registry](constitution-package-registry.md)** — *infrastructural
  storage only* for RFC-0008 packages: `ConstitutionPackageRegistry` (and its errors
  `ConstitutionPackageRegistryError` / `DuplicateConstitutionPackageError` /
  `ConstitutionPackageNotFoundError`). An insertion-ordered, append-only collection keyed by
  the `(package_id, package_version)` identity that holds, deduplicates, retrieves, and lists
  `ConstitutionPackage` objects. Storing a package is not evaluating it: the registry
  evaluates no package, loads/evaluates no CRL rule set, resolves no reference, validates no
  authority/attestation, evaluates no trust policy, verifies no signature, and creates no
  digest/manifest/signature. Identity is exact-match (no silent substitution); duplicates and
  missing lookups fail clearly. Package existence is not validity; a stored package is not
  trusted, authoritative, or authorized (Sprint 50).
- **[The Constitution Package Query](constitution-package-query.md)** — *deterministic
  candidate selection only* for RFC-0008 packages: `ConstitutionPackageQuery` (typed,
  all-optional filter criteria) and `ConstitutionPackageQueryEngine` (snapshots a
  `ConstitutionPackageRegistry` or any iterable of `ConstitutionPackage` and returns the
  matching packages in source order). Filters match explicit fields — scalar equality
  (`package_id` / `package_version` / `declared_purpose` / `declared_jurisdiction` /
  `canonicalization` / the package's own `crl_rule_set_reference`), issuer identity
  (`issuer_reference` vs the issuer's `principal_id`), literal membership of a singular value
  against a collection item's stable identifier (authority / attestation / trust-policy /
  signature references, and boundary / constraint identifiers), and CRL-material presence
  (`has_embedded_crl_rule_set` / `has_crl_rule_set_reference`) — combined with AND, preserving
  source order (empty query → all, no match → empty tuple). Querying candidates is not
  validating packages: it resolves no reference, loads/evaluates no CRL material,
  canonicalizes nothing, verifies no signature, applies no trust policy, validates no
  attestation, and infers no package validity, trust, authority, or authorization. A returned
  package is a candidate only (Sprint 52).
- **[The Constitution Package Validation Input](constitution-package-validation-input.md)** —
  the *closed, typed input* a future package validator will consume:
  `ConstitutionPackageValidationInput`. A frozen, structurally validated dataclass binding a
  `ConstitutionPackage` to a declared purpose, plus optional expected identity/issuer fields
  and optional already-computed supporting material (issuer-authority / authority-resolution /
  attestation-validation / trust-evaluation results, and opaque `RuntimeResult`
  signature-verification / canonicalization / CRL-rule-set-validation outcomes). It preserves
  every value verbatim and in order (duplicates kept) and is *input, not answer*: it validates
  no package, checks no expected-field consistency, enforces no boundary/constraint identifier
  uniqueness, evaluates no boundary/constraint, resolves no reference, loads/evaluates no CRL
  rule set, canonicalizes nothing, verifies no signature, validates no attestation, evaluates
  no trust policy, resolves no authority, reads no registry/query/resolver/clock/network/
  filesystem/ambient context, and makes no decision (Sprint 53).
- **[The Constitution Package Validation Result](constitution-package-validation-result.md)**
  — the typed *output shape* a future package validator will return:
  `ConstitutionPackageValidationResult` plus `ConstitutionPackageValidationStatus`
  (`valid`/`invalid`/`indeterminate`) and `ConstitutionPackageValidationReason`. It records a
  package-validation outcome across **separate axes** — structural (required),
  issuer-authority and authority (`AuthorityStatus`), attestation/signature/canonicalization/
  crl-material/boundary/constraint (`ConstitutionPackageValidationStatus`), and trust
  (`TrustResultStatus`) — plus matched supporting result material (authority/attestation/
  trust/signature-verification/canonicalization/CRL, carried verbatim), opaque
  requirement-disposition tokens, and separated reasons vs errors. It is representation only:
  it computes no axis, resolves no reference, evaluates no CRL rule, canonicalizes nothing,
  verifies no signature, validates no attestation, evaluates no trust, resolves no authority,
  enforces/evaluates no boundary/constraint, adds no aggregate `package_valid` boolean, and
  makes no decision — each axis means only itself (valid structure is not trust/authority,
  trusted is not authorization, signature status is not trust). It does not implement the
  validator (Sprint 54).
- **[The Direct Constitution Package Validator](direct-constitution-package-validator.md)** —
  the first package validator behavior: `DirectConstitutionPackageValidator`, which consumes
  one closed `ConstitutionPackageValidationInput` and returns one
  `ConstitutionPackageValidationResult`, mapping admitted input material into the result axes.
  It performs direct structural expectation checks (`expected_package_id` /
  `expected_package_version` / `expected_issuer_reference`), enforces the RFC-0008
  at-least-one CRL material rule, checks the required descriptive fields, and detects duplicate
  boundary/constraint identifiers (RFC-0008 §32) — distilling/preserving admitted authority /
  attestation / trust / signature / canonicalization / CRL result material into the axes
  (combining trust statuses only via the pure RFC-0010 combiner). It is direct and closed: it
  reads no registry, runs no query, resolves no reference, resolves no authority, validates no
  attestation, evaluates no trust policy, loads/evaluates no CRL rule set, canonicalizes
  nothing, verifies no signature, reads no clock, evaluates no package, adds no aggregate
  `package_valid` boolean, and makes no allow/deny/authorize decision (Sprint 55).
- **[Canonical Constitution Package Serialization](canonical-constitution-package-serialization.md)**
  — the deterministic canonical substrate for RFC-0008 packages:
  `ConstitutionPackageCanonicalizer` (and `ConstitutionPackageCanonicalizationError`). It
  re-encodes a `ConstitutionPackage` into stable UTF-8 canonical-JSON bytes from the package's
  own `to_dict` under the Phase 1 `intentics-canonical-json/1` policy (recursively sorted
  object keys, compact separators, `ensure_ascii=False`, no NaN/Infinity, preserved declared
  array order), beginning the same integrity chain Phase 1 established (object → canonical
  serialization → digest → manifest → signature → verification). Both CRL material sources
  serialize when both are present; absent optionals are explicit nulls; empty collections are
  deterministic. Canonicalization is not proof and not validation: it computes no digest,
  creates no manifest, signs nothing, verifies no signature, evaluates no package,
  evaluates/loads no CRL rule set, resolves no reference (references stay opaque, signature
  references stay detached), evaluates no boundary/constraint, and mutates nothing (Sprint 56).
- **[The Constitution Package Digest](constitution-package-digest.md)** — a deterministic
  SHA-256 fingerprint over a package's Sprint 56 canonical bytes: `ConstitutionPackageDigestor`,
  `ConstitutionPackageDigest`, `ConstitutionPackageDigestError`. The result records the package
  revision identity (`package_id` + `package_version` — the RFC-0008 §10 digesting unit), the
  fixed algorithm (`sha-256`), the lowercase-hex value, and the canonicalization-policy id it was
  computed against — the RFC-0008 §21 digest step of the same integrity chain and the analogue of
  the Sprint 19 evaluation-record digest. A digest is a fingerprint only: not a signature, manifest,
  attestation, trust, authority, verifier result, package validity, or any decision/aggregate
  surface. The digestor resolves no reference, evaluates/loads no CRL rule set, validates no
  authority or attestation, evaluates no trust policy, verifies no signature, reads no clock, and
  mutates nothing (Sprint 57).
- **[The Constitution Package Manifest](constitution-package-manifest.md)** — the RFC-0008 §20
  integrity-metadata description of one versioned package: `ConstitutionPackageManifest`,
  `ConstitutionPackageManifestBuilder`, `ConstitutionPackageManifestError`. It records which
  package revision (`package_id` + `package_version`, RFC-0008 §10) was digested, with which
  algorithm and digest value, under which canonicalization policy — carrying its own `manifest_id`
  handle and none of the package's contents. Per RFC-0008 OQ-6 it reuses the Phase 1 manifest
  *pattern* as a package-specific object (not literal `EvaluationRecordManifest` reuse), with three
  RFC-justified deviations: it names a package revision (not a record/trace id), it is clock-free
  and runtime-version-free (RFC-0008 §35/§36 embed no clock; the manifest stays deterministic and
  reconstructable from the digest), and it enforces a supported digest algorithm (the Sprint 57
  fixed `sha-256`). The builder derives identity/algorithm/value/canonicalization from a
  `ConstitutionPackageDigest` (consistent by construction) and reconciles any caller-asserted
  identity field, failing clearly on a mismatch or non-digest input; the frozen value object
  validates its own fields. A manifest is a description only: not proof, signature, attestation,
  trust, authority, package validity, or verification — it resolves no reference, canonicalizes
  nothing, evaluates/loads no CRL rule set, verifies no signature, reads no clock, and mutates
  nothing (Sprint 58).
- **[Constitution Package Manifest Canonicalization](constitution-package-manifest-canonicalization.md)**
  — the deterministic canonical form of a `ConstitutionPackageManifest`:
  `ConstitutionPackageManifestCanonicalizer` (and
  `ConstitutionPackageManifestCanonicalizationError`). It re-encodes the manifest into stable
  UTF-8 canonical-JSON bytes from the manifest's own `to_dict` under the Phase 1
  `intentics-canonical-json/1` policy (recursively sorted keys, compact separators,
  `ensure_ascii=False`, no NaN/Infinity, preserved array order), producing the stable payload a
  future package signer/verifier will sign and check — the manifest-canonicalization step of the
  RFC-0008 integrity chain and the analogue of the Sprint 21 evaluation-manifest canonicalizer. It
  reuses the established canonical-JSON policy rather than a second format; the manifest's own
  `canonicalization` field (the policy the package *digest* was computed against) is preserved
  verbatim, never re-derived. Malformed input fails clearly (`invalid_manifest`); unserializable
  content fails clearly (`unserializable_manifest`) without leaking a raw serializer exception.
  Canonicalization is not proof, signature, attestation, trust, authority, or verification: it
  recomputes no digest, resolves no reference, evaluates/loads no CRL rule set, signs/verifies
  nothing, reads no clock, and mutates nothing (Sprint 59).
- **[The Constitution Package Manifest Signature Object](constitution-package-manifest-signature.md)**
  — the RFC-0008 §22 immutable container for a detached cryptographic signature over a canonical
  `ConstitutionPackageManifest`: `ConstitutionPackageManifestSignature`. It records the signed
  package revision (`package_id` + `package_version`, §10), the `manifest_id` signed, the
  canonicalization policy of the signed payload, the signature `algorithm` and `value`, and
  optional `signer` / `public_key_reference`. Per RFC-0008 §22 (which defers signature
  payload/algorithm to a later RFC), `algorithm` and `value` are opaque non-empty strings — no
  closed algorithm vocabulary, no encoding enforcement. Following the package pattern it names a
  package revision (not a record/trace id) and is clock-free. It performs NO cryptography, holds NO
  key material (`signer` / `public_key_reference` are opaque references, never keys), and a
  well-formed object is not a claim that the signature is valid — no verification/trust/authority
  result, certificate/trust chain, or decision surface. Signing and verification are later sprints
  (Sprint 60).
- **[Constitution Package Manifest Signing](constitution-package-manifest-signing.md)** — the
  RFC-0008 §22 signing operation: `ConstitutionPackageManifestSigner` (and
  `ConstitutionPackageManifestSigningError`). It canonicalizes a `ConstitutionPackageManifest` via
  the reused Sprint 59 canonicalizer, passes those canonical bytes to a caller-supplied
  `signing_function` (`Callable[[bytes], str]`; the private key stays entirely with the caller),
  and returns a `ConstitutionPackageManifestSignature` bound to the manifest identity — the
  analogue of the Sprint 23 evaluation-manifest signer. It is deterministic and clock-free
  (caller-supplied `signature_id`, no `uuid`, no clock); `algorithm` is an opaque label (no
  vocabulary, per RFC-0008 §22 / the Sprint 60 ruling). It holds NO key material and adds no crypto
  dependency. Failures are structured (`invalid_manifest`, `missing_signing_function`,
  `canonicalization_failed`, `signing_failed` — reporting only the exception type, never a raw
  message, `invalid_signature_value`, `invalid_signature_fields`); malformed signer output is never
  repaired. Signing is not verification, trust, authority, or a decision: it verifies nothing,
  resolves no key/certificate/identity, evaluates no issuer authority, and mutates nothing
  (Sprint 61).
- **[Constitution Package Manifest Signature Verification](constitution-package-manifest-verification.md)**
  — the RFC-0008 §22 verification operation that **completes the integrity chain**:
  `ConstitutionPackageManifestSignatureVerifier`, `ConstitutionPackageManifestSignatureVerificationResult`,
  `ConstitutionPackageManifestVerificationError`. It canonicalizes a `ConstitutionPackageManifest`
  via the reused Sprint 59 canonicalizer and asks a caller-supplied `verification_function`
  (`Callable[[bytes, signature], bool]`; keys stay with the caller) whether a
  `ConstitutionPackageManifestSignature` matches those canonical bytes — the analogue of the
  Sprint 24 evaluation-manifest verifier. It establishes exactly one fact (the signature matches
  the canonical bytes); a correctly signed package may still be completely untrusted. API misuse
  raises (`invalid_manifest` / `invalid_signature` / `missing_verification_function`); every
  actual attempt returns a result — a binding precheck (`package_id` / `package_version` /
  `manifest_id` / `canonicalization`) yields `binding_mismatch` before the callable, then
  `canonicalization_failed`, `verification_failed` (only the exception type, no raw message),
  `invalid_verification_result`, a clean `False` (no error), or `True`. It is not trust,
  authority, certificate/CRL validation, package validity, or a decision — it holds no key,
  resolves no reference, loads no package, and mutates neither the manifest nor the signature
  (Sprint 62).
- **[Constitution Package Integrity Verification](constitution-package-integrity-verification.md)**
  — the RFC-0008 §21–§22 **composite** operation that *orchestrates* the whole chain into a single
  binding check: `ConstitutionPackageIntegrityVerifier`, `ConstitutionPackageIntegrityVerificationResult`,
  `ConstitutionPackageIntegrityStatus`, `ConstitutionPackageIntegrityVerificationError`. It
  recomputes the package digest with the Sprint 57 digestor and compares it against the manifest's
  recorded metadata, checks versioned-identity (`package_id` / `package_version` / `manifest_id`)
  and canonicalization-policy consistency across the package/manifest/signature, and verifies the
  detached signature via the reused Sprint 62 verifier under a caller-supplied
  `verification_function` — introducing no new serialization, digest, canonicalization, signing, or
  cryptographic path. It reports a **three-valued** status: `verified`, `not_verified` (a
  determinate break — `identity_mismatch` / `digest_mismatch` / `canonicalization_policy_mismatch` /
  `signature_not_verified`), or `indeterminate` (the binding could not be determined —
  `digest_calculation_failed` / `signature_verification_failed` / `integrity_verification_failed`).
  API misuse raises (`invalid_package` / `invalid_manifest` / `invalid_signature` /
  `invalid_verifier`); every attempt returns a result (only an exception type is ever reported, no
  raw message). Integrity is authenticity of **binding**, never trust or authority — a fully intact
  package may still be completely untrusted; the verifier holds no key, resolves no reference, reads
  no registry or clock, and mutates nothing (Sprint 63).
- **[The Constitution Object Model](constitution-object-model.md)** — the RFC-0003
  Constitution layer's first module: `Constitution`, `ConstitutionConstraint`,
  `ConstitutionBoundary`, `ConstitutionRequirement`. An immutable, versioned normative
  framework that binds evaluation meaning to a shared identifier vocabulary. A `Constitution`
  names an identity (`identifier` + `version`, matched exactly per VS-1/VS-3 — no silent
  substitution; see `.identity`) and declares `constraints` (positive requirements — "must
  hold"), `boundaries` (limits on the scope of authority — "may not exceed"), and
  `requirements` (required testimony/evidence types), plus optional non-normative `metadata`.
  Each constraint/boundary carries an **opaque** `rule` (the evaluable predicate in the
  constitutional language's concrete syntax, which RFC-0003 defers, OQ-1 — carried verbatim,
  never parsed or evaluated), and every component MAY carry an optional non-negative `weight`
  (default `1.0`) used only by a future verifier's μ/ξ scoring and never affecting the verdict
  (OQ-9). Boundaries are constructs distinct from constraints (OQ-8) and group none — unlike
  the legacy descriptive `ConstitutionalBoundary`. Representation only (RFC-0003 §2.4/§7/INV-7):
  it evaluates nothing, renders no verdict/determination/score, holds no state, and enforces no
  identifier uniqueness (INV-6, deferred to a later validation layer — duplicates are carried,
  not rejected) (Sprint 64).

Specifications (RFC):

- **[RFC-0001: NAct Constitutional Specification](rfc/rfc-0001-nact.md)** — the
  normative definition of an NAct. **Accepted (v1.0).** This is a specification,
  not an implementation; no NAct code exists yet.
- **[RFC-0002: LegitimacyContext Specification](rfc/rfc-0002-legitimacy-context.md)**
  — the normative definition of the observable constitutional reality supplied to
  a verifier: the second input to verification. **Accepted (v1.0).**
  Specification only; no code exists yet.
- **[RFC-0003: Constitution Specification](rfc/rfc-0003-constitution.md)** — the
  normative framework an NAct demands authority under: the constitutional
  language's abstract syntax and closed-world evaluation semantics (constraints,
  boundaries, requirements → granted / not-granted / indeterminate). **Accepted
  (v1.2).** Specification only; no code exists yet.
- **[RFC-0004: Verifier and VerificationResult Specification](rfc/rfc-0004-verifier.md)**
  — the pure function that adjudicates an NAct against a LegitimacyContext: the
  ordered determination procedure (valid / invalid / expired / revoked / tampered
  / unverifiable) and the immutable VerificationResult, with the legitimacy (μ)
  and coherence (ξ) scores defined as exact structural proportions (v1.1).
  **Accepted (v1.1).** Specification only; no code exists yet.
- **[RFC-0005: Constitutional Rule Language (CRL)](rfc/rfc-0005-constitutional-rule-language.md)**
  — the minimal, deterministic, non-probabilistic language in which a
  constitution's rules are written: value types, a small operator set, three-valued
  semantics with indeterminate absorbing (granted / not_granted / indeterminate),
  and the totality/determinism/purity/monotonicity contract. Resolves RFC-0003
  OQ-1. **Accepted (v1.1).** Specification only; no code exists yet.
- **[RFC-0006: Constitutional Evaluation Input Schema](rfc/rfc-0006-evaluation-input-schema.md)**
  — the concrete, closed input a CRL rule reads: the `nact` and `context`
  namespaces, field paths and value types, the exclusion of the verifier's
  integrity/replay/trust machinery, and missing-vs-out-of-schema resolution.
  Resolves RFC-0003 OQ-2. **Accepted (v1.0).** Specification only; no code exists
  yet.
- **[RFC-0007: Constitutional Authority Model](rfc/rfc-0007-authority-model.md)** —
  opens the Phase 2 Authority + Attestation Layer: defines *authority* as a
  first-class Runtime concept, distinct from identity, signature, attestation,
  trust, and the eventual authorization decision. Fixes the authority record
  (issuer→subject grant), scopes/purposes/boundaries/jurisdiction, delegation and
  chains, expiry and revocation, the minimal status set
  (`active`/`expired`/`revoked`/`suspended`/`indeterminate`) with precedence
  `revoked ► suspended ► expired ► indeterminate ► active`, and never-guess
  missing/conflicting-authority semantics. **Draft (v0.2).** Specification only; no
  code exists yet. Revocation-discovery policy deferred to RFC-0011.
- **[RFC-0008: Constitution Package Model](rfc/rfc-0008-constitution-package-model.md)** —
  defines the portable, versioned, inspectable **constitution package** that carries
  constitutional materials (embedded or opaquely-referenced CRL rule set,
  constraints, boundaries, declared purpose/jurisdiction, issuer/authority
  references). A package is a carrier, not proof: it is not a decision, attestation,
  signature, authority, trust, or legitimacy. Two-regime failure model — malformed
  structure fails clearly; missing/unvalidated authority is authority-indeterminate.
  v1 requires embedded CRL rule sets for evaluation-capable packages; rule-set
  references are metadata-only and never resolved by the core (no
  network/filesystem/registry/database/external/ambient retrieval). **Draft (v0.3).**
  Specification only; no code exists yet. Signed payload/canonicalization and a
  package-specific manifest deferred to later RFCs.
- **[RFC-0009: Attestation Model](rfc/rfc-0009-attestation-model.md)** — defines the
  **attestation**: a bounded claim about a constitutional artifact made by an
  attestor (identity, attestor/attestor-authority references, typed subject, typed
  claim, scope, purpose, jurisdiction, validity window, opaque references). An
  attestation is not a signature, authority, trust, package, evaluation result, or
  decision, and no claim is self-executing. Four orthogonal status axes (structural
  validity as a gate, lifecycle, attestor-authority, trust) and a three-regime
  failure model — structural invalidity fails clearly here; authority and trust
  indeterminacy are deferred. Closed v1 subject/claim vocabularies (reject-unknown);
  detached/referenced signatures; references opaque with no core resolution. **Draft
  (v0.2).** Specification only; no code exists yet. Signed
  payload/canonicalization/manifest and revocation semantics deferred to later RFCs.
- **[RFC-0010: Trust Policy Model](rfc/rfc-0010-trust-policy-model.md)** — defines the
  **trust policy**: an explicit, versioned, scoped, purpose-bound configuration of what
  a **trust context** accepts (trust anchors, trusted issuers/attestors/authority
  references, accepted purposes/jurisdictions/subject-types/claim-types/scopes, and
  required signature/authority/attestation conditions). Trust is not inherent: nothing
  is trusted by default, and trust is none of identity, signature verification,
  authority, attestation, package validity, CRL evaluation, or constitutional
  decisioning. Trust status is `trusted` / `not_trusted` / `indeterminate` with
  precedence `not_trusted ► indeterminate ► trusted`. Filter-vs-grant asymmetry: a
  present value outside a **closed accepted filter** is `not_trusted`, while **absence
  of a positive trust grant** is `indeterminate` (v1 defines no negative anchors/deny
  lists). Four-regime failure model; references opaque with no core resolution. **Draft
  (v0.2).** Specification only; no code exists yet. Trust evaluator, signed
  payload/canonicalization, and multi-policy composition deferred to later RFCs.

For now, the remaining authoritative documents live at the repository root:

- **[README](../README.md)** — project overview, goals, philosophy and roadmap.
- **[CONTRIBUTING](../CONTRIBUTING.md)** — how to set up a development
  environment and the quality bar for contributions.
- **[CODE_OF_CONDUCT](../CODE_OF_CONDUCT.md)** — community expectations.
- **[CHANGELOG](../CHANGELOG.md)** — notable changes over time.

## Planned documentation

As the project develops, this folder is expected to hold:

- A conceptual introduction to Constitutional Computation.
- Architecture and design notes for the core model.
- Reference documentation for the Runtime and its verification tooling.
- Worked examples and tutorials.

These will be added as the corresponding functionality is implemented.
