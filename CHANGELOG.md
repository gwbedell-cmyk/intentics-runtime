# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.0.0] — Direct Verification and Signed n[act] — 2026-07-13

Completes the RFC-0001–RFC-0004 verification arc. The Runtime now renders a full
verification end to end: an n[act] — a signed instrument that *demands* authority,
never grants it — is checked against a LegitimacyContext and reduced to a single,
auditable determination with exact-rational scores.

### Added

- **Direct Verifier (RFC-0004).** `DirectVerifier` renders exactly one of the six
  determinations — `valid`, `invalid`, `tampered`, `expired`, `revoked`,
  `unverifiable` — by an explicit, fail-closed recognition → authenticity →
  verifiability → temporal → revocation → replay/grant procedure, and computes exact
  **legitimacy (μ)** and **coherence (ξ)** scores as reduced rationals, reported only
  for `valid`/`invalid`.
- **Signed n[act] object model (RFC-0001).** The immutable instrument and its
  content-addressed identity (`na1:` id, `ik1:` issuer-key binding), derived from a
  canonical (RFC 8785 JCS) preimage.
- **Verification inputs and result (RFC-0004).** `LegitimacyContext` (the observed
  constitutional reality at one verification time), `VerificationInput`, and the
  immutable `VerificationResult` with its RFC-mandated cross-field invariants.
- **Constitution evaluation (RFC-0003 / RFC-0012).** Trusted-constitution resolution
  with content-integrity verification and version pinning, single-predicate constraint
  and boundary evaluation, constitution-wide verdict composition under
  `indeterminate ► not_granted ► granted`, and requirement presence/integrity
  evaluation over the domain-separated `ea1:` epistemic-artifact content address.

### Changed

- **Cryptography and trust policy are caller-injected.** Signature verification is a
  supplied callable, and the recognized signature algorithms, n[act] versions, and
  compiler versions are supplied sets. The Runtime hard-codes no algorithm and holds no
  keys.
- **Breaking:** a Constitution component's `weight` is now the exact-rational
  `ConstitutionWeight` (reduced `{num, den}`), replacing the binary `float` shipped in
  1.1.0. Weight remains inert with respect to the verdict.

## [1.1.0] — Constitution Packages and Trust Evaluation — 2026-07-11

Extends the Runtime beyond the evaluation core with the authority, attestation, and
trust-policy representation layers, the complete constitution-package integrity
pipeline, and the constitution object model. All additions are backward compatible.

### Added

- **Authority (RFC-0007):** authority record model, registry, status combination,
  query, resolution input/result, direct and coverage-aware resolvers.
- **Attestation (RFC-0009):** attestation model, registry, query, lifecycle status
  combination, validation input/result, and direct validator.
- **Trust policy (RFC-0010):** trust-policy model, registry, query, evaluation
  input/result, status combination, and direct evaluator.
- **Constitution packages (RFC-0008):** package model, registry, query, validation,
  and the full integrity chain — canonical serialization → digest → manifest →
  manifest canonicalization → detached signature → signing → verification → composite
  integrity verification. Cryptographic stages delegate to caller-supplied callables.
- **Constitution object model (RFC-0003):** the immutable, versioned framework of
  constraints, boundaries, and requirements over a shared identifier vocabulary.
- **End-to-end integration suite** exercising the evaluation, authority/attestation/
  trust, and package paths through the public API, with import-hygiene, determinism,
  immutability, and core-purity checks.

## [1.0.0] — Constitutional Evaluation Core — 2026-07-07

First tagged release. Establishes the Runtime's descriptive substrate, the
three-valued rule-evaluation engine, and the end-to-end audit-provenance chain, all
under a strict public API boundary.

### Added

- **Constitutional Rule Language (RFC-0005 / RFC-0006):** rule model, loader, rule set,
  and three-valued single-rule and rule-set evaluation (`granted` / `not_granted` /
  `indeterminate`), with malformed rules surfaced as structured errors — never a
  verdict.
- **Constitutional object model and result envelope:** a descriptive request / actor /
  action / context model, a constraint registry, a request builder, an intake
  validator, an evaluation plan, and a consistent `RuntimeResult` / `RuntimeErrorDetail`
  convention.
- **Audit-provenance chain:** evaluation → record → recorder → canonical serialization
  → digest → manifest → manifest canonicalization → detached signature object → signer
  → signature verifier. Signing and verification delegate to caller-supplied callables;
  the Runtime holds no keys.

[Unreleased]: https://github.com/gwbedell-cmyk/intentics-runtime/compare/v2.0.0...HEAD
[2.0.0]: https://github.com/gwbedell-cmyk/intentics-runtime/compare/v1.1.0...v2.0.0
[1.1.0]: https://github.com/gwbedell-cmyk/intentics-runtime/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/gwbedell-cmyk/intentics-runtime/releases/tag/v1.0.0
