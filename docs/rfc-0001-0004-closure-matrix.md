# RFC-0001–RFC-0004 Verification-Arc Closure Matrix

**Status:** Closed — no undisclosed normative gap.
**Scope:** the direct-verification arc RFC-0001 (NAct) → RFC-0002 (LegitimacyContext) →
RFC-0003 (Constitution) → RFC-0004 (Verifier/VerificationResult), together with the two
companion specifications the arc depends on: **RFC-0006** (Evaluation Input Schema) and
**RFC-0012** (Opaque Epistemic Artifact Reference and Integrity Grammar).
**As of:** Sprint 74 closure (`main` @ the Sprint 74 closure commit).

This document is the clause-by-clause closure audit gated by the CTO before any
arc-completion declaration or release tag. Each normative clause is mapped to the module
and symbol that realize it and the test suite that pins it. A clause is **Closed** when it
is implemented, deterministic, fail-closed, and tested; **Neutral-by-injection** when the
Runtime deliberately delegates it to a deployment (crypto/policy neutrality); or
**Disclosed-open** when it corresponds to an RFC open question (OQ) explicitly marked
non-blocking. There are **no undisclosed gaps**.

All symbols are re-exported from the single public surface `intentics.runtime`; the
implementations named below live under `intentics.runtime._internal`.

---

## 1. Determination crosswalk (the spine of the arc)

RFC-0001 §5 defines six determinations and their precedence (§5.7); RFC-0004 §4.1 realizes
them as the ordered, fail-closed **D1–D7** procedure. `DirectVerifier._run`
(`direct_verifier.py`) evaluates the stages in order and returns the first that applies;
there is exactly **one** `VerificationDetermination.VALID` construction site, reached only
after every prior stage passes **and** the closure audit succeeds.

| Stage | Condition | Determination | Implementation | Primary tests |
|---|---|---|---|---|
| **D1** | Unrecognized `version` / `compiler_version` / signature `alg` | `unverifiable` | `_d1_recognition` (three injected recognized sets, exact equality) | `test_direct_verifier` (recognition group) |
| **D2** | Signature invalid, or `issuer`/`id` re-derivation mismatch | `tampered`; malformed key / provider error → `unverifiable` | `_d2_authenticity` (injected callable over the §4.3 preimage + `nact_identity` re-derivation) | `test_direct_verifier` (authenticity group) |
| **D3** | Constitution unresolved/untrusted, issuer unrecognized, no nonce ledger, projection failure, ambiguous demand, or indeterminate verdict | `unverifiable` | `_run` D3 block + `constitution_resolution`, `issuer_recognition`, `nact_evaluation_projection`, `constitution_verdict` | `test_direct_verifier` (verifiability group) |
| **D4** | `verification_time` (± `skew_tolerance`) ∉ `[creation_time, expiration_time)` | `expired` | `_is_outside_validity_window` | `test_direct_verifier` (temporal group) |
| **D5** | `id` ∈ trusted revocation set | `revoked` | `_run` D5 block + `RevocationFacts` | `test_direct_verifier::test_revoked_takes_precedence_over_invalid` |
| **D6** | Consumed nonce (replay) **or** `not_granted` verdict | `invalid` | `_run` D6 block + `NonceLedger`, verdict | `test_direct_verifier` (invalid/replay group) |
| **D7** | All conditions pass and closure audit succeeds | `valid` | `_closure_audit` → single `VALID` site | `test_direct_verifier::test_valid_*` |

**Precedence fidelity (RFC-0001 §5.7 / RFC-0004 §4.2):** expired (D4) and revoked (D5) are
checked **before** invalid (D6), so a not-granted-but-expired NAct is *expired*, and a
legitimate-but-revoked NAct is *revoked* — confirmed by
`test_revoked_takes_precedence_over_invalid`.

---

## 2. RFC-0001 — NAct

### 2.1 Determinations (§5)

| Clause | Requirement | Realized by | Tests |
|---|---|---|---|
| §5.1 valid | Only *valid* is authorization | D7 + `VerificationResult.valid` (CF-1) | `test_direct_verifier`, `test_verification_result` |
| §5.2 invalid | Adjudicated against, not granted | D6 | `test_direct_verifier` |
| §5.3 expired | Outside validity window | D4 | `test_direct_verifier` |
| §5.4 revoked | `id` in trusted revocation set | D5 | `test_direct_verifier` |
| §5.5 tampered | Authenticity failed; fields untrusted | D2 (no further evaluation on tamper) | `test_direct_verifier` |
| §5.6 unverifiable | Cannot decide (checkability/verifiability) | D1, D3 | `test_direct_verifier` |
| §5.7 precedence | Applicability ordering | D1–D7 order | `test_direct_verifier` |

### 2.2 Definitions D-1 … D-14

| Def | Requirement | Realized by | Tests |
|---|---|---|---|
| D-1 | Signature suite (Ed25519) | **Neutral-by-injection**: `SignatureVerifier` callable + `recognized_algs`; the Runtime hard-codes no algorithm | `test_direct_verifier` (callable contract) |
| D-2 | JCS canonical serialization; reproducibility keyed to recognized `version`/`compiler_version` | `jcs.py::canonicalize_jcs` (`jcs-rfc8785/1`); D1 `recognized_versions`/`recognized_compiler_versions` | `test_jcs`, `test_direct_verifier` |
| D-3 | `id` content address (`na1:`) | `nact_identity.py::NActIdentifierDeriver` | `test_nact_identity` |
| D-4 | Issuer↔key binding (`ik1:`) | `nact_identity.py::IssuerKeyIdentifierDeriver` | `test_nact_identity` |
| D-5 | `constitution_reference` scheme | `nact.py::NActConstitutionReference` + `constitution_content_address.py` | `test_nact`, `test_constitution_canonicalization` |
| D-6 | Testimony/evidence references + "required" | `nact.py::NActReference`; **RFC-0012** carriage; `constitution_requirement_evaluation.py` | `test_nact`, `test_constitution_requirement_evaluation` |
| D-7 | `authority_demand` schema | `nact.py::NActAuthorityDemand` (`constraint_identifiers`, `boundary_identifiers`) | `test_nact` |
| D-8 | `action_specification` binding | `nact.py` (embeds the canonical `ConstitutionalRequest`) | `test_nact` |
| D-9 | Nonce/replay under a stateless verifier | `legitimacy_context.py::NonceLedger` + D3/D6 | `test_legitimacy_context`, `test_direct_verifier` |
| D-10 | Revocation via context facts | `legitimacy_context.py::RevocationFacts` + D5 | `test_legitimacy_context`, `test_direct_verifier` |
| D-11 | *Verified* is transient, not recorded | `DirectVerifier` writes no state, signs/revokes nothing | `test_direct_verifier` (purity group) |
| D-12 | Time and skew are supplied inputs | `verification_time` + `skew_tolerance`; no clock read | `test_direct_verifier` (no-clock scan), `test_legitimacy_context` |
| D-13 | `expiration_time` strictly REQUIRED | `nact.py` (required field) | `test_nact` |
| D-14 | Multi-party signing out of scope for format `1` (exactly one signature) | **Closed-by-scope**: single `nact.py::NActSignature` (INV-3); no co-signing path | `test_nact` |

### 2.3 Invariants INV-1 … INV-10

| Inv | Requirement | Realized by | Tests |
|---|---|---|---|
| INV-1/4 | Immutability; no mutation after signing | Frozen `@dataclass(slots=True)` throughout; no verifier mutation | `test_nact`, `test_direct_verifier::test_*_does_not_mutate` |
| INV-2 | Exactly one content-derived `id` | `NActIdentifierDeriver` | `test_nact_identity` |
| INV-3 | Exactly one signature | `nact.py::NActSignature` | `test_nact` |
| INV-5 | Deterministic serialization | `jcs.py` | `test_jcs` |
| INV-6 | Reproducible verification | `DirectVerifier` pure; result `timestamp` = observed `verification_time` | `test_direct_verifier::test_verification_is_deterministic` |
| INV-7 | Self-containment | NAct references by content address; context resolves | `test_nact`, `test_constitution_resolution` |
| INV-8 | Temporal boundedness | required `creation_time`/`expiration_time` | `test_nact` |
| INV-9 | Reference integrity | OM-5 recompute (see RFC-0002/0012) | `test_constitution_requirement_evaluation`, `test_nact_evaluation_projection` |
| INV-10 | Singular action | `nact.py` single `action_specification` | `test_nact` |

---

## 3. RFC-0002 — LegitimacyContext

### 3.1 Observable-model principles OM-1 … OM-6

| OM | Requirement | Realized by | Tests |
|---|---|---|---|
| OM-1 | Single instant | `LegitimacyContext.verification_time` | `test_legitimacy_context` |
| OM-2 | Closure (no clock/network/discovery) | `DirectVerifier` reads only the context; no-IO source scan | `test_direct_verifier::test_module_has_no_clock_or_external_io` |
| OM-3 | Explicit trust | `trusted_constitutions`, `issuer_keyring` (status *trusted*) | `test_constitution_resolution`, `test_issuer_recognition` |
| OM-4 | Honest incompleteness → *unverifiable* | absent constitution/issuer/nonce ledger → D3 `unverifiable` | `test_direct_verifier` |
| OM-5 | Content integrity (recompute-to-key) | `epistemic_artifact_address.py` (`ea1:`) recompute; `constitution_content_address` | `test_epistemic_artifact_address`, `test_constitution_requirement_evaluation` |
| OM-6 | Determinism & immutability | frozen context; `MappingProxyType` collections | `test_legitimacy_context` |

### 3.2 Fields §4.2.1 … §4.2.9 and observations

| Clause | Requirement | Realized by | Tests |
|---|---|---|---|
| §4.2.1–.2 | `identifier`, `verification_time` (RFC 3339 UTC) | `legitimacy_context.py` | `test_legitimacy_context` |
| §4.2.3 | `trusted_constitutions` keyed by constitution address | key validator `_require_constitution_ref_hash` | `test_legitimacy_context` |
| §4.2.5/.6 | `resolved_testimony`/`resolved_evidence` keyed by **`ea1:`** (RFC-0012) | key validator `_require_ea1_address` — **corrected in Sprint 74c-1** | `test_legitimacy_context` (ea1-key group) |
| §4.2.7 | `issuer_keyring` keyed by `ik1:`, status + validity window | `IssuerTrustRecord`, `IssuerKeyValidityWindow` | `test_legitimacy_context`, `test_issuer_recognition` |
| §4.2.8 | `skew_tolerance` | non-negative seconds; D4 window widening | `test_direct_verifier::test_skew_tolerance_widens_window` |
| §4.2.9 / D-9 | `nonce_ledger` present ⇒ replay decidable; absent ⇒ *unverifiable* | D3 (absent → unverifiable), D6 (consumed → invalid) | `test_direct_verifier` (nonce group) |
| resolve-constitution | resolve + integrity + version-match, else non-RESOLVED | `constitution_resolution.py::TrustedConstitutionResolver` | `test_constitution_resolution` |
| recognize-issuer (§5) | exact trusted+authorized+in-window key, closed status | `issuer_recognition.py::IssuerKeyringRecognizer` | `test_issuer_recognition` |
| RFC-0006 projection | full `nact`/`context` namespaces + presence-by-type | `nact_evaluation_projection.py::NActEvaluationInputProjector` | `test_nact_evaluation_projection` |

### 3.3 Invariants

`LegitimacyContext` is represent-only and immutable (INV-1..); it resolves nothing and
adjudicates nothing (that is the verifier's role). Verified by `test_legitimacy_context`.

---

## 4. RFC-0003 — Constitution

| Clause | Requirement | Realized by | Tests |
|---|---|---|---|
| §3.1 identity | `(identifier, version)` + content address | `constitution.py::Constitution`, `constitution_content_address.py` | `test_constitution`, `test_constitution_canonicalization` |
| §3.2/§3.3 constraints/boundaries | typed components with `identifier`, `rule`, `weight` | `ConstitutionConstraint`, `ConstitutionBoundary` | `test_constitution` |
| §3.3 rule → CRL | opaque rule string bound to a typed `CRLRule` | `constitution_rule_binding.py::ConstitutionRuleBinder` | `test_constitution_rule_binding` |
| constraint/boundary eval | three-valued CRL outcome per component | `constitution_predicate_evaluation.py::ConstitutionPredicateEvaluator` | `test_constitution_predicate_evaluation` |
| §3.4 requirements | required testimony/evidence type present + integral | `constitution_requirement_evaluation.py::DirectConstitutionRequirementEvaluator` | `test_constitution_requirement_evaluation` |
| §4.2 component outcomes | satisfied/within/met vs violated/exceeded/unmet vs indeterminate | predicate + requirement outcomes | as above |
| §4.4 three-valued verdict | precedence **indeterminate ► not_granted ► granted**; vacuous grant on empty | `constitution_verdict.py::ConstitutionVerdictComposer` | `test_constitution_verdict` (truth-table group) |
| §6.5 / OQ-9 weights | exact non-negative rational; inert w.r.t. verdict | `constitution.py::ConstitutionWeight` — **erratum corrected in Sprint 74a (Ruling B1)** | `test_constitution` (weight group) |

---

## 5. RFC-0004 — Verifier & VerificationResult

### 5.1 Function, procedure, reasons

| Clause | Requirement | Realized by | Tests |
|---|---|---|---|
| §3 | `verify : (NAct, LegitimacyContext) → VerificationResult` | `DirectVerifier.verify` (over `VerificationInput`) | `test_direct_verifier`, `test_verification_input` |
| §4.1 | Ordered D1–D7 | `DirectVerifier._run` | `test_direct_verifier` |
| §4.2 | Precedence consistency with RFC-0001 §5.7 | stage order | `test_direct_verifier` |
| §4.3 | Reasons (non-empty for non-valid) + warnings | stable reason taxonomy; `_warnings` | `test_direct_verifier`; CF-4 in `test_verification_result` |

### 5.2 VerificationResult fields §5.1 … §5.9

| Field | Requirement | Realized by | Tests |
|---|---|---|---|
| §5.1 `determination` | one of six | `VerificationDetermination` | `test_verification_result` |
| §5.2 `valid` | true iff *valid* (CF-1) | model invariant | `test_verification_result` |
| §5.3/.4 `μ`/`ξ` | exact rational or null | `VerificationScore` + `_score` | `test_direct_verifier`, `test_verification_result` |
| §5.5/.6 reasons/warnings | structured entries | `VerificationReason` | `test_verification_result` |
| §5.7 `timestamp` | = context `verification_time`; no clock (INV-6) | `_assemble` | `test_direct_verifier` |
| §5.8 `verifier_version` | provenance token | `_VERIFIER_VERSION` (OQ-5 scheme disclosed-open) | `test_direct_verifier` |
| §5.9 provenance | `nact_id`, `context_identifier`, `constitution` address | `_assemble` | `test_direct_verifier`, `test_verification_result` |

### 5.3 Scores §6.3–§6.5 and the scoring contract SC-1 … SC-4

| Clause | Requirement | Realized by | Tests |
|---|---|---|---|
| §6.3 | Scores non-null only for *valid*/*invalid* | CF-2 | `test_verification_result`, `test_direct_verifier` |
| §6.4 μ | Weighted proportion of demand-referenced constraints+boundaries satisfied; empty→1; unknown ref stays in denominator | `_evaluate_demand` + `_score` | `test_direct_verifier` (μ group) |
| §6.4 ξ | Weighted proportion of applicable requirements met; empty→1 | `_evaluate_requirements` + `_score` | `test_direct_verifier` (ξ group) |
| §6.5 | Exact reduced fraction `{num, den}` | `fractions.Fraction` → `VerificationScore` | `test_direct_verifier`, `test_verification_result` |
| SC-1 | Determinism/purity | pure orchestration | `test_direct_verifier::test_verification_is_deterministic` |
| SC-2 | Range `[0,1]` | `VerificationScore` bounds | `test_verification_result` |
| SC-3 | Grant threshold 1 — **narrowed for replay (Sprint 74c-2)** | model CF-3 (replay exemption gated on `nonce_replayed`) | `test_verification_result` (replay-narrowing group), `test_direct_verifier` |
| SC-4 | Honest withholding (null, never fabricated) | withheld for D1/D2/D3/D4/D5 | `test_direct_verifier` (withhold group) |

### 5.4 Invariants INV-1 … INV-8 and cross-field CF-1 … CF-4

| Clause | Requirement | Realized by | Tests |
|---|---|---|---|
| INV-1/2 | Determinism, purity, closure | `DirectVerifier` | `test_direct_verifier` |
| INV-3 | Single determination | one determination per result | `test_direct_verifier` |
| INV-4 | No silent authorization | one gated `VALID` site; CF-1 | `test_direct_verifier`, `test_verification_result` |
| INV-5 | Honest scoring | CF-2/SC-4 | `test_verification_result` |
| INV-6 | Observed time | `timestamp` = `verification_time` | `test_direct_verifier` |
| INV-7 | Immutability | frozen `VerificationResult` | `test_verification_result` |
| INV-8 | Reproducible provenance | provenance fields | `test_direct_verifier` |
| CF-1..4 | valid↔determination; score presence; grant threshold; non-empty reasons | `VerificationResult.__post_init__` | `test_verification_result` |

### 5.5 Runtime closure audit (§7)

Before returning *valid*, `_closure_audit` re-asserts μ = ξ = 1 and no unknown demand
reference, with constitution provenance present; any inconsistency fails closed to
*unverifiable*. The remaining §7 bindings (recognized version/alg, verified preimage,
exact issuer key, complete projection, epistemic integrity) are **structurally
guaranteed** by the D1–D3 preconditions that must hold before D7 is reachable — verified by
`test_direct_verifier` (46 cases) and the single-`VALID`-site audit.

---

## 6. RFC-0006 & RFC-0012 (companion specifications the arc depends on)

| Clause | Requirement | Realized by | Tests |
|---|---|---|---|
| RFC-0006 | `ConstitutionalEvaluationInput` `nact`/`context` namespaces | `projection.py`; produced by `nact_evaluation_projection.py` | `test_projection`, `test_nact_evaluation_projection` |
| RFC-0012 R-1 | Presence/match: validate→NFC→UTF-8→exact byte equality; exactly one applicable reference | `constitution_requirement_evaluation.py` | `test_constitution_requirement_evaluation` |
| RFC-0012 R-2 | `ea1:` = base32lower(SHA-256(domain-tag ‖ JCS)) | `epistemic_artifact_address.py::EpistemicArtifactContentAddresser` | `test_epistemic_artifact_address` |
| RFC-0012 A-1..3 | Address classification, version, domain separation | `classify_ea1_address`, `_require_ea1_address` | `test_epistemic_artifact_address`, `test_legitimacy_context` |

---

## 7. Normative defects surfaced during Sprint 74 — all corrected explicitly

| # | Defect | Correction | Commit |
|---|---|---|---|
| 1 | No address grammar for opaque epistemic artifacts | **RFC-0012** ratified (Accepted 1.0): `ea1:` domain-separated family | `72d210c` → `1191ee4` |
| 2 | `resolved_testimony`/`resolved_evidence` keyed by the constitution `b…` grammar (pre-RFC-0012), so no artifact could ever be integral | key validation switched to `_require_ea1_address` | `9c5e5d9` (74c-1) |
| 3 | RFC-0004 D1 gates `compiler_version`, but the pinned constructor had only two recognized sets | added a third injected set `recognized_compiler_versions` (independent namespace) | `d479042` (74c-2) |
| 4 | RFC-0004 D6 + §6.3/CF-2 + SC-3 mutually unsatisfiable for a legitimate-but-replayed NAct (μ=ξ=1) | **SC-3 narrowed**: replay-only invalidity may carry μ=ξ=1, gated on the canonical `nonce_replayed` reason | `d479042` (74c-2) |
| 5 (erratum) | RFC-0003 float weight incompatible with exact-rational μ/ξ | exact-rational `ConstitutionWeight` (Ruling B1) | `3b7c93c` (74a) |

Each was reported before coding and resolved by an explicit CTO ruling — none was bypassed.

---

## 8. Disclosed-open items (RFC open questions; non-blocking, out of arc scope)

These are the RFCs' own open questions, explicitly non-blocking; they are **disclosed**, not
undisclosed gaps, and do not affect any determination or score:

- **RFC-0002 OQ-1** context identity scheme; **OQ-2** attestation of context trust;
  **OQ-5** nonce uniqueness-scope semantics (a present ledger is treated as in-scope).
- **RFC-0003 OQ-1** concrete CRL surface grammar — resolved by **RFC-0005**, consumed by the
  rule binder; richer requirement type taxonomy (**OQ-4**) remains open.
- **RFC-0004 OQ-4** reason/warning taxonomy — a concrete stable taxonomy is implemented in
  `direct_verifier.py`; a cross-Runtime registry remains open. **OQ-5** `verifier_version`
  scheme; **OQ-6** VerificationResult attestation; **OQ-7** per-component audit granularity.
- **RFC-0001 D-1** fixes Ed25519 as the suite; the Runtime is deliberately
  neutral-by-injection and hard-codes no algorithm.

Deferred engineering (separate future sprints): LegitimacyContext assembly/attestation, an
arc-completion **release tag**, and any expansion of the reason-code registry.

---

## 9. Verification evidence

- **Arc-specific tests:** 524 across 17 suites — NAct 24, NAct identity 24, signature
  preimage 12, JCS 12, LegitimacyContext 45, constitution resolution 16, issuer recognition
  22, projection 16, Constitution 49, rule binding 45, predicate eval 41, requirement eval
  38, verdict 42, verification input 21, verification result 56, DirectVerifier 46, epistemic
  address 15.
- **Full repository suite:** 2623 passing — no skips, no xfails, no defect-concealing
  warnings.
- **Static gates (canonical):** `ruff check .` clean · `black --check .` clean · `mypy`
  (strict; intentics + tests + examples) clean.
- **Public API:** 222 symbols, single surface `intentics.runtime`, import-boundary enforced.
- **Fail-closed:** exactly one gated `VALID` construction site; every malformed, unsupported,
  ambiguous, unavailable, integrity-failing, or provider-error path yields
  unverifiable/tampered/expired/revoked/invalid — never success.

---

## 10. Conclusion

Every normative clause of RFC-0001 through RFC-0004 (with RFC-0006 and RFC-0012) is
implemented, deterministic, fail-closed, and tested; the four contradictions plus the weight
erratum surfaced during Sprint 74 were each resolved by explicit ruling; and all remaining
open items are the RFCs' own disclosed, non-blocking open questions or deferred deployment
concerns.

**No undisclosed normative gap remains in the RFC-0001–RFC-0004 verification arc.**
