# The Attestation Object Model

Sprint 34 opens the **attestation** half of Phase 2 with the RFC-0009
**Attestation Object Model**: typed, immutable structures that represent an
attestation as a **bounded claim** an attestor makes about a constitutional
artifact. It is representation only — it validates nothing, verifies nothing, and
decides nothing.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as one primary type,
`Attestation`, plus the small typed parts it is built from and the closed
vocabularies:

- `AttestationLifecycleStatus` — the lifecycle status enum;
- `AttestationSubjectType`, `AttestationClaimType` — the closed v1 vocabularies;
- `AttestationPrincipalReference` — the attestor;
- `AttestationSubjectReference` — the subject artifact;
- `AttestationEvidenceReference`, `AttestationSignatureReference` — supporting
  references;
- `dominant_attestation_lifecycle_status` — a pure precedence helper.

An `Attestation` binds: *attestor asserts `claim_type` / `claim_value` about a
`subject_type` subject, within `claim_scope` / `declared_purpose` / optional
`declared_jurisdiction` / window.*

## What it is not

An attestation is deliberately **none** of the following (RFC-0009):

- **not a signature** — a present `signature_reference` is an opaque locator; it is
  not a signature, and it is neither checked nor verified here;
- **not authority** — a structurally valid attestation is not *authoritative*, and
  an `authority_granted` / `authority_revoked` / `authority_suspended` claim is a
  *descriptive claim about* authority, never an actual authority state change;
- **not trust** — a structurally valid attestation is not *trusted*;
- **not package validity** — it asserts a claim; it does not evaluate any package;
- **not a decision** — it produces no allow/deny/authorize/enforce/escalate/score
  outcome.

Constructing an `Attestation` claims something; it proves nothing, confers nothing,
and decides nothing.

## How it aligns with RFC-0009

RFC-0009 distinguishes four status axes — **structural validity**, **attestation
lifecycle status**, **attestor-authority status**, and **trust status**. This
sprint models **structure and lifecycle status only**. It does not resolve attestor
authority and does not evaluate trust; those axes belong to later, separately
reviewed modules.

## Why an attestation is a bounded claim only

The claim is *bounded* by its structure: it is about one typed subject
(`subject_type` + `subject_reference`), of one claim kind (`claim_type` +
`claim_value`), within a `claim_scope`, declared for a `declared_purpose`,
optionally within a `declared_jurisdiction`, and optionally within a validity
window. None of these bounds are *evaluated* here — they are recorded so a later
validation/trust layer can reason about them. The bound is represented, not
enforced.

## subject_type vocabulary (closed, v1)

`constitution_package`, `evaluation_record`, `evaluation_manifest`,
`authority_record`, `crl_rule_set`. The vocabulary is closed: an unsupported
subject type cannot be represented and fails structurally at construction.

## claim_type vocabulary (closed, v1)

`issued_by`, `approved_for_purpose`, `evaluated_under`, `conforms_to_package`,
`supersedes`, `revokes`, `authority_granted`, `authority_revoked`,
`authority_suspended`. Closed likewise; an unsupported claim type fails
structurally.

## Lifecycle status states

`active`, `expired`, `withdrawn`, `superseded`, `indeterminate`. Exactly one
describes an attestation's lifecycle. `active` is the only status that affirms a
live attestation; `expired` / `withdrawn` / `superseded` are the determinate ways
it is no longer live; `indeterminate` is the one *unresolved* status — the Runtime
cannot determine the lifecycle from the admitted material, not that it is active or
ended.

**Lifecycle status is represented, not computed.** `lifecycle_status` is
caller-supplied; this module never derives it from the validity window, withdrawal
or supersession records, signatures, trust policy, or authority resolution. The
window is validated only for structural consistency (`validity_end` not before
`validity_start`).

## Lifecycle precedence

`dominant_attestation_lifecycle_status(first, second)` returns the dominant of two
*already-supplied* statuses under:

```
withdrawn  ►  superseded  ►  expired  ►  indeterminate  ►  active
```

Determinate endings dominate `indeterminate` (a determinate "no longer live"
outranks "cannot determine"); `indeterminate` dominates `active` (a live
conclusion is never reached while unresolved). It is a pure ordering over two
status values — it computes nothing from dates, records, or signatures.

## Why `authority_revoked` is descriptive only

`authority_revoked` (and `authority_granted` / `authority_suspended`) is a value in
the closed `claim_type` vocabulary — a *stated claim about* an authority. It is not
an authority status, and constructing such an attestation performs no revocation:
the attestation carries no `authority_status`, exposes no `revoke` behaviour, and
the referenced authority is untouched. Whether the claim is *believed* and whether
it *takes effect* are questions for later authority/trust layers, not this object.

## Why this sprint does not validate attestations

Per the doctrine (one module at a time), this sprint delivers the *representation*
only, so the structure and its closed vocabularies can be fixed and reviewed before
anything consumes them. Attestation **validation** — checking structural validity
against a policy, verifying signatures, resolving the attestor's authority, and
applying trust — is a distinct, later, separately reviewed step. Representing a
claim is not validating it.

## How future attestation validation/trust modules may consume Attestation objects

Later modules will take `Attestation` objects as closed inputs and add — as
separate, reviewed steps — canonicalization and signing, signature verification,
attestor-authority resolution (reusing the Sprint 25–33 authority layer via
`attestor_authority_reference`), lifecycle-status *derivation* from
withdrawal/supersession/validity facts (reusing this precedence helper), and trust
evaluation (RFC-0010). Each will consume this model without changing it, so the
object model is the shared substrate those layers build on.
