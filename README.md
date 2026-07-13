# Intentics Runtime

> **The Constitutional Computation Runtime** — a reference implementation.

[![tests](https://github.com/gwbedell-cmyk/intentics-runtime/actions/workflows/tests.yml/badge.svg)](https://github.com/gwbedell-cmyk/intentics-runtime/actions/workflows/tests.yml)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue.svg)](pyproject.toml)

> **Disclosure boundary.** This repository contains the public reference implementation
> of the Constitutional Computation Runtime. Private enterprise Constitutions, customer
> artifacts, proprietary Testimony Engineering methods, proprietary Constitutional
> Discovery methods, and implementation-specific governance libraries are not included.

## What it is

**Intentics Runtime** is the Constitutional Computation Runtime: a typed, deterministic
Python library for representing constitutional material and evaluating explicit rules
against a closed set of facts. It makes the conditions of legitimate authority —
constraints, boundaries, requirements, authority records, attestations, trust policies,
and the packages that bundle them — **explicit, inspectable, and reproducible**, rather
than implicit in scattered code paths.

**Constitutional evaluation is not application execution.** The Runtime *evaluates*
whether stated conditions hold and produces immutable, auditable evidence of that
evaluation. It does **not** execute, enforce, admit, or perform the action being judged,
and it renders no allow/deny outcome. Deciding what to do with the Runtime's evidence —
admitting a request, performing an operation, running a workflow — is **application-layer**
work that *consumes* the Runtime. The Runtime owns the constitutional logic; the
application owns the action.

Every evaluation is deterministic and three-valued: a missing fact yields
`indeterminate` (never a guess), and a malformed rule yields a structured error (never a
verdict). Nothing is silently aggregated into a decision.

## Invoice Authority Example

See [`examples/verify_invoice_authority.py`](examples/verify_invoice_authority.py) for a runnable example showing how the Runtime evaluates an invoice-payment authority decision.

## Current capabilities

All capabilities below are implemented and reached only through the public
`intentics.runtime` API.

- **Constitutional object model & result envelope** — a descriptive request/actor/
  action/context model, a constraint registry, a request builder, an intake validator,
  an evaluation plan, and a structured `RuntimeResult` / `RuntimeErrorDetail`
  convention used consistently across operations.
- **CRL rules & evaluation (RFC-0005 / RFC-0006)** — a Constitutional Rule Language
  model (rule, expression, literal, operators), a rule loader, a rule set, projection
  of a request into the closed RFC-0006 evaluation input, and evaluators that return a
  three-valued verdict (`granted` / `not_granted` / `indeterminate`) for a single rule
  and ordered per-rule verdicts (with structured errors) for a whole rule set.
- **Evaluation records & integrity chain** — an immutable evaluation record binding a
  run to its request/input/rule-set references, a recorder that constructs records under
  trace/result-integrity rules, and the full record integrity chain: canonicalization →
  digest → manifest → manifest canonicalization → detached signature object → signer →
  signature verifier.
- **Authority (RFC-0007)** — authority records, a registry, status-combination helpers,
  a query, resolution input/result types, a direct resolver, and coverage-aware
  resolution.
- **Attestations (RFC-0009)** — an attestation model, registry, query, lifecycle
  status combination, validation input/result types, and a direct validator.
- **Trust policies (RFC-0010)** — a trust-policy model, registry, query, evaluation
  input/result types, status-combination helpers, a direct evaluator, and status-
  vocabulary unification.
- **Constitution packages (RFC-0008)** — a package object model, registry, query,
  validation input/result types, a direct validator, and the full package integrity
  pipeline: canonical serialization → digest → manifest → manifest canonicalization →
  detached signature → signing → signature verification → composite integrity
  verification.
- **Constitution object model (RFC-0003)** — the immutable, versioned normative
  framework of constraints, boundaries, and requirements over a shared identifier
  vocabulary (structure only, with opaque rules and optional scoring weights).
- **Constitution canonical form & content address (RFC-0003 §3.1 / OQ-7)** — a true
  RFC 8785 (JCS) canonical serializer for a Constitution and its content address
  (`b` + unpadded lowercase base32 of a SHA2-256 multihash over the canonical bytes),
  the value an NAct's `constitution_reference.hash` pins. This is a distinct canonical
  contract from the package/record integrity chains, which are unchanged.
- **NAct object model (RFC-0001)** — the immutable, representational signed instrument
  that *demands* (does not grant) authority: all 13 §4.2 fields carried as
  structurally-validated claims (the `na1:` id and `ik1:` issuer grammars, a
  constitution-reference pin, testimony/evidence references, an authority demand, an
  embedded request `action_specification`, a nonce, RFC 3339 UTC time bounds, and a
  signature). It derives no identity and verifies nothing — adjudication is the
  verifier's job.
- **NAct canonical identity and issuer-key binding (RFC-0001 D-3/D-4)** — deterministic
  *derivation and structural comparison only* of an NAct's two content-addressed
  identifiers: the `na1:` id from `base32lower(SHA-256(JCS(fields ∖ {id, signature})))`
  and the `ik1:` issuer-key id from `base32lower(SHA-256(raw public-key bytes))`, reusing
  the shared RFC 8785 (JCS) canonicalizer. It compares a supplied identifier to the
  derived one and validates the exact grammars — establishing no authenticity, trust, or
  signature validity, mutating no NAct, and holding no key.
- **Constitution rule-to-CRL binding (RFC-0003 / RFC-0005)** — a narrow, fail-closed
  adapter that converts a Constitution opaque rule string (a `ConstitutionConstraint.rule`
  or `ConstitutionBoundary.rule`) into a typed `CRLRule`: it strictly parses the string as
  JSON (rejecting malformed JSON, duplicate keys, and non-finite numbers) and delegates
  projection and structural validation to the existing CRL loader. It answers only *"can
  this string be represented as a valid CRL rule?"* — it runs no `eval`/dynamic loading,
  invents no second CRL schema, and evaluates nothing.
- **Constitution predicate evaluation (RFC-0003 / RFC-0005 / RFC-0006)** — a
  single-predicate evaluator that binds a `ConstitutionConstraint` or `ConstitutionBoundary`
  rule (via the binder above) and evaluates it with the existing CRL evaluator over a closed
  RFC-0006 input, returning an immutable outcome carrying the RFC-0005 result
  (`granted`/`not_granted`/`indeterminate`) or a structured binding/CRL error. A
  `ConstitutionRequirement` is a presence/integrity obligation (RFC-0003 §3.4) with no rule
  and is rejected with `unsupported_rule_kind`. It evaluates one predicate only — no
  Constitution-wide status, no verdict, no μ/ξ; weight is inert.
- **LegitimacyContext (RFC-0002)** — the immutable, represent-only object model of the
  observable constitutional reality supplied to the verifier at one `verification_time`:
  trusted constitutions, resolved testimony/evidence (opaque, content-addressed artifacts),
  the issuer keyring (`IssuerTrustRecord` / `IssuerTrustStatus` / `IssuerKeyValidityWindow`),
  and optional `RevocationFacts` / `NonceLedger`. It records supplied facts faithfully and
  evaluates nothing — it resolves no reference, recomputes no artifact hash (content integrity
  is the verifier's), infers no fact, never turns absence into false, keeps every axis
  independent, and derives no verdict or score.
- **VerificationInput (RFC-0004)** — the immutable, represent-only aggregate of the two
  arguments the verifier consumes: the `nact` under verification and the
  `legitimacy_context` (RFC-0004 §3). The constitution is **not** a separate input — the
  verifier resolves it from the context's trusted constitutions by the NAct's constitution
  reference. It stores both artifacts verbatim, validates only that each is the correct
  domain type, and performs no verification: inconsistent or incomplete combinations remain
  representable, and there is no aggregate input status.
- **VerificationResult (RFC-0004)** — the immutable, represent-only record the
  verifier returns (§5): a single `determination` (the closed six-value RFC-0001 §5
  vocabulary via `VerificationDetermination`), its `valid` boolean, the legitimacy (μ) and
  coherence (ξ) scores as exact reduced-fraction `VerificationScore` values or null,
  ordered `VerificationReason` reasons/warnings, the observed timestamp, and provenance
  (including the reused `ConstitutionContentAddress` when resolved). Every value is
  caller-supplied; construction computes nothing but *validates* the four RFC-mandated
  cross-field invariants (valid iff *valid*; scores present iff *valid*/*invalid*; μ = ξ = 1
  for *valid* and μ < 1 or ξ < 1 for *invalid*; reasons non-empty for non-*valid*). It runs
  no verification, derives no determination, computes no score, and reads no clock.
- **Trusted-Constitution resolution (RFC-0002 §5)** — `TrustedConstitutionResolver`
  resolves an NAct's `constitution_reference` against a `LegitimacyContext`'s
  `trusted_constitutions`: it deserializes the opaque artifact (`Constitution.from_dict`,
  strict closed schema), **verifies content integrity** by recomputing the content address
  and confirming it matches the reference hash (OM-5/INV-5 — a mismatched artifact is
  treated as absent), and honors the version pin, returning a `ConstitutionResolution`
  (`RESOLVED`, or `NOT_FOUND` / `MALFORMED_ARTIFACT` / `INTEGRITY_FAILURE` /
  `VERSION_MISMATCH`). It is deterministic and closed: no network, filesystem, or clock
  access, and it evaluates no constitution.
- **Constitution-wide verdict composition (RFC-0003 §4.4)** — `ConstitutionVerdictComposer`
  folds *already-produced* per-component outcomes — the demand-referenced constraint and
  boundary outcomes plus all requirement outcomes (`ConstitutionRequirementOutcome`, the
  three-valued `met`/`unmet`/`indeterminate` model) — into a single `ConstitutionVerdict`
  under the normative precedence `indeterminate ► not_granted ► granted`. An empty
  referenced set is a **vacuous grant**; every non-granted verdict carries deterministic
  responsible-component findings (`violated`/`exceeded`/`unmet`/`indeterminate`) and a grant
  carries none. It composes only — it selects nothing, **evaluates no requirement** (the
  presence/integrity evaluator is deferred until an opaque testimony/evidence reference and
  integrity grammar is specified), ignores weight, computes no μ/ξ, and fails closed on an
  un-evaluated or mislabeled component rather than inventing a status.
- **Requirement presence/integrity evaluation (RFC-0003 §3.4 / RFC-0012)** —
  `DirectConstitutionRequirementEvaluator` decides one requirement's three-valued outcome
  (`met`/`unmet`/`indeterminate`) from a narrow `ConstitutionRequirementEvaluationInput`
  (the requirement plus the NAct's testimony/evidence references and the two resolved
  artifact collections — never the whole `VerificationInput`). Presence is
  NAct-reference-driven, context-resolved: `met` requires exactly one applicable reference
  (its type matching under NFC + UTF-8 byte equality) resolving to an integrity-valid
  candidate under the `EpistemicArtifactContentAddresser`'s domain-separated `ea1:` content
  address (RFC 8785 JCS → `intentics:epistemic-artifact:v1\0` preimage → SHA-256 →
  base32lower). Family is fixed by collection; duplicates/ambiguity and verified address
  mismatch are `unmet`; malformed tokens/addresses, unsupported versions, and
  uncanonicalizable candidates are `indeterminate`. It is deterministic and fail-closed (no
  ambiguous, malformed, or unverifiable input yields `met`), binds no rule, CRL-evaluates
  nothing, and computes no μ/ξ. The `ea1:` family is domain-separated from the Constitution
  and `na1:`/`ik1:` grammars.

The cryptographic stages (signing, verification) delegate to **caller-supplied
callables**; the Runtime holds no keys and performs no cryptography itself.

## Architecture

- **`intentics.runtime`** is the single public surface. Everything a consumer needs is
  importable from it; internal implementation lives under the private
  `intentics.runtime._internal` namespace and must not be imported directly.
- **The Runtime owns the constitutional logic. Applications consume the Runtime.** There
  is no application, CLI, server, or workflow code in this package.
- **Dependency direction is one-way.** Lower-level models do not import orchestration
  layers, and nothing in the Runtime depends on application or demo code. The import
  contract is enforced by tests.
- **The deterministic core performs no hidden work.** It reads no clock, opens no file,
  makes no network request, resolves no external reference, and performs no registry
  lookup on its own. Where a capability needs an external effect — signing or verifying
  a signature — the effect is supplied explicitly as a **caller-provided cryptographic
  adapter (callable)**, so the core stays pure and reproducible.
- **The package has no runtime dependencies.**

## RFC coverage

The Runtime implements the *representation and evaluation substrate* of the
Constitutional Computation specifications. **No RFC is claimed as fully compliant where
clauses remain deferred**; deferred requirements are listed explicitly below.

| RFC | Title | Status |
|---|---|---|
| RFC-0001 | NAct | **Partial** — the immutable NAct object model (all 13 §4.2 fields as structurally-validated claims) and its canonical `na1:`/`ik1:` identity derivation and issuer-key binding (D-3/D-4, derivation and structural comparison only) implemented; signature verification, issuer trust, and constitutional adjudication are performed by the Verifier (RFC-0004), which is now implemented |
| RFC-0002 | LegitimacyContext | **Partial** — the immutable, represent-only object model (all §4 fields: verification time, skew, opaque content-addressed constitution/testimony/evidence artifacts, issuer keyring, revocation facts, nonce ledger, metadata) and the §5 **resolve-constitution** observation with **content-integrity verification (OM-5/INV-5)** and version pinning implemented, and the `ea1:`-keyed testimony/evidence resolution the Verifier (RFC-0004) consumes; broader context attestation is deferred to later layers |
| RFC-0003 | Constitution | **Partial** — object model, the content-addressed canonical form (§3.1 / OQ-7: true RFC 8785 JCS canonical serialization and a SHA2-256-multihash multibase base32lower content address), strict closed-schema **deserialization** (`from_dict`), the exact-rational `ConstitutionWeight` weight domain (§6.5 erratum: weights are reduced `{num, den}` rationals, not binary floats — inert with respect to the verdict), rule-to-CRL binding of `ConstitutionConstraint.rule` / `ConstitutionBoundary.rule` strings, single-predicate CRL evaluation of one constraint or boundary, **Constitution-wide verdict composition** (§4.4: folding already-produced constraint/boundary/requirement outcomes into a three-valued verdict under `indeterminate ► not_granted ► granted`, with responsible-component findings), and **requirement presence/integrity evaluation** (§4.3 / RFC-0012: deciding `met`/`unmet`/`indeterminate` over the domain-separated `ea1:` epistemic-artifact content address, fail-closed) implemented, and the exact-rational μ/ξ **scoring** (§6.4/§6.5) now computed by the Verifier (RFC-0004) over these outcomes (OQ-3's broader type taxonomy — namespacing, version ordering, subtyping — remains open beyond the ratified requirement-matching slice) |
| RFC-0004 | Verifier / VerificationResult | **Implemented** — the `VerificationInput` and `VerificationResult` object models (§3/§5, with all RFC-mandated cross-field invariants) and the **`DirectVerifier`**: the complete D1–D7 determination procedure (recognition → authenticity → verifiability → temporal → revocation → replay/grant → valid) over the closed six-value RFC-0001 §5 determination set, and the **exact-rational μ/ξ computation** (§6.4/§6.5, reduced `{num, den}` fractions, scored only for `valid`/`invalid`). Signature verification, recognized algorithms/versions, and recognized compiler versions are **caller-injected** (the Runtime hard-codes no cryptography or trust policy). Constitution resolution, content-integrity checking, and testimony/evidence resolution are the verifier's D3 prerequisites |
| RFC-0005 | Constitutional Rule Language (CRL) | **Implemented** — rule model, loader, rule set, and three-valued single-rule and rule-set evaluation (primitive predicates; `all` / `any` / `not`) |
| RFC-0006 | Evaluation Input Schema | **Implemented** — projection of a request into the closed evaluation input |
| RFC-0007 | Authority Model | **Implemented (representation substrate)** — records, registry, status combination, query, direct and coverage-aware resolution. Deferred: delegation-chain evaluation, revocation (RFC-0011), version selection |
| RFC-0008 | Constitution Package Model | **Implemented (v1 substrate)** — object model, registry, query, validation, and the full integrity chain. Deferred: external reference resolution/retrieval, version ordering, an extensions mechanism, structured jurisdiction |
| RFC-0009 | Attestation Model | **Implemented (representation substrate)** — model, registry, query, lifecycle status, validation, direct validator. Deferred: attestation canonicalization / signing / signature verification, attestor-authority resolution |
| RFC-0010 | Trust Policy Model | **Implemented (representation substrate)** — model, registry, query, evaluation, status combination, direct evaluator, status unification. Deferred: multi-policy composition, anchor/reference resolution |
| RFC-0012 | Opaque Epistemic Artifact Reference and Integrity Grammar | **Implemented** — the `ea1:` epistemic-artifact content address (RFC 8785 JCS → domain-separated preimage → SHA-256 → base32lower) and the requirement presence/integrity evaluator (NAct-reference-driven, context-resolved; NFC/UTF-8 exact type match; family-by-collection; fail-closed three-valued mapping). *(RFC-0011 is reserved for Authority Resolution and Revocation.)* |

See **[docs/status.md](docs/status.md)** for the detailed RFC-by-RFC and
component-by-component tracker.

## Requirements

- **Python 3.10 or newer** (tested on 3.10, 3.11, 3.12, and 3.13).

## Installation

This project is **not published to a package registry**. Install it from source for
development or local use:

```bash
git clone https://github.com/gwbedell-cmyk/intentics-runtime.git
cd intentics-runtime

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -e ".[dev]"            # editable install with dev tooling
```

If `make` is available, `make install` performs the install and sets up pre-commit hooks.

## Minimal usage

Evaluate a single CRL rule against a request. This uses only public API, is
deterministic, and makes no decision — it reports a three-valued verdict.

```python
from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalRequestBuilder,
    CRLExpression,
    CRLLiteral,
    CRLOperator,
    CRLRule,
    CRLRuleSet,
    CRLRuleSetEvaluator,
    CRLValueType,
    EvaluationInputProjector,
)

# 1. Build a constitutional request and project it into the closed evaluation input.
request = (
    ConstitutionalRequestBuilder()
    .with_identifier("req-onboarding-001")
    .with_actor(ConstitutionalActor(identifier="alice"))
    .with_action(ConstitutionalAction(identifier="open-account"))
    .with_context(ConstitutionalContext(identifier="ctx"))
    .with_metadata({"region": "EU"})
    .build()
)
evaluation_input = EvaluationInputProjector().project(request)

# 2. Define a CRL rule: the request's region must equal "EU".
rule = CRLRule(
    crl_version="1",
    rule_id="eu-only",
    rule_version="1",
    expression=CRLExpression(
        operator=CRLOperator.EQUALS,
        field="nact.action_specification.metadata.region",
        value=CRLLiteral(CRLValueType.STRING, "EU"),
    ),
)

# 3. Evaluate the rule set. Three-valued; nothing is aggregated into a decision.
result = CRLRuleSetEvaluator().evaluate(CRLRuleSet([rule]), evaluation_input)
for outcome in result.outcomes:
    print(outcome.rule_id, "->", outcome.result.result.value)
# eu-only -> granted
```

More runnable examples — building authority records, attestations, trust policies,
constitution packages, and recording an evaluation — live in
[`examples/`](examples/).

## Development and quality

Every check that CI runs can be run locally. With `make`:

```bash
make check         # lint + format check + type check + tests
```

Or invoke the tools directly:

```bash
python -m pytest -q            # tests
python -m ruff check .         # linting (and import ordering)
python -m black --check .      # formatting
python -m mypy .               # static type checking (strict)
```

Configuration for all tools lives in [`pyproject.toml`](pyproject.toml). The full suite
currently reports **2,623 passing tests**; Ruff, Black, and (strict) mypy are clean.

## Security and limitations

The Runtime is a deterministic evaluation and representation library. **By itself it does
not provide**, and must not be relied upon for:

- production key management or a hardware/secret store (signing and verification are
  delegated to caller-supplied callables);
- certificate or PKI infrastructure;
- external reference resolution or retrieval (no network, filesystem, registry, or
  ambient discovery in the core);
- deployment or admission decisions, or any allow/deny/authorize outcome;
- application workflows, orchestration, or a service/API layer;
- human-intent interpretation, testimony engineering, or constitutional discovery;
- executable-authority compilation;
- production operational guarantees (availability, persistence, monitoring).

A correctly signed or structurally valid artifact establishes **authenticity or structure
only** — never trust, authority, or authorization. Those are separate concerns for layers
that consume this Runtime.

## Repository and licensing status

This is a **released, versioned** reference implementation under active development
(see the git tags for versions; changes follow semantic versioning). As of v2.0.0 the
RFC-0001–RFC-0004 verification arc is complete: an NAct is verified against a
LegitimacyContext end to end (the D1–D7 determination procedure with caller-injected
signature verification and exact-rational μ/ξ scoring). The public API will continue to
grow as the higher application layers are specified, reviewed, and built. See
[docs/status.md](docs/status.md) and the `docs/rfc/` specifications.

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) for the
development workflow and quality bar, and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for
community expectations.

## License

Licensed under the [Apache License, Version 2.0](LICENSE).
