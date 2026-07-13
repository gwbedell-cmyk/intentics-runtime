# The Direct Constitution Package Validator

Sprint 55 adds the **Direct Constitution Package Validator**: the first constitution-package
validator behavior. It consumes one closed `ConstitutionPackageValidationInput` (Sprint 53)
and returns one `ConstitutionPackageValidationResult` (Sprint 54), mapping the **admitted
input material** into the result axes. It is the RFC-0008 analogue of the direct attestation
validator (Sprint 40) and the direct trust policy evaluator (Sprint 47).

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as one symbol,
`DirectConstitutionPackageValidator`, with a single `validate(input)` entry point. It is
stateless and pure over its one input.

## What it is not

It reads **no** registry (`ConstitutionPackageRegistry` / `AuthorityRecordRegistry` /
`AttestationRegistry` / `TrustPolicyRegistry`), runs **no** query
(`ConstitutionPackageQuery`), resolves **no** reference, resolves **no** authority
(`DirectAuthorityResolver` / `CoverageAwareAuthorityResolver`), validates **no** attestation
(`DirectAttestationValidator`), evaluates **no** trust policy (`DirectTrustPolicyEvaluator`),
loads or evaluates **no** CRL rule set, canonicalizes **no** package, generates **no** digest
/ manifest / signature, verifies **no** signature, reads **no** clock, evaluates **no**
package, and makes **no** decision. It adds no aggregate `package_valid` boolean and emits no
allow/deny/authorize/enforce/escalate.

## How it relates to the input and result

The validator is the function between the Sprint 53 **question** and the Sprint 54 **answer
shape**: `validate(ConstitutionPackageValidationInput) -> ConstitutionPackageValidationResult`.
It inspects only the input, the `ConstitutionPackage` inside it, the admitted result material,
and the expected fields already present — never hidden context. The input is not mutated, the
package is not mutated, and the admitted result collections are not mutated.

## How it aligns with RFC-0008

It performs the first *direct* RFC-0008 package checks — identity/issuer expectations, the
at-least-one CRL material rule, required descriptive fields, and (now permitted, as the first
validator) the RFC-0008 §32 duplicate boundary/constraint identifier rule — while keeping
every Sprint 49–54 boundary: references stay opaque and unresolved, CRL material presence is
structural (evaluation deferred), descriptive fields are carried not acted on, and each result
axis means only itself.

## Direct structural expectation checks

Each expected field is checked only when present; an absent expectation is never inferred as a
failure.

- `expected_package_id` vs `package.package_id` — mismatch → `structural_status = invalid`
  with reason `expected_package_id_mismatch` and unsatisfied token `expected_package_id`;
  match → satisfied token.
- `expected_package_version` vs `package.package_version` — same discipline.
- `expected_issuer_reference` vs `package.issuer_reference.principal_id` — the same
  stable-identifier discipline used by the package query; mismatch → invalid with reason.

## CRL material rule enforcement

- Neither `crl_rule_set` nor `crl_rule_set_reference` → `structural_status = invalid`
  (reason `crl_material_absent`, unsatisfied `crl_material_present`).
- Exactly one present → `crl_material_status = valid`.
- Both present → `crl_material_status = valid` plus a note (`crl_material_both_present`) that
  the embedded rule set is future-evaluation authoritative and the reference is
  metadata/provenance. Embedded rule sets are **not** evaluated and references are **not**
  resolved.

## Required descriptive field checks

`issuer_reference`, `canonicalization`, `boundaries`, and `constraints` are guaranteed present
by the object model; the validator records their presence as satisfied tokens
(`issuer_reference_present`, etc.) **without** canonicalizing, enforcing boundaries, or
evaluating constraints.

## Boundary/constraint duplicate identifier policy

Per the Sprint 51 CTO ruling, the first package validator may implement RFC-0008 §32. Duplicate
detection is by the stable `identifier` sub-field only: duplicate boundary identifiers →
`structural_status = invalid` (reason `duplicate_boundary_identifiers`, unsatisfied
`unique_boundary_identifiers`); duplicate constraint identifiers likewise. Boundary and
constraint *meaning* is never evaluated.

## Issuer authority material policy

If `issuer_authority_result` is admitted, its `resolved_status` (an `AuthorityStatus`) becomes
`issuer_authority_status`. If absent, `issuer_authority_status = indeterminate` with reason
`issuer_authority_not_admitted`. Authority is **never** resolved here, and an `active` issuer
authority is neither trust nor authorization.

## Authority result material policy

`authority_resolution_results` are preserved verbatim into `matched_authority_results`, and
their `resolved_status` values are distilled into `authority_statuses`. Statuses are **not**
combined (no status-combiner is applied to authority here) and missing references are **not**
resolved.

## Attestation result material policy

`attestation_validation_results` are preserved into `matched_attestation_results` and
summarised into `attestation_status`: any `invalid` → `invalid`; else any `indeterminate` →
`indeterminate`; else `valid`. If the package references attestations but none are admitted →
`indeterminate` with reason. If neither references nor results exist, the axis is **omitted**
(`None`). Attestations are **not** validated.

## Trust result material policy

`trust_evaluation_results` are preserved into `matched_trust_results` and combined into
`trust_status` using the pure RFC-0010 `combine_trust_result_statuses`
(`not_trusted > indeterminate > trusted`). If the package references trust policies but none
are admitted → `indeterminate` with reason. If neither exist, the axis is **omitted**. Trust
policy is **not** evaluated, and a `trusted` trust status is **not** authorization.

## Signature result material policy

`signature_verification_results` are preserved and mapped to `signature_status` by classifying
the already-clear admitted material only (any failure → `invalid`; else `valid`). If the
package references signatures but none are admitted → `indeterminate` with reason. If neither
exist, the axis is **omitted**. Signatures are **not** verified — a reference is not
verification.

## Canonicalization result material policy

`canonicalization_result` is preserved and mapped to `canonicalization_status` (success →
`valid`; failure → `invalid`). If absent → `indeterminate` with reason
`canonicalization_result_not_admitted`. The package is **not** canonicalized and no
digest/manifest is produced.

## CRL validation result material policy

`crl_rule_set_validation_result` is preserved verbatim. CRL material *presence* drives
`crl_material_status` (structural); CRL rule *evaluation* remains deferred — the validator
neither loads a referenced rule set nor evaluates an embedded one.

## Requirement-token policy

`satisfied_requirements`, `unsatisfied_requirements`, and `unresolved_requirements` use opaque
validator-defined string tokens (e.g. `expected_package_id`, `crl_material_present`,
`unique_boundary_identifiers`, `issuer_authority_result_present`). Present admitted material is
recorded as a satisfied token; absent material as an unresolved token; a failed check as an
unsatisfied token. No closed enum is introduced.

## Reason versus error separation

A **reason** is an honest package-validation condition — a mismatch, missing/unresolved
admitted material, a duplicate identifier, or an indeterminacy. An **error**
(`RuntimeErrorDetail`) is a malformed result or a failed validation process. A mismatch on an
otherwise structurally valid input is a **reason**, not an exception; `errors` stays empty for
a valid closed input.

## Why it does not query registries / resolve references / evaluate CRL rules / canonicalize / generate manifests-signatures / verify signatures / validate attestations / evaluate trust / resolve authority / authorize

Each is a distinct, separately-reviewed concern outside a *direct, closed-input* validator.
Registry lookup and querying are candidate-selection steps that happen before the input is
built; reference resolution, CRL evaluation, canonicalization, manifest/signature generation
and verification, attestation validation, trust evaluation, and authority resolution are
deferred subsystems whose *already-computed* outputs the validator may only be handed as
admitted material. The validator composes those admitted outputs into axes; it never performs
them, and it renders no allow/deny/authorize decision.

## How future package evaluation / canonicalization / manifest / signature modules may consume this result

A future package-evaluation, canonicalization, manifest, or signature module will take a
`ConstitutionPackageValidationResult` (and the package it pertains to) and perform its own
deferred work — running CRL rules, producing canonical bytes and a digest/manifest, verifying
signatures, or composing a constitutional decision — treating this result's per-axis outcomes
as inputs, never as a finished verdict. This validator supplies the direct, closed-input axes;
it computes none of that downstream work.
