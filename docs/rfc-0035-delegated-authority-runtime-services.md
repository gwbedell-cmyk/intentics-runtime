# RFC-0035 Delegated-Authority Runtime Services (public Runtime implementation report)

This report documents the executable public Runtime services that promote the ratified
RFC-0035 (Delegated, Shared, Joint, and Representative Authority) semantics into the
`intentics-runtime` public boundary. It supplies the canonical Runtime services required
to **unblock Consumer Sprint M10**; it does **not** complete M10 — consumer integration
and consumer acceptance remain separate.

## Governing RFC and ratified amendments

Canonical RFC (in the `constitutional-computation` corpus):

- `constitutional-computation/docs/rfc/RFC-0035-delegated-shared-joint-representative-authority.md` (Accepted v1.0)

Ratified additive Runtime amendments (in `constitutional-computation/docs/rfc/reconciliation/`):

- `rfc-0035-runtime-contract-amendment.md` — public authority-resolution / authority-state / Representative n[act] / historical-loading contracts.
- `rfc-0001-rfc-0035-representative-nact-amendment.md` — Representative n[act] Profile v1.
- `rfc-0007-rfc-0035-authority-resolution-amendment.md` — public authority-resolution + independently reported authority states.
- `rfc-0011-rfc-0035-revocation-history-amendment.md` — revocation propagation + exact historical loading.
- `rfc-0035-runtime-amendments-ratification-record.md` — ratification record (Accepted v1.0; implementation left to a separate step).
- `rfc-0035-m10-runtime-boundary-blocker.md` — the M10 boundary blocker this work resolves.

Only Accepted RFCs and ratified amendments were used as governing architecture.

## Public models used (pre-existing immutable contracts)

`AuthorityResolutionInput`, `AuthorityResolutionOutcome`, `AuthorityResolutionResult`,
`AuthorityStateEvidence`, `RepresentativeNActProfileV1`, `HistoricalArtifactLoadResult`,
`DelegatedAuthorityResolver` (Protocol), `HistoricalDelegatedAuthorityLoader` (Protocol),
and the contract constants `RFC_0035_CONTRACT_VERSION`,
`REPRESENTATIVE_NACT_PROFILE_V1`, `DELEGATED_AUTHORITY_CANONICALIZATION_V1`.

## Public services added

1. **`DirectDelegatedAuthorityResolver`** — canonical delegated-authority resolver
   (§8/§9/§23). Consumes an `AuthorityResolutionInput` plus the exact admitted
   `DelegatedAuthorityMaterial`; verifies each dimension independently; composes the
   §8.6 precedence; produces the Final Authority Resolution Result with separate
   `AuthorityStateEvidence`.
2. **`AncestorStateEvaluator`** — canonical ancestor-state evaluation (§2/§16/§28).
   Reports per-edge evidence and separates current admissibility from historical
   validity.
3. **`RedelegationVerifier`** — complete redelegation-chain verifier (§16): depth ≤ 3,
   strictly decreasing depth, origin/principal preservation, exact ordered path, strict
   non-broadening, no laundering, acyclicity.
4. **`RepresentativeNActService`** — RFC-0035 Representative n[act] Profile v1
   construction, canonicalization, signing, parsing, gated issuance (§24/§26), and
   per-dimension verification, through the existing public n[act] model (no second
   n[act] hierarchy).
5. **`HistoricalDelegatedAuthorityVerifier`** — complete historical loader/verifier
   (§33): loads exact original artifacts through a supplied store, verifies identity/
   digest/schema/canonicalization/dependencies/path-position/as-of relevance, and
   reports the complete missing + corrupt inventory.
6. **Proof integration** — `DelegatedAuthorityProofCore` (deterministic, §32) +
   `DelegatedAuthorityAssuranceEnvelope` (variable, bound to the Proof Core digest,
   never altering its identity) + `build_proof_core`.

## Files created

- `intentics/runtime/_internal/delegated_authority_service.py` — canonical vocabularies, closed §34 reason codes, admitted-material records, ancestor-state evaluator, redelegation verifier, and the delegated-authority resolver.
- `intentics/runtime/_internal/delegated_authority_nact.py` — Representative n[act] Profile v1 canonicalization / signing / parsing / gated issuance / verification.
- `intentics/runtime/_internal/delegated_authority_history.py` — Delegated Authority Proof Core + Assurance Envelope + historical delegated-authority verifier.
- `tests/test_delegated_authority_services.py` — 90 public-interface tests.
- `docs/rfc-0035-delegated-authority-runtime-services.md` — this report.

## Files modified

- `intentics/runtime/__init__.py` — public re-export of the new services/result types; resolved a pre-existing WIP `AuthorityResolutionInput`/`Result` name collision (RFC-0007 keeps the established public names; RFC-0035's are exposed as `DelegatedAuthorityResolutionInput`/`DelegatedAuthorityResolutionResult`); removed a broken rebind.
- `intentics/runtime/_internal/delegated_authority.py` — the pre-existing immutable models file, relocated from `intentics/runtime/delegated_authority.py` into `_internal` so no non-underscore submodule leaks into the public surface (models remain public via re-export).
- `tests/test_runtime.py` — registered the RFC-0035 public names in the public-API surface test (`DELEGATED_AUTHORITY_SYMBOLS`).

## Public import inventory

All services and result types are importable from the public package `intentics.runtime`
(no private import is required of a public user), e.g.:

```python
from intentics.runtime import (
    DirectDelegatedAuthorityResolver, DelegatedAuthorityMaterial,
    DelegatedAuthorityResolutionInput, AuthorityResolutionOutcome,
    AncestorStateEvaluator, RedelegationVerifier,
    RepresentativeNActService, RepresentativeNActDraft, RepresentativeIssuanceGate,
    RepresentativeVerificationMaterial, RepresentativeNActVerificationResult,
    HistoricalDelegatedAuthorityVerifier, HistoricalArtifactRequest, HistoricalArtifact,
    DelegatedAuthorityProofCore, DelegatedAuthorityAssuranceEnvelope,
    ReasonCode, ArtifactState, RuntimeDecision, VerificationState, Availability,
)
```

The complete added public surface is the RFC-0035 block in `intentics.runtime.__all__`.

## Behavior summary

- **Resolver** — closed outcomes `authority_established` / `authority_not_established` /
  `confirmation_required` / `unsupported` / `invalid` / `unresolved`, under the exact
  §8.6 precedence `invalid ► unsupported ► authority_not_established ► unresolved ►
  confirmation_required ► authority_established`. Consumes canonical artifacts,
  references, statuses, and verification results — never a synthetic `authorized`
  boolean (`reject_synthetic_authority_booleans` fails closed on `source_active`,
  `issuer_authority`, `principal_authority`, `path_valid`). Never issues, executes,
  invokes connectors, emits a Runtime decision, reads a clock, uses trust as authority,
  or repairs an invalid artifact.
- **Ancestor-state** — distinct states `active`/`expired`/`revoked`/`suspended`/
  `indeterminate`/`invalid`/`missing`/`unsupported`; one revoked/suspended/expired
  ancestor blocks current descendant use; one indeterminate ancestor → unresolved;
  current revocation preserves prior historical validity. Requires supplied as-of time.
- **Redelegation** — parent permission, depth ≤ 3, decreasing depth, origin/principal
  preservation, exact ordered path, strict non-broadening of scope/resource/domain/
  restrictions/prohibitions/validity/use-count/ceilings, permitted classes, acyclicity;
  laundering (cross-domain / origin substitution) rejected with `delegation_laundering_detected`.
- **Representative n[act]** — issuance gated on Runtime `granted` **and**
  `authority_established` **and** activation/ancestor/matches/confirmation/intersections/
  use-limits/no-negative-status; issuance verifies availability but never consumes usage
  (availability / reservation / consumption / execution kept distinct). Verification
  reports every field separately (structure, digest, signature, signer attribution,
  issuer/principal authority, origin/path, activation, Runtime result, resolution
  binding, capacity/principal/mandate/operation/resource/domain matches, restriction/
  validity preservation, revocation/suspension/expiry/supersession, and every
  consumable-limit availability); it never returns only a Boolean.
- **Historical** — loads exact original versions through a supplied store; reports
  missing and corrupt individually (complete inventory, not first-failure); never
  substitutes current artifacts (a later-created version at the historical time is
  reported missing); separates historical validity from current admissibility; issues
  nothing, activates nothing, mutates no usage, invokes no connector.
- **Proof** — deterministic Proof Core identity over the bound chain; the Assurance
  Envelope binds the Proof Core digest and never alters its identity.

## Reason-code coverage

All closed RFC-0035 §34 reason codes are represented in `ReasonCode` (structure/identity,
principal/delegate, authority origin, mandate, acceptance, redelegation, joint/shared,
and resolution/usage/proof/privacy), including the required
`historical_authority_artifact_missing`, `historical_authority_artifact_corrupt`,
`delegated_proof_digest_mismatch`, and `delegated_proof_tampered`. No Runtime-local
aliases replace canonical reason codes in public results.

## Scenario-to-test matrix (selected; full set in the test module)

| RFC-0035 area | Representative tests |
| --- | --- |
| Valid direct mandate / precedence / no-clock | `TestResolver::test_valid_direct_mandate`, `test_precedence_invalid_beats_confirmation`, `test_no_ambient_clock`, `TestPrecedence::*` |
| Acceptance / issuer / principal / status / confirmation / usage | `TestResolver::test_required_acceptance_*`, `test_invalid_issuer_authority`, `test_invalid_principal_authority`, `test_revoked_suspended_expired_authority`, `test_confirmation_required`, `test_usage_exhausted` |
| Runtime not_granted / indeterminate | `TestResolver::test_runtime_not_granted`, `test_runtime_indeterminate` |
| Redelegation depth 1–3 / depth-4 / permission / parent / substitution / broadening / cycles / laundering | `TestRedelegation::*` |
| Ancestor propagation / historical-vs-current | `TestAncestorState::*` |
| Representative issuance gating (positive + negatives) | `TestRepresentativeIssuance::*` |
| Representative verification fields (digest, signer, matches, path, authority, status, count) | `TestRepresentativeVerification::*` |
| Historical loading / missing / corrupt / mutation / current-substitution / separation | `TestHistorical::*` |
| Proof determinism / mutation / assurance-envelope | `TestProof::*` |
| Boundaries (no issue/execute/mutate/connector/private-import) | `TestBoundaries::*` |

## Compatibility evidence

- Additive: existing personal n[act], RFC-0034 coordinated n[act], the RFC-0005 Runtime
  decision vocabulary, and RFC-0007 authority statuses are unchanged; the entire
  pre-existing test suite passes.
- RFC-0007's `AuthorityResolutionInput` / `AuthorityResolutionResult` retain their
  established public import paths; RFC-0035's are exposed under distinct
  `DelegatedAuthorityResolution*` names.
- Representative n[act] support is additive; unsupported implementations reject the
  profile explicitly (the profile carries its own schema id/version) and never flatten
  it into a personal n[act].

## Quality-gate results

- `py -3.13 -m pytest` — **2713 passed** (including 90 new delegated-authority tests).
- `py -3.13 -m mypy .` — **Success: no issues in 190 source files** (strict).
- `py -3.13 -m ruff check .` — **All checks passed**.
- `py -3.13 -m black --check .` — **190 files unchanged**.
- `git diff --check` — clean.
- Searches: no private import exposed publicly; single delegated resolver (no duplicate
  resolver architecture); single n[act] architecture (Representative profile is
  additive); no broad `Any` regressions (only JSON-body `dict[str, Any]`); no ambient
  clock read in authority/historical resolution; no connector import; no external-effect
  reachability.

## Consumer integration instructions (M10)

Replace the consumer-local synthetic activation booleans and consumer-local
representative artifacts with the public Runtime contracts:

1. Build a `DelegatedAuthorityMaterial` from the consumer's admitted authority artifacts
   and call `DirectDelegatedAuthorityResolver().resolve(input, material)`; consume the
   `AuthorityResolutionResult` (outcome + separate `AuthorityStateEvidence`), never a
   synthetic `authorized` boolean.
2. Gate issuance with `RepresentativeNActService().issue(draft, gate, signer=...)` where
   the gate carries the canonical Runtime decision, resolution outcome, and status/match
   facts; verify with `RepresentativeNActService().verify(profile, material, signature_verifier=...)`.
3. Use `HistoricalDelegatedAuthorityVerifier().verify(requests, store, as_of=...)` for
   historical delegated-authority verification instead of a bounded local bundle loader.
4. Build the `DelegatedAuthorityProofCore` from the verified chain before attaching any
   Assurance Envelope.

This work supplies the canonical Runtime services required for M10. **M10 itself is not
complete**; consumer integration and consumer acceptance remain separate.
