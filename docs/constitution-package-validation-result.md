# The Constitution Package Validation Result

Sprint 54 adds the **Constitution Package Validation Result**: the typed output shape a
*future* constitution-package validator will return. It is the RFC-0008 analogue of the
attestation validation result (Sprint 39) and the trust evaluation result (Sprint 45).
It carries a package-validation outcome across **separate axes** — and **computes
nothing**. This sprint does **not** implement the validator itself.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as three symbols:

- **`ConstitutionPackageValidationResult`** — a frozen, structurally validated dataclass
  echoing the validation and package identity, each status axis, matched supporting
  result material, requirement disposition tokens, reasons, errors, and metadata, with
  `to_dict()`.
- **`ConstitutionPackageValidationStatus`** — the minimal package-scoped status enum
  (`valid` / `invalid` / `indeterminate`), representation only.
- **`ConstitutionPackageValidationReason`** — a structured `code` / `message` / `details`
  reason.

## What it is not

It is **not** the package validator. It validates no package, computes no status axis from
package fields or supporting material, resolves no reference, loads/evaluates no CRL rule
set, canonicalizes nothing, generates no digest / manifest / signature, verifies no
signature, validates no attestation, evaluates no trust policy, resolves no authority,
enforces/evaluates no boundary or constraint, enforces no identifier uniqueness, and makes
no decision. It may *represent* an outcome a future validator produced; it never derives
one. There is deliberately **no** aggregate `package_valid` boolean.

## How it relates to `ConstitutionPackageValidationInput`

Sprint 53 sealed the package-validation *question* (the closed input); this result is the
*answer shape* a future validator will return when handed that input. The input carries a
`ConstitutionPackage` and admitted material; the result carries the per-axis outcomes and
the *matched* subset of that material a validator considered. Neither performs validation —
Sprint 53 is closed input, Sprint 54 is result representation, and the validator that
turns one into the other is a later, separately-reviewed sprint.

## How it aligns with RFC-0008

RFC-0008 separates a package's many concerns — structure, issuer authority, referenced
authority, attestation evidence, trust, signatures, canonicalization, CRL material,
boundaries, constraints — and this result keeps each on its **own axis**, never collapsing
them into a single verdict. It honours every Sprint 49–53 ruling: identity stays
`package_id` + `package_version`, boundary/constraint duplicate-identifier enforcement
stays deferred, references stay opaque and unresolved, and structural validity is not
trust, authority, or authorization.

## Status fields and their meanings

- `structural_status` (**required**) — the package's structural-validity axis.
- `issuer_authority_status` (optional) — the issuer's authority axis.
- `authority_statuses` (optional) — authority statuses considered for referenced
  authorities.
- `attestation_status`, `signature_status`, `canonicalization_status`,
  `crl_material_status`, `boundary_status`, `constraint_status` (optional) — the
  respective per-axis outcomes.
- `trust_status` (optional) — the RFC-0010 trust axis.

Each axis is independent: a value on one axis implies nothing about any other.

## `structural_status` vocabulary

`ConstitutionPackageValidationStatus`: `valid`, `invalid`, `indeterminate`. `valid` /
`invalid` are determinate outcomes; `indeterminate` means the outcome could not be
determined from the admitted material (never that it is valid or invalid). This axis is
required because every result at least reports whether the package's structure was found
determinate.

## Package-status vocabulary policy

Where a canonical status already exists, it is reused; a new enum is introduced only where
none applies. So `issuer_authority_status` / `authority_statuses` use **`AuthorityStatus`**,
`trust_status` uses the canonical **`TrustResultStatus`**, and the remaining axes
(structural, attestation, signature, canonicalization, CRL-material, boundary, constraint)
use the single minimal **`ConstitutionPackageValidationStatus`**. The new enum is
representation only — it names outcomes and adds no evaluator behavior.

## Issuer-authority and authority status policy

`issuer_authority_status` and `authority_statuses` reuse `AuthorityStatus`
(`active` / `expired` / `revoked` / `suspended` / `indeterminate`). An `active` issuer
authority is **not** trust and **not** authorization — it is one axis a future validator
may report, carried verbatim, resolved by nothing here.

## Attestation status policy

`attestation_status` is a `ConstitutionPackageValidationStatus`. It is **not** trust: a
package may carry attestation evidence whose structural/lifecycle disposition a validator
summarises here, but summarising it is not evaluating trust over it.

## Trust status policy

`trust_status` uses the canonical RFC-0010 `TrustResultStatus`
(`trusted` / `not_trusted` / `indeterminate`). A `trusted` value is **not** authorization:
trust and authorization are distinct axes, and nothing here (or in the trust layer) treats
one as the other. RFC-0010 precedence is not applied; no results are combined.

## Signature status policy

`signature_status` is a `ConstitutionPackageValidationStatus`. It is **not** trust: a valid
or verified signature attests authenticity of bytes, never trust or authority. Carrying a
`signature_status` verifies no signature.

## Canonicalization status policy

`canonicalization_status` is a `ConstitutionPackageValidationStatus`. It is **not** package
validity by itself: a package can canonicalize cleanly and still be invalid on another
axis. Carrying it canonicalizes nothing and creates no digest / manifest.

## CRL material status policy

`crl_material_status` is a `ConstitutionPackageValidationStatus`. It is **not** CRL
evaluation: it may represent whether the package's CRL *material* (embedded rule set and/or
opaque reference) was found structurally present/consistent, but it neither loads a
referenced rule set nor evaluates an embedded one.

## Boundary status policy

`boundary_status` is a `ConstitutionPackageValidationStatus`. It is **not** runtime boundary
enforcement: boundaries remain descriptive-only (Sprint 51). This axis may represent a
validator's structural finding over the boundaries; it enforces nothing at runtime.

## Constraint status policy

`constraint_status` is a `ConstitutionPackageValidationStatus`. It is **not** constraint
evaluation behavior in this sprint: constraints remain descriptive-only. The axis may carry
an outcome a future validator produced, but this result computes and evaluates nothing.

## Matched result material policy

`matched_authority_results` (`AuthorityResolutionResult`), `matched_attestation_results`
(`AttestationValidationResult`), `matched_trust_results` (`TrustEvaluationResult`),
`signature_verification_results` / `canonicalization_result` /
`crl_rule_set_validation_result` (`RuntimeResult` placeholders, until dedicated types
exist) are carried **as admitted/result material only**, verbatim. Their presence is not
package validity, trust, authority, signature verification, canonicalization, or
authorization; the result resolves, validates, verifies, canonicalizes, and evaluates none
of them.

## Requirement-token policy

`satisfied_requirements`, `unsatisfied_requirements`, and `unresolved_requirements` are
sequences of **opaque validator-defined string tokens** — what a future validator reported
as requirements present-and-passing / present-and-failing / missing-or-unresolved. No
closed enum is introduced; these are represented, not computed, this sprint.

## Reason versus error separation

A **reason** (`ConstitutionPackageValidationReason`) is an honest package-validation
condition, mismatch, missing material, unresolved material, or indeterminacy — *why* an
axis is what it is. An **error** (`RuntimeErrorDetail`) is a malformed result or a failed
validation process. An honest `invalid` / `indeterminate` is a **reason**, never an error.
The two collections are kept strictly separate and cross-assignment is rejected.

## Why the result is not a validator / not package evaluation

This sprint delivers only the output *shape*. Every axis and every piece of matched
material is data a future validator will fill in; the result renders no verdict and runs no
check. Package evaluation (loading/running CRL rules, canonicalizing, verifying signatures,
resolving references, composing axes) is a separate, later concern.

## Why valid structure is not trust, authority, or authorization; why trusted is not authorization; why signature status is not trust; why canonicalization status is not validity; why boundary/constraint statuses do not enforce

Each axis names exactly one dimension. A `valid` `structural_status` says the structure was
found determinate — nothing about authority, trust, or authorization. A `trusted`
`trust_status` says trust was found — not that anything is authorized. A `valid`
`signature_status` says a signature checked out — not that its signer is trusted. A `valid`
`canonicalization_status` says canonicalization succeeded — not that the package is valid
overall. `boundary_status` / `constraint_status` summarise findings — they never enforce a
boundary or evaluate a constraint at runtime. Collapsing axes is precisely what this result
refuses to do.

## How a future direct package validator may produce this result

A future direct package validator will take a `ConstitutionPackageValidationInput` and
produce a `ConstitutionPackageValidationResult`: performing the structural check (including
the deferred RFC-0008 §32 duplicate-identifier rule), expected-field consistency checks, and
whatever composition of the admitted authority / attestation / trust / signature /
canonicalization / CRL material the RFC prescribes — filling each axis, the matched material,
the requirement tokens, and reasons/errors as a pure function of the closed input. This
object defines the shape of that answer; it computes none of it.
