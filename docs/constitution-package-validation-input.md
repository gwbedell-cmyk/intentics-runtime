# The Constitution Package Validation Input

Sprint 53 adds the **Constitution Package Validation Input**: the closed, typed input
object a *future* constitution-package validator will consume. It is the RFC-0008
analogue of the attestation validation input (Sprint 38) and the trust evaluation input
(Sprint 44). It pins down exactly *what package-validation question is being asked* and
*what supporting material has been admitted* — and **validates nothing**.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as one symbol,
`ConstitutionPackageValidationInput`: a frozen, structurally validated dataclass binding a
`ConstitutionPackage` to a declared purpose, plus optional *expected* identity/issuer
fields and optional already-computed supporting material, with `to_dict()`.

## What it is not

It validates **no** package, evaluates **no** package, checks **no** expected-field
consistency, enforces **no** boundary/constraint identifier uniqueness, evaluates **no**
boundary or constraint, resolves **no** reference (issuer / authority / attestation /
trust-policy / signature / `crl_rule_set_reference`), loads/evaluates **no** CRL rule set,
canonicalizes **no** package, generates **no** digest / manifest / signature, verifies
**no** signature, validates **no** attestation, evaluates **no** trust policy, resolves
**no** authority, and makes **no** decision. It reads no registry, query, resolver,
validator, evaluator, network, filesystem, clock, or hidden context, and infers nothing
from missing data.

## How it relates to `ConstitutionPackage`, `ConstitutionPackageRegistry`, and `ConstitutionPackageQuery`

A caller selects the `ConstitutionPackage` under consideration — directly, from a
`ConstitutionPackageRegistry` (Sprint 50), or via a `ConstitutionPackageQuery` (Sprint 52)
— and places it into the input. The input then **preserves that package verbatim without
validating it** beyond the structural construction the package already performed: registry
and query are candidate-selection concerns that happen *before* the input is built; the
input itself consults neither.

## How it aligns with RFC-0008

RFC-0008 fixes the package carrier first and defers package *validation* to a later,
separately-reviewed step. This input is the closed contract that step will read. It honours
every Sprint 49–52 ruling: identity stays `package_id` + `package_version`, the at-least-one
CRL material rule and the descriptive-only status of `issuer_reference` / `canonicalization`
/ `boundaries` / `constraints` are untouched, references remain opaque and unresolved, and
package existence — here, package *admission into an input* — is still not package validity.

## Why a closed package-validator input is required

Package validation must be a pure function of explicitly admitted material. A closed input
guarantees the validator cannot read arbitrary registries, application state, network
sources, files, clocks, unresolved references, or ambient context — so a validation result
depends only on what the caller supplied and is reproducible. Fixing this input contract
before any validator exists lets the validator be designed and reviewed against a stable
shape.

## Required fields

- `validation_id` — stable identifier of this package-validation question.
- `trace_id` — the request/trace identifier it belongs to.
- `constitution_package` — the `ConstitutionPackage` under consideration.
- `declared_purpose` — the purpose the validation is scoped to.

## Optional expected fields

`declared_jurisdiction`, `expected_package_id`, `expected_package_version`, and
`expected_issuer_reference` (opaque strings). Each is validated structurally when present.
They record what the caller *expects*; **this sprint never compares them to the package's
own identity or issuer** (see below).

## Optional supporting material fields

`issuer_authority_result` (an `AuthorityResolutionResult`), `authority_resolution_results`
(a sequence of `AuthorityResolutionResult`), `attestation_validation_results` (a sequence
of `AttestationValidationResult`), `trust_evaluation_results` (a sequence of
`TrustEvaluationResult`), `signature_verification_results` (a sequence of `RuntimeResult`),
`canonicalization_result` (a `RuntimeResult`), `crl_rule_set_validation_result` (a
`RuntimeResult`), `reference_time`, and `metadata`. Each is validated structurally when
present; an absent optional is simply absent.

## Supporting material policy

All supporting material is **admitted material only**, preserved **verbatim and in order**.
The input performs no selection, combination, or interpretation over it — that is the future
validator's job. Presence of supporting material is **not** validation, trust, authority,
signature verification, canonicalization, or authorization. Because no dedicated result type
exists yet for signature verification, canonicalization, or CRL rule-set validation, those
fields carry the Runtime's generic already-computed `RuntimeResult` (the same carrier the
trust evaluation input uses for a pre-computed signature-verification result).

## Duplicate supporting material policy

**Duplicates are preserved** (kept, never deduplicated), consistent with the Sprint 38 /
Sprint 44 supporting-result policy. Every result sequence keeps its order and its
duplicates; the input records exactly what the caller supplied and deduplicates by no hidden
inference. Deciding whether a duplicate matters is deferred to the validator.

## `reference_time` policy

**Optional** — RFC-0008 does not require it. If present it must be timezone-aware and is
input data only: the Runtime never sources it from a clock, and this sprint computes nothing
from it.

## Why this sprint does not validate packages

Package validation is a distinct, separately-reviewed concern. This sprint delivers only the
*input contract*: the closed carrier of the package and its admitted material. A future
validator consumes this object and produces a result; the input itself renders no verdict —
admitting a package into an input is not deciding it is valid.

## Why this sprint does not check expected-field consistency

`expected_package_id`, `expected_package_version`, and `expected_issuer_reference` are the
caller's *expectations*, carried for a later validator to check against the package. Comparing
them here would be validation logic. So a mismatched expected id/version/issuer is accepted
verbatim — the input stores both the expectation and the package and compares nothing.

## Why this sprint does not enforce boundary/constraint duplicate identifier uniqueness

RFC-0008 §32 duplicate-identifier rejection is **deferred to a later package structural
validation sprint** (Sprint 51 CTO ruling). The input carries a package with duplicate
boundary or constraint identifiers verbatim; enforcing uniqueness is the deferred validator's
job, not the input's.

## Why this sprint does not evaluate boundaries or constraints

`boundaries` and `constraints` are descriptive-only (Sprint 51): carried, never enforced or
evaluated. The input preserves them exactly as the package holds them and expresses no
judgment about whether they are satisfied.

## Why this sprint does not resolve issuer / authority / attestation / trust / signature / CRL references

Every reference on the package is an opaque locator (RFC-0008 §35). The input dereferences
none of them — no network, filesystem, registry, or external-service lookup. A reference in
the carried package is a claim, not proof, and remains unresolved.

## Why this sprint does not evaluate CRL rule sets, canonicalize, generate manifests/signatures, verify signatures, validate attestations, evaluate trust, resolve authority, or authorize

Each is a distinct, separately-reviewed concern deferred by the doctrine and RFC-0008. This
sprint delivers only the input contract. The supporting-material fields carry
*already-computed* outcomes from other layers; carrying a canonicalization or CRL or
signature-verification `RuntimeResult`, or an attestation / trust / authority result, neither
performs nor re-performs that work. No decision is produced.

## How future package validation modules may consume this object

A future package validator will take a `ConstitutionPackageValidationInput` and produce a
package-validation result (a shape yet to be designed) by performing the deferred work over
the carried package and admitted material — structural validation (including the RFC-0008 §32
duplicate-identifier rule), expected-field consistency checks, and whatever composition of
the admitted authority / attestation / trust / signature / canonicalization / CRL results the
RFC prescribes — all as a pure function of this closed input. This object supplies the closed
question; it computes none of that.
