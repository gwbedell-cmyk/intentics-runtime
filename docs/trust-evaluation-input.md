# The Trust Evaluation Input

Sprint 44 adds the **Trust Evaluation Input**: the closed, typed input object a
*future* trust evaluator will consume. It is the trust-layer analogue of the
attestation validation input (Sprint 38) and the authority resolution input. It pins
down exactly *what trust question is being asked* and *what policy and material have
been admitted* — and **evaluates nothing**.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as one symbol,
`TrustEvaluationInput`: a frozen, structurally validated dataclass binding a
`TrustPolicy` to an `AttestationValidationResult` under a declared purpose, plus
optional supporting material, with `to_dict()`.

## What it is not

It evaluates **no** trust policy, applies **no** accepted filters, applies **no**
positive trust grants, applies **no** required-material rules, applies **no** RFC-0010
precedence, resolves **no** trust anchor and **no** `trusted_issuers` /
`trusted_attestors` / `trusted_authority_references`, validates no attestation,
verifies no signature, resolves no authority, evaluates no package, and produces no
`trusted` / `not_trusted` / `indeterminate`. It reads no registry, query, resolver,
network, filesystem, clock, or hidden context, and infers nothing from missing data.

## How it relates to `TrustPolicy`, `TrustPolicyRegistry`, and `TrustPolicyQuery`

A caller selects the applicable `TrustPolicy` — directly, from a
`TrustPolicyRegistry` (Sprint 42), or via a `TrustPolicyQuery` (Sprint 43) — and
places it into the input. The input then **preserves that policy verbatim without
evaluating it**: registry and query are candidate-selection concerns that happen
*before* the input is built; the input itself consults neither.

## How it relates to `AttestationValidationResult`

The input carries exactly one `AttestationValidationResult` (Sprint 39) — the
attestation judgment under consideration — preserved without reinterpretation. Its
four RFC-0009 axes are data the future trust evaluator will read; this object neither
recomputes nor collapses them.

## Why a closed trust-evaluator input is required

Trust evaluation must be a pure function of explicitly admitted material. A closed
input guarantees the evaluator cannot read arbitrary registries, application state,
network sources, files, clocks, or ambient context — so a trust result depends only
on what the caller supplied and is reproducible. Fixing this input contract before any
evaluator exists lets the evaluator be designed and reviewed against a stable shape.

## Required fields

- `evaluation_id` — stable identifier of this trust-evaluation question.
- `trace_id` — the request/trace identifier it belongs to.
- `trust_policy` — the `TrustPolicy` to apply.
- `attestation_validation_result` — the `AttestationValidationResult` under
  consideration.
- `declared_purpose` — the purpose the evaluation is scoped to.

## Optional supporting material fields

`attestation`, `declared_jurisdiction`, `subject_type` (`AttestationSubjectType`),
`claim_type` (`AttestationClaimType`), `claim_scope`, `issuer_reference`,
`attestor_reference`, `attestor_authority_reference` (opaque identifier strings, v1),
`trust_anchor_references` (opaque `TrustAnchorReference` locators),
`signature_verification_result` (a pre-computed `RuntimeResult`), `reference_time`,
`supporting_attestation_validation_results`, and `metadata`. Each is validated
structurally when present; an absent optional is simply absent.

## Supporting result policy

`supporting_attestation_validation_results` are preserved **verbatim and in order**.
The input performs no selection, combination, or interpretation over them — that is
the future evaluator's job. Each item must be an `AttestationValidationResult`.

## Duplicate supporting result policy

**Duplicates are preserved** (kept, never deduplicated), consistent with the Sprint 38
supporting-attestations policy. The input records exactly what the caller supplied;
deciding whether a duplicate matters is deferred to the evaluator.

## `reference_time` policy

**Optional** — RFC-0010 does not require it. If present it must be timezone-aware and
is input data only: the Runtime never sources it from a clock, and this sprint
computes nothing from it.

## `trust_anchor_references` policy

Preserved **verbatim and in order** as opaque `TrustAnchorReference` locators. The
input **resolves none of them** — matching or dereferencing an anchor is a later,
separately-reviewed concern.

## Why this sprint does not evaluate / resolve / validate / verify / authorize

Each is a distinct, separately-reviewed concern deferred by the doctrine and RFC-0010.
This sprint delivers only the *input contract*: the closed carrier of policy and
material. Trust evaluation (filters, grants, requirements, precedence), trust-anchor
resolution, attestation validation, signature verification, authority resolution,
package evaluation, and authorization all consume or follow this object — they are not
folded into it, and it produces no decision.

## How future trust evaluators may consume this object

A future trust evaluator will take a `TrustEvaluationInput` and produce a
`TrustResultStatus` (with a result shape yet to be designed) by applying the documented
family semantics — closed filters → `not_trusted` on out-of-filter values, absent
grants → `indeterminate`, required material missing → `indeterminate` / failing →
`not_trusted` — over the carried `AttestationValidationResult` (and any supporting
results), combining per the RFC-0010 precedence `not_trusted > indeterminate >
trusted`. This object supplies the closed question; it computes none of that.
