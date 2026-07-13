# The Constitution Package Object Model

Sprint 49 adds the **RFC-0008 Constitution Package Object Model**: typed, immutable
structures for representing a constitution package — a *portable, versioned,
inspectable bundle of constitutional material*. It is a descriptive object-model sprint,
the RFC-0008 analogue of the trust policy object model (Sprint 41). **Sprint 51** aligned
the model with RFC-0008: it corrected the CRL material rule to *at-least-one* and added
the four RFC-0008 §8 REQUIRED fields (`issuer_reference`, `canonicalization`,
`boundaries`, `constraints`) — see [Sprint 51 alignment](#sprint-51-rfc-0008-alignment).

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as six types:

- `ConstitutionPackage` — the package itself;
- `ConstitutionPackageIssuerReference` — opaque reference to the RFC-0007 issuing
  principal (added Sprint 51);
- `ConstitutionPackageAuthorityReference` — opaque reference to an RFC-0007 authority
  record;
- `ConstitutionPackageAttestationReference` — opaque reference to an attestation;
- `ConstitutionPackageTrustPolicyReference` — opaque reference to an RFC-0010 trust
  policy;
- `ConstitutionPackageSignatureReference` — detached, opaque reference to a signature.

`boundaries` and `constraints` reuse the existing RFC-0003 object-model types
`ConstitutionalBoundary` / `ConstitutionalConstraint`.

```python
package = ConstitutionPackage(
    package_id="cpkg:onboarding",
    package_version="1.0.0",
    declared_purpose="purpose:onboarding",
    issuer_reference=ConstitutionPackageIssuerReference("prn:issuer:root"),
    canonicalization="intentics-canonical-json/1",
    boundaries=(),                 # required, MAY be empty
    constraints=(),                # required, MAY be empty
    crl_rule_set=CRLRuleSet(),     # at least one of crl_rule_set / _reference
)
```

## What it is not

The model **evaluates nothing**. It does not evaluate the package, evaluate or load the
CRL rule set, resolve any reference (no network / filesystem / registry / database /
external-service / ambient-discovery lookup), validate package authority, resolve
authority or compute authority status, validate an attestation, evaluate a trust policy,
verify a signature, canonicalize the package, or generate a package digest / manifest /
signature. There is no package evaluator, registry, query, canonicalizer, manifest, or
signature verifier — those are later, separately-reviewed concerns.

## How it aligns with RFC-0008

RFC-0008 §8 defines the constitution package as a *structured carrier* of constitutional
material with a stable identity, declared purpose/jurisdiction, references to authority
and other material, an embedded or referenced CRL rule set, and Phase-1
manifest/digest/signature references. This sprint implements the **minimal object model**
the sprint brief scopes: identity, purpose/jurisdiction, authority/attestation/trust-policy
references, the CRL material pair, signature references, and metadata. It inherits
RFC-0008's core boundary — *package existence is not package validity, trust, authority,
or authorization* — and its never-guess discipline (malformed structure fails clearly).

## Package identity policy

Identity is `(package_id, package_version)` (the `identity` property), matched **exactly**.
There is **no silent minor-version substitution** (RFC-0008 OQ-7): a different
`package_id` is a different package, and a different `package_version` is a different
revision. `package_id`, `package_version`, and `declared_purpose` are required non-empty
strings; a missing one fails structurally.

## Declared purpose and jurisdiction policy

`declared_purpose` is **required** — the RFC-0007 purpose the package declares for itself
(a self-declaration, not a grant of authority). `declared_jurisdiction` is **optional** and
**free-form** in v1 (RFC-0008 OQ-8; structured jurisdiction is deferred); when present it
must be a non-empty string, when omitted the package makes no jurisdiction claim (omission
is not `global` and is never fabricated).

## CRL material rule: at least one source

A package carries its CRL rules in one of two forms:

- an **embedded** `crl_rule_set` — an inline `CRLRuleSet`, carried as data and **never
  run** here (an empty `CRLRuleSet()` is an explicit "no rules", never an omission); or
- an **opaque** `crl_rule_set_reference` — an identifier string naming a rule set not
  carried inline.

**At least one** must be present (RFC-0008 §13/PV-3): only carrying **neither** fails
structurally (a `ValueError` at construction). **Both may coexist** — when they do, the
embedded `crl_rule_set` is **authoritative for (later) evaluation** and the
`crl_rule_set_reference` is **metadata/provenance/external-locator only**. A
reference-only package is a carrier-only, non-evaluation-capable package in v1 — the core
resolves the reference by no means.

## Sprint 51 RFC-0008 alignment

Sprint 49 shipped a deliberately minimal model. CTO review of Sprints 49–50 identified two
alignment items, both resolved:

**Why RFC-0008 supersedes the Sprint 49 XOR brief.** The Sprint 49 brief required a strict
*exactly-one* (XOR) CRL rule; RFC-0008 §13/PV-3 is authoritative and allows **coexistence**.
Under the doctrine "RFCs are architectural authority," the RFC wins. The corrected rule is
**at-least-one** (both allowed, embedded authoritative, reference metadata-only; only
neither fails) — see the section above. Both-present construction preserves both fields
verbatim; the reference is **not** resolved and the embedded set is **not** evaluated.

**Added RFC-0008 §8 REQUIRED fields.** Four fields RFC-0008 §8 marks REQUIRED were added to
`ConstitutionPackage`. They must be supplied **explicitly** (no implicit default) so that
absence of material is explicit, never implicit (§31/§146). Each is **descriptive only** —
adding the field does not add behavior:

- **`issuer_reference`** (required; `ConstitutionPackageIssuerReference` = `principal_id` +
  optional `key_reference`, RFC §11). An opaque reference and a *claim, not proof*: the full
  `AuthorityRecord`/identity is never embedded, nothing is resolved, no signature is
  verified, and no authority status is computed. A declared issuer is not authority.
- **`canonicalization`** (required; a non-empty policy-id string, RFC §8/§29). A
  **descriptor only** — it *names* a canonicalization policy but produces **no canonical
  bytes**, and creates no digest / manifest / signature. The authoritative signed form is
  deferred to a later package-manifest / canonicalization RFC (OQ-5).
- **`boundaries`** (required, MAY be empty; a sequence of RFC-0003 `ConstitutionalBoundary`
  objects, RFC §14). Carried explicitly but **not enforced** — the model expresses *that*
  boundaries exist; it does not decide whether they are satisfied.
- **`constraints`** (required, MAY be empty; a sequence of RFC-0003 `ConstitutionalConstraint`
  objects, RFC §15). Carried explicitly but **not evaluated** — no CRL evaluation is invoked
  and no package validity is produced.

Package identity remains `(package_id, package_version)`, and `attestation_references` /
`trust_policy_references` remain approved opaque descriptive extension fields (they resolve
nothing and imply no validation, trust, authority, or decisioning). This sprint adds the
fields only — it does not evaluate packages, canonicalize packages, resolve issuer
authority, evaluate constraints, evaluate CRL rule sets, or verify signatures.

## Authority reference policy

`authority_references` are **references only** (`ConstitutionPackageAuthorityReference`:
`authority_id` + optional `authority_version`). Full `AuthorityRecord` objects are
**never embedded** (RFC-0008 OQ-3). A reference does not prove authority: nothing is
resolved and no authority status is computed. A structurally valid package with authority
references is *authority-indeterminate* for later layers, never authorized.

## Attestation reference policy

`attestation_references` are **references only**
(`ConstitutionPackageAttestationReference`: `attestation_id` + optional
`attestation_version`). Full `Attestation` objects are never embedded, and no attestation
is validated. Reference presence is not attestation validity.

## Trust policy reference policy

`trust_policy_references` are **references only**
(`ConstitutionPackageTrustPolicyReference`: `policy_id` + optional `policy_version`).
Full `TrustPolicy` objects are never embedded, and no trust policy is evaluated. Reference
presence is not trust.

## Signature reference policy

`signature_references` are **detached** (`ConstitutionPackageSignatureReference`:
`signature_id` + optional `signature_type`). Package signatures are referenced, **not
embedded** (RFC-0008 OQ-4): no cryptographic payload is carried. **Signature-reference
presence is not signature verification.** Even a separately-verified signature establishes
*authenticity* (some key produced the bytes), never *authority* — a signed package may
still lack constitutional authority.

## Why references resolve nothing in this sprint

Reference resolution introduces non-determinism, fetch-time attack surface, TOCTOU, and
dependency confusion (RFC-0008 §35). Keeping every reference opaque and unresolved
preserves the deterministic, auditable, offline-reproducible substrate and defers
resolution to a dedicated, reviewed retrieval RFC (RFC-0008 OQ-2). The Runtime core
dereferences references by **no means**.

## Why package existence is not package validity

Constructing a `ConstitutionPackage` performs a *structural* check only — required fields
present, references well-formed, at least one CRL source. That a package object exists (or
even parses and validates structurally) says nothing about whether its rules pass, its
authority resolves, its attestations hold, its trust policy is satisfied, or its signature
verifies. Those are separate, later questions.

## Why a structurally valid package is not trusted, authoritative, or authorized

- **Not trusted** — trust is a trust-layer (RFC-0010) judgment over the package plus a
  policy; well-formedness and even a signature confer no trust (RFC-0008 §25).
- **Not authoritative** — authority is established only by RFC-0007 resolution + trust over
  the *referenced* authority records; the package establishes none on its own and is
  authority-indeterminate by default (RFC-0008 §23).
- **Not authorized** — a package is an input several layers removed from any allow/deny;
  it never *is* a decision and never *produces* one (RFC-0008 §27).

## Why this sprint does not evaluate CRL rule sets / validate authority / validate attestations / evaluate trust policy / verify signatures / canonicalize

Each is a distinct, separately-reviewed concern under the doctrine. This sprint delivers
the *carrier* — the typed structure and its explicit references. CRL evaluation, authority
resolution, attestation validation, trust evaluation, signature verification, and package
canonicalization each consume or extend this model later; none is folded in here. The
embedded `CRLRuleSet` is carried as data, never run; the canonical signed form is deferred
to a later package-manifest / package-canonicalization RFC (RFC-0008 OQ-5).

## How future package modules may consume `ConstitutionPackage`

A future **package registry** will store packages by `(package_id, package_version)`
identity (append-only, exact-match, no silent substitution); a **package query** will
select candidates by explicit fields; a **package canonicalizer / manifest / signature
verifier** will fix the signed form and check integrity out of band; and a **package
evaluator** will run the embedded CRL rule set over a closed RFC-0006 input and compose the
per-rule verdicts with authority (RFC-0007) and trust (RFC-0010) — the constitutional
decisioning phase. Each consumes this model; this sprint only fixes the carrier.
