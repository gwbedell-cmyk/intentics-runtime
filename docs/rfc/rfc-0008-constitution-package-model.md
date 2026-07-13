# RFC-0008: Constitution Package Model

| | |
|---|---|
| **RFC** | 0008 |
| **Title** | Constitution Package Model |
| **Category** | Standards Track (Normative) |
| **Status** | **Draft** (for CTO architecture review) |
| **Version** | 0.3 (Draft) |
| **Date** | 2026-07-07 |
| **Editor** | Intentics Runtime — Specification Editor |
| **Applies to** | Intentics Runtime; Phase 2 Authority + Attestation Layer |
| **Depends on** | RFC-0001, RFC-0002 (v1.0); RFC-0003 (v1.2); RFC-0004 (v1.1); RFC-0005 (v1.1); RFC-0006 (v1.0) — Accepted; RFC-0007 (v0.2, Draft); Phase 1 integrity substrate (v1.0.0) |
| **Resolves** | Opens the constitution-package model; resolves nothing prior |
| **Forward references** | RFC-0011 *Authority Resolution and Revocation*; a future **package-manifest / package-canonicalization RFC** (signed payload + canonical form; §22, §29, §38) |

## Status of This Memo

This document is a **normative specification draft**. It defines the **Constitution Package Model**: how constitutional materials — a constitution's CRL rule set, constraints, boundaries, declared purpose and jurisdiction, and its issuer/authority references — are bundled into a **portable, versioned, inspectable package** that future Runtime modules can load, evaluate, attest, and apply.

This is a **design specification only**. It contains no implementation, and (per repository doctrine) **no Runtime source is created or modified by this RFC**. The JSON shown is the package's **data** form, not pseudocode.

**Revision note (v0.2).** This revision applies the CTO architecture rulings on v0.1: it keeps the two-regime failure model (malformed structure → fail clearly; missing/unvalidated authority → authority-indeterminate); fixes that **unsupported material MUST fail clearly** (never "unresolved"), with any extensions mechanism deferred; fixes rule-set inclusion (exactly one of embedded or opaque reference; prefer embedded; references are identifiers only; **no network, filesystem, or registry retrieval**; embedded-only requirement kept as an open question); confirms the binding-consistency invariant and clarifies that a **binding mismatch is structural invalidity, not authority-indeterminate**; and clarifies signature policy (detached/referenced; the **signed payload and canonicalization policy are deferred to a later package-manifest / package-canonicalization RFC**; a signed package may still lack constitutional authority). Canonical examples and test vectors are updated accordingly.

**Revision note (v0.3).** This revision records the CTO **open-question rulings** as the RFC-0008 **v1 positions**, removing ambiguity where a v1 ruling has been made (see [Section 38](#38-open-questions)): **v1 requires an embedded CRL rule set for an evaluation-capable package**, with `crl_rule_set_reference` permitted as **metadata only** and never core-resolved (OQ-1, §8/§13); the Runtime **core resolves no reference** — no network, filesystem, registry, database, external-service, or ambient-discovery lookup (OQ-2, §6/§35); **authority references only** (no embedded authority records in this RFC) (OQ-3); **detached/referenced signatures** (OQ-4); **canonical package serialization gets its own later RFC** (OQ-5); **package manifests reuse the Phase 1 manifest *pattern* as package-specific objects** (not literal `EvaluationRecordManifest` reuse) (OQ-6, §20); **exact `(package_id, package_version)` matching, no silent minor-version substitution** (OQ-7); and **free-form jurisdiction in v1**, structured model deferred (OQ-8).

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**, **SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **MAY**, and **OPTIONAL** are to be interpreted as described in RFC 2119.

*(The 38 required sections are numbered as commissioned. Sections 1–3 are the front matter — Title, Status, Abstract — carried in the header table, this memo, and the Abstract respectively; the substantive body is numbered 4–38.)*

## 3. Abstract

A constitution (RFC-0003) is written in CRL (RFC-0005), evaluated over a closed input (RFC-0006), and demanded by an NAct whose issuer's standing must be established as *authority* (RFC-0007). For any of that to happen outside a single process, the constitutional materials must travel together as one **portable, versioned, inspectable artifact**. This document defines that artifact: the **constitution package**.

A constitution package is a **structured carrier** of constitutional materials — nothing more. It bundles a stable **identity** (`package_id` + `package_version`), an **issuer reference**, **authority references**, a **declared purpose** and optional **declared jurisdiction**, explicit **boundaries** and **constraints**, an **embedded CRL rule set** (required for evaluation in v1) — optionally accompanied by an **opaque rule-set reference** as metadata — plus optional **applicability conditions**, Phase-1 **manifest/digest/signature references**, and **metadata**.

Crucially, a package **is not** a constitutional decision, an attestation, a signature, authority, trust, or legitimacy. A **signed** package may still lack valid authority; a **structurally valid** package does not imply valid constitutional authority. **Loading** a package is not **evaluating** it; **evaluating** its rules is not **deciding** constitutional legitimacy. This RFC fixes the package's structure, identity/versioning rules, and the boundaries to authority, attestation, trust, evaluation, and decisioning — and stops at each. It inherits RFC-0007's never-guess / indeterminate-dominant discipline: missing or unvalidated authority makes a package **authority-indeterminate** for later layers, never silently authorized; while malformed structure **fails clearly**.

## 4. Motivation

Phase 1 can prove an artifact's integrity; RFC-0007 can represent who is empowered to act. But a constitution itself — the rules, constraints, boundaries, and the claims about *who issued it under what authority, for what purpose, in what jurisdiction* — has, until now, no portable container. Without one:

- constitutions cannot be **distributed, versioned, or pinned** reproducibly;
- there is no single artifact to **digest, manifest, or sign** as "this constitution, this revision";
- the claims a constitution makes about its own **issuer and authority** have nowhere to live as **explicit, inspectable references**; and
- higher layers (evaluation, attestation, trust, decisioning) would each have to invent an ad-hoc bundling — exactly the implicit-model anti-pattern Phase 1 discipline forbids.

The danger to forestall, stated plainly:

> A package arrives, well-formed and even **signed**. A naïve consumer concludes "this is a valid, authorized constitution." **This inference is invalid.** A valid *structure* and a valid *signature* establish that the bytes are well-formed and intact and that some key produced them. Whether the package carries **valid constitutional authority** — issued by an empowered issuer, unrevoked, in-scope, in-purpose, in-jurisdiction — is an **entirely separate question** resolved by later authority (RFC-0007) and trust layers, not by the package's existence.

RFC-0008 fixes the carrier and its identity/authority *references* first, in isolation, so every later layer consumes one explicit, deterministic, auditable package model.

## 5. Scope

This document specifies:

- the **constitution package structure** and its minimal required and optional fields (§8–§19);
- **package identity** and **versioning** rules, including the prohibition on silent substitution (§9, §10, §30);
- the **issuer reference** and **authority references**, and their status as *references only* (§11, §12, §23);
- **rule-set inclusion** (embedded vs. referenced), with a recommended initial policy (§13);
- **boundary**, **constraint**, **purpose**, **jurisdiction**, and **applicability-condition** inclusion (§14–§18);
- **metadata** and Phase-1 **manifest/digest/signature references** (§19–§22);
- the **relationships and boundaries** to authority, attestation, trust, evaluation, and decisioning (§23–§27);
- the **serialization** and **canonicalization** expectations, with the exact signed form **deferred** (§28, §29);
- **compatibility rules**, **missing-material** and **conflicting-material** semantics (§30–§32);
- **canonical examples** and **canonical test vectors** (§33, §34);
- **security considerations** and compatibility with Phase 1 and RFC-0007 (§35–§37).

## 6. Non-goals

This document does **not** specify, and a conforming reading MUST NOT infer:

- **Allow/deny / authorization decisioning** (§27). The package is an input to a later decision, never a decision.
- **Enforcement.** Nothing here executes, blocks, or permits any action.
- **Attestation mechanics** beyond the package boundary (§24).
- **Trust-policy mechanics** beyond the package boundary (§25).
- **Authority validation.** Declared references are validated by RFC-0007 resolution + trust, later (§12, §23).
- **Key management.** No key generation/storage/loading/rotation/discovery; references only (§22).
- **Retrieval of any kind.** Rule-set, manifest, digest, and signature references are **opaque identifiers**; the Runtime core defines and performs **no network retrieval, no filesystem retrieval, no registry lookup, no database lookup, no external service call, and no ambient package discovery** — no fetch, directory, or online/offline resolution (§13, §35, OQ-2). Resolution, if ever offered, belongs to adapters or higher-level package management outside the core.
- **The exact signed payload / canonical serialized form.** Packages are *expected* to be canonicalizable (§29), but the **normative signed payload and package-canonicalization policy are deferred** to a later package-manifest / package-canonicalization RFC (§22, §29, §38).
- **Application-specific package formats.** The model is general and portable; domain vocabularies are referenced abstractly (§38).

## 7. Terminology

- **Constitution package** — the portable, versioned, inspectable data object defined here (§8).
- **Package revision** — a specific `(package_id, package_version)` pair (§9, §10).
- **Constitutional material** — the rules, constraints, and boundaries a package carries (§13–§15).
- **Embedded rule set** — a CRL rule set (RFC-0005 §21 serialization) carried inline in the package (§13).
- **Referenced rule set** — an **opaque identifier** naming a rule set not carried inline (§13).
- **Issuer reference** — a reference to the RFC-0007 principal claimed to have issued the package (§11).
- **Authority reference** — a reference to an RFC-0007 authority record claimed to empower the package's issuance/application (§12).
- **Declared purpose / jurisdiction** — the constitutional purpose (RFC-0007 §13) and optional jurisdiction (RFC-0007 §15) the package declares for itself (§16, §17).
- **Applicability condition** — an opaque descriptor of when the package is intended to apply (§18); not evaluated here.
- **Structural validity** — the package parses, carries required fields, has unique material identifiers, recognized material types, well-formed leaves, and consistent identity binding (§30–§32). Distinct from authority, evaluation, and decisioning.
- **Authority-indeterminate** — the package's authority status is `indeterminate` (RFC-0007 §20) pending later resolution: structurally valid, but authority not established (§12, §23, §31).
- **Package validation** — the deterministic check of **structural validity only**. It is *not* evaluation (§26) and *not* decisioning (§27).

---

## 8. Constitution Package Overview

A constitution package is a typed, immutable data object. Minimal structure:

```json
{
  "package_id": "cpkg:onboarding",
  "package_version": "1.0.0",
  "package_name": "Onboarding Constitution",
  "canonicalization": "intentics-canonical-json/1",
  "issuer_reference":      { "principal_id": "prn:issuer:root", "key_reference": "key:root:2026-01" },
  "authority_references":  [ { "authority_id": "auth:root:0001", "authority_version": "1" } ],
  "declared_purpose":      "purpose:onboarding",
  "declared_jurisdiction": "jur:eu",
  "boundaries":  [ /* ConstitutionalBoundary.to_dict() (object model / RFC-0003) */ ],
  "constraints": [ /* ConstitutionalConstraint.to_dict() */ ],
  "crl_rule_set": { "rules": [ /* CRLRule.to_dict() (RFC-0005 §21) */ ] },
  "applicability_conditions": [ { "kind": "context", "reference": "ctx:region-eu" } ],
  "manifest_references":  [ { "type": "manifest",  "value": "manifest-pkg-0001" } ],
  "digest_references":    [ { "type": "digest",    "value": "d733b4fe…" } ],
  "signature_references": [ { "type": "signature", "value": "sig-pkg-0001" } ],
  "metadata": {}
}
```

Required-vs-optional summary:

| Field | Obligation | Notes |
|---|---|---|
| `package_id` | REQUIRED | stable identity (§9) |
| `package_version` | REQUIRED | explicit version (§10) |
| `package_name` | OPTIONAL | human label |
| `canonicalization` | REQUIRED | policy id (§29) |
| `issuer_reference` | REQUIRED | reference only (§11) |
| `authority_references` | REQUIRED field; MAY be empty | reference only (§12) |
| `declared_purpose` | REQUIRED | RFC-0007 purpose (§16) |
| `declared_jurisdiction` | OPTIONAL | RFC-0007 jurisdiction (§17) |
| `boundaries` | REQUIRED field; MAY be empty | explicit (§14) |
| `constraints` | REQUIRED field; MAY be empty | explicit (§15) |
| `crl_rule_set` (embedded) | REQUIRED for an evaluation-capable package (v1) | sole evaluation source (§13) |
| `crl_rule_set_reference` | OPTIONAL; metadata only, never core-resolved in v1 | opaque identifier (§13) |
| `applicability_conditions` | OPTIONAL | opaque, not evaluated (§18) |
| `manifest_references` / `digest_references` / `signature_references` | OPTIONAL | opaque Phase-1 references (§20–§22) |
| `metadata` | OPTIONAL | string map (§19) |

"REQUIRED field; MAY be empty" means the key MUST be present (even as `[]`) so that *absence of material is explicit, never implicit* (§31). A package MUST NOT rely on a consumer inferring an omitted container.

## 9. Package Identity

- `package_id` — REQUIRED, a **stable**, non-empty string uniquely naming the package across all its revisions. Its namespace/grammar is opaque to this RFC. `package_id` MUST NOT change across versions of the same package; a different `package_id` is a *different* package, never a new version of this one.
- Identity is **declarative and self-contained**: a package names itself. No consumer may rename a package or treat one `package_id` as another (§30).

## 10. Package Versioning

- `package_version` — REQUIRED, an **explicit**, non-empty string. This RFC does not mandate a version grammar, but RECOMMENDS semantic-version-like strings (`"1.0.0"`); interpretation of version *ordering* is deferred (§30, OQ-7).
- `(package_id, package_version)` **identifies a package revision** and MUST be treated as the unit of identity for pinning, referencing, digesting, and signing.
- **No silent substitution** (§30): a consumer that requested revision `(id, v)` MUST NOT accept a package whose `(package_id, package_version)` differs, and MUST NOT silently substitute a different revision.
- **Upgrade/downgrade behavior is explicit or deferred.** This RFC defines **no** automatic version resolution, range matching, or minor-version substitution. Any such behavior MUST be explicit and is **deferred** to a later RFC (§30, OQ-7). Until then, revision matching is **exact-match only**.

## 11. Package Issuer Reference

- `issuer_reference` — REQUIRED, a reference to the RFC-0007 **principal** (§9 of RFC-0007) claimed to have issued/authored the package: `{ "principal_id": …, "key_reference"?: … }`.
- The issuer reference is a **claim**, not proof: it does not establish that the named principal actually issued the package (that is *authenticity*, established by a verified signature over the package's signed payload, §22) nor that the principal had **authority** to issue it (that is RFC-0007 resolution + trust, §23/§25).
- A missing `issuer_reference` makes the package **structurally invalid** (§31, PV-7): a package with no declared issuer cannot be reasoned about by later authority layers.

## 12. Authority References

- `authority_references` — REQUIRED field (MAY be empty), a list of references to RFC-0007 **authority records**: `{ "authority_id": …, "authority_version"?: … }`.
- **References do not prove authority.** A declared authority reference asserts *"this package's issuance/application claims to rest on that authority record"*; it does not establish that the record exists, is `active`, covers the package's purpose/jurisdiction, or is untampered. **Authority validation belongs to later authority-resolution (RFC-0007) and trust-policy modules** (§23, §25).
- **Missing authority references → structurally valid but authority-indeterminate** (§31, PV-12). Absence of references is not a structural error; it means later layers cannot establish authority and MUST resolve the package as `indeterminate` (RFC-0007 §20), never as authorized.
- **Unvalidated (well-formed) authority references → authority-indeterminate** (§23, PV-13a). A well-formed reference that has not yet been resolved and validated does not establish authority; the package is authority-`indeterminate` until a later layer resolves it.
- **Structurally invalid authority references → fail clearly** (§32, PV-13b). A reference that is not a well-formed reference object (e.g., missing `authority_id`, wrong types) makes the package **structurally invalid**. This is a *structural* fault, distinct from the *authority-indeterminate* status of a well-formed-but-unvalidated reference.
- **Invalid authority MUST NOT be silently treated as authorized** (§23, §35). Under no reading does a present-but-invalid or unresolved reference upgrade a package toward authorization.

## 13. Rule Set Inclusion

A package expresses its CRL rules in one or both of two forms (the v1 obligations on their use are fixed by the policy below):

1. **Embedded CRL rule set** — `crl_rule_set`: an inline rule set using the RFC-0005 §21 / Sprint-11 serialization (`{ "rules": [ CRLRule.to_dict(), … ] }`). Rule identity is `rule_id` (RFC-0005 §11); duplicate `rule_id`s are a **structural error** (§32).
2. **Referenced CRL rule set** — `crl_rule_set_reference`: an **opaque identifier** string naming a rule set not carried inline.

**Discussion.** An embedded rule set makes the package a **self-contained, deterministic unit**: everything needed to evaluate is present, so evaluation is reproducible offline with no resolution step and no ambient dependency. A referenced rule set keeps packages small and lets a rule set be shared, but it introduces a **resolution problem** (what does the identifier point to? is it pinned? can it change under the package?) and, if ever resolved, **dependency-confusion** and **substitution** risks (§35).

**v1 policy (CTO ruling, normative for the reference Runtime — OQ-1/OQ-2):**

- **An evaluation-capable package MUST embed a `crl_rule_set`.** In v1 the embedded rule set is the **sole evaluation source**: a constitution package that is to be evaluated MUST carry its rules inline (RFC-0005 §21 form), enabling deterministic, standalone, offline evaluation with no resolution step.
- **`crl_rule_set_reference` is metadata only.** It MAY be present as provenance/informational metadata, but the Runtime **core MUST NOT resolve it for evaluation in v1** — it is a string the core **neither dereferences nor resolves** by any means. Both fields MAY coexist: the embedded set is authoritative for evaluation; the reference is non-evaluated metadata.
- **No retrieval is defined in RFC-0008.** The core performs **no network, filesystem, registry, database, external-service, or ambient-discovery** resolution of references (§6, §35). Whether reference-based evaluation is ever enabled — via adapters or higher-level package management outside the core — is deferred (§38, OQ-1/OQ-2).
- **Rule material MUST be explicit.** A package MUST carry at least one of `crl_rule_set` (embedded) or `crl_rule_set_reference`; **neither present is a structural error** (§31). A package carrying **only** a reference (no embedded set) is a **carrier-only, non-evaluation-capable** package in v1 — structurally valid, but the core will not evaluate it. An intentionally rule-less but evaluation-capable package MUST carry an **explicit empty embedded rule set** (`{ "rules": [] }`), never an omission.

## 14. Boundary Inclusion

- `boundaries` — REQUIRED field (MAY be empty), a list of **explicit** `ConstitutionalBoundary` objects (object model / RFC-0003 §3.2) in their `to_dict()` form.
- Boundaries MUST be **explicit and self-contained**; a package MUST NOT rely on boundaries being inferred from application context (§31). Boundary identifiers MUST be unique within the package; duplicates are a **structural error** (§32).

## 15. Constraint Inclusion

- `constraints` — REQUIRED field (MAY be empty), a list of **explicit** `ConstitutionalConstraint` objects (object model) in their `to_dict()` form.
- As with boundaries, constraints MUST be explicit; identifiers MUST be unique within the package; duplicates are a **structural error** (§32). Constraints are **carried**, not evaluated, by this model (§26).

## 16. Purpose Declaration

- `declared_purpose` — REQUIRED, an RFC-0007 **purpose** identifier (§13 of RFC-0007) stating the constitutional purpose the package is for (`"purpose:onboarding"`).
- The declared purpose is the package's **self-declaration**; it is matched against an authority's `purposes` and against a demand's purpose by later layers (RFC-0007 §13). It is **not** self-validating: declaring a purpose does not grant authority for it.
- A missing `declared_purpose` makes the package **structurally invalid** (§31, PV-6).

## 17. Jurisdiction Declaration

- `declared_jurisdiction` — OPTIONAL, an RFC-0007 **jurisdiction** token (§15 of RFC-0007) (`"jur:eu"`). Free-form/opaque in this RFC (structured-jurisdiction is deferred, §38, OQ-8).
- When present, it declares the domain within which the package is intended to apply; when omitted, the package makes **no jurisdiction claim** and later layers MUST treat jurisdiction coverage as **unconstrained-by-the-package** (not as `"jur:global"`, and not fabricated). Both presence (PV-14) and omission (PV-15) are valid.

## 18. Applicability Conditions

- `applicability_conditions` — OPTIONAL, a list of **opaque descriptors** of when the package is intended to apply: `{ "kind": "context"|"purpose"|"jurisdiction", "reference": <opaque> }` (shape mirrors RFC-0007 §14 boundaries).
- This RFC **represents** applicability conditions and defines **no evaluation** of them. An unestablished applicability condition never makes the package "apply" or "not apply" here; checking them is a later evaluation-layer concern, and an unresolved condition contributes `indeterminate` there (never assumed satisfied), mirroring RFC-0007 §14.

## 19. Package Metadata

- `metadata` — OPTIONAL, a flat **string-to-string** map of descriptive, non-authoritative provenance (labels, descriptions, authoring notes).
- Metadata MUST NOT carry constitutional obligations, authority, purpose, or jurisdiction (those have dedicated fields); a consumer MUST NOT derive any authority/evaluation/decision signal from metadata (§35, metadata injection). Non-string values make the package **structurally invalid** (§32, PV-17).

## 20. Package Manifest References

- `manifest_references` — OPTIONAL, a list of opaque references `{ "type": "manifest", "value": <opaque> }` to manifests describing the package's provenance.
- References only: presence asserts nothing about the manifest's validity, and the Runtime core does not dereference them here. Per CTO ruling (OQ-6), package manifests **reuse the Phase 1 manifest *pattern*** but are **package-specific manifest objects** — **not** literal `EvaluationRecordManifest` reuse; the concrete package-manifest object (and precisely what it binds) is specified by a **later package-manifest RFC** (§38, OQ-6, with OQ-5).

## 21. Package Digest References

- `digest_references` — OPTIONAL, a list of opaque references `{ "type": "digest", "value": <opaque> }` to digests over the package's canonical bytes (§29).
- A digest reference lets a consumer *check*, out of band, that a package's canonical bytes match a claimed fingerprint; it is not validated by this model and does not establish authority. The exact bytes a package digest is computed over depend on the deferred package-canonicalization policy (§29).

## 22. Package Signature References

- `signature_references` — OPTIONAL, a list of opaque references `{ "type": "signature", "value": <opaque> }` to signatures over the package. **Package signatures are detached/referenced, not embedded** (a package references its signatures; it does not carry them inline — avoiding the sign-what-you-embed circularity; §38, OQ-4).
- **The signed payload and canonicalization policy are deferred.** This RFC does **not** fix *what bytes* a package signature is computed over or *which* canonicalization policy binds it. A package MAY reference signature artifacts, but the **signed payload and canonicalization policy MUST be defined by a later package-manifest / package-canonicalization RFC** (§29, §38). Until then, signature references are provenance handles only.
- **A signature reference is authenticity metadata, not authority.** Even a *verified* signature over the package establishes only that some key produced the package bytes — **cryptographic possession or control** (RFC-0007 §23). It does **not** establish that the signer is the declared issuer with valid, active, in-scope authority. **A signed package may still lack constitutional authority** (§23, §35, PV-11). Signature verification, if performed, is done out of band and supplied as a fact; this model neither performs nor requires it.

---

## 23. Package Authority Relationship

**A package is not authority by itself.** A package *declares* an issuer (§11) and authority references (§12); it does not *possess* authority. Authority for a package's issuance or application is established only by **RFC-0007 authority resolution** over admitted authority material, combined with a later **trust policy** (§25):

- a package with **well-formed but unvalidated** authority references is **authority-indeterminate** (RFC-0007 §20) — structurally valid, authority not yet established;
- a package with **missing** authority references is likewise **authority-indeterminate** (§12, PV-12);
- a package whose references resolve (later) to `revoked`/`suspended`/`expired`/`indeterminate` authority inherits that status per RFC-0007 §20.3 — **never** upgraded to authorized here;
- **package validity ≠ constitutional authority** (§35): a perfectly valid structure carries no authority weight on its own.

This model's job is to make authority claims **explicit and referenceable**; establishing them is out of scope.

## 24. Package Attestation Relationship

**A package is not an attestation.** An attestation (a later RFC) is a signed claim *about* a fact. A package MAY carry references to attestations as evidence (via `metadata` provenance or a future evidence field) or as applicability satisfiers, but:

- an attestation *about* a package (e.g., "reviewer X attests this constitution was ratified") is a **claim**, not the package's authority or legitimacy; and
- attestation **mechanics** — forming, signing, transporting, interpreting — are **out of scope** (§6).

This RFC fixes only the **boundary**: packages reference attestations opaquely; attestation validity is never assumed here, and an unestablished attestation-backed condition contributes `indeterminate` at the relevant later layer, never a satisfied condition.

## 25. Package Trust Policy Relationship

**A package is not trusted merely because it exists.** Trust policy (a later RFC) decides which issuers/roots/packages are believed and with what weight. A package's presence, well-formedness, or even valid signature confers **no trust**:

- a package from an **untrusted** issuer is still a *package*; its trust weight is a trust-layer concern;
- a **trusted** issuer's imprimatur is not encoded in, nor derivable from, the package structure;
- **trusted-package confusion** (§35) — treating a package as trustworthy because it is well-formed or signed — is precisely the error this boundary forecloses.

This model produces **structure and explicit references**; a trust layer consumes them plus its policy.

## 26. Package Evaluation Relationship

**Loading a package is not evaluating it.** Package validation (§7) establishes only **structural validity**. Running the package's CRL rule set over a closed RFC-0006 input — producing per-rule granted/not_granted/indeterminate verdicts (RFC-0005; Phase 1 `CRLRuleSetEvaluator`) — is **evaluation**, a separate, later step that this RFC neither performs nor defines beyond noting the boundary. A structurally valid package (PV-1) is **not thereby evaluated** (example §33.7); an unevaluated package carries **no verdicts**.

## 27. Package Decisioning Relationship

**Evaluating package rules is not deciding constitutional legitimacy.** Even a full rule-set evaluation yields a *collection of verdicts*, not an allow/deny/authorize/legitimacy outcome. Constitutional decisioning — composing verdicts, authority status (RFC-0007), trust (§25), and integrity (Phase 1) into a decision — is a **later phase, out of scope** (§6). A package never *is* a decision and never *produces* one; it is an input several layers removed from any allow/deny.

---

## 28. Package Serialization Model

A constitution package is a typed, immutable data object with **explicit** serialization (a `to_dict()`-style form; no hidden state).

- A package serializes to a JSON object whose leaves are **string / boolean / array / nested-object**; there is **no null-as-value** — absence is **omission** (matching RFC-0006 §7.1, RFC-0007 §29, and the substrate's string-typed records).
- **Embedded material reuses its own accepted serialization**: `crl_rule_set` uses RFC-0005 §21 (`CRLRule.to_dict()`); `boundaries`/`constraints` use the object model `to_dict()` forms; `issuer_reference`/`authority_references` use RFC-0007 principal/authority-reference shapes. This model composes those serializations rather than redefining them.

## 29. Canonicalization Expectations

- A package carries a `canonicalization` policy id (§8). Packages are **expected to be canonicalizable** — the RECOMMENDED expectation is UTF-8 canonical JSON with **recursively sorted object keys**, **stable compact separators**, **no null values**, and **significant array order** (e.g., `constraints`, `boundaries`, `authority_references`, and the embedded `crl_rule_set.rules`, whose order RFC-0005/Sprint-11 already treats as significant), consistent with RFC-0001 D-2 (RFC 8785 JCS) / the Phase 1 `intentics-canonical-json/1` policy.
- **The exact signed payload and the binding package-canonicalization policy are deferred** to a later **package-manifest / package-canonicalization RFC** (§22, §38). This RFC states the *expectation* that a package be deterministically canonicalizable so that digest/signature references are meaningful; it does **not** fix the normative bytes a package digest or signature is computed over. Consequently, a package MAY flow through Phase 1 machinery to be digested/manifested/signed, but which canonical form is authoritative for signing is defined later.
- Whatever that later RFC fixes, it MUST preserve determinism (equal package content → identical canonical bytes) and MUST make **signing/verifying a package establish authenticity, not authority** (§22, §23).

## 30. Package Compatibility Rules

- **Identity is exact.** A revision is `(package_id, package_version)`; matching is **exact-match only** in this RFC (§10).
- **No silent substitution.** A consumer MUST NOT accept a different revision than requested, and MUST NOT treat one `package_id` as another (§9).
- **Binding-consistency invariant.** Any `(package_id, package_version)` **asserted about** a package by an external reference, manifest, or signature MUST equal the package's own fields. **A binding mismatch is structural invalidity** (§31, PV-10) — *not* authority-indeterminate: it is a malformed/inconsistent artifact, rejected loudly, regardless of any authority status. This closes package-substitution and downgrade gaps (§35).
- **Upgrade/downgrade is explicit or deferred.** No automatic version resolution, range matching, or **minor-version substitution** is defined; whether to permit it is an open question (§38, OQ-7). Until a later RFC defines it, cross-version acceptance MUST NOT occur implicitly.
- **Material-version compatibility is carried, not reconciled.** The embedded CRL `crl_version` (RFC-0005 §11) and object-model versions travel as-is; this model does not migrate or reconcile them (RFC-0005 forbids silent `crl_version` substitution, §11).

## 31. Missing Material Semantics

Two distinct regimes, mirroring RFC-0006 EP-5 (out-of-schema = error; missing in-schema fact = indeterminate) and RFC-0007 §27:

- **Missing required *structure* → fail clearly.** A missing `package_id` (PV-4), `package_version` (PV-5), `declared_purpose` (PV-6), `issuer_reference` (PV-7), a missing required container (`boundaries`/`constraints`/`authority_references` key absent), or **neither** rule-set field present (§13) makes the package **structurally invalid**. Structure is rejected loudly, never repaired.
- **Missing *authority material* → authority-indeterminate.** A well-formed package with **empty or absent** `authority_references` is **structurally valid** but **authority-indeterminate** (RFC-0007 §20; PV-12): later layers cannot establish authority and MUST NOT fabricate it.
- **Package material MUST NOT be inferred from application context.** Rules, constraints, and boundaries are only what the package explicitly carries; a consumer MUST NOT supply, default, or infer material the package omitted (§14, §15, §35 confused-deputy).
- **Missing material is never guessed.** Absent optional fields are simply absent; absent required structure fails; absent authority is `indeterminate`. There is no default that manufactures obligations, authority, purpose, or jurisdiction.

## 32. Conflicting Material Semantics

- **Duplicate material identifiers → fail clearly.** Two rules with the same `rule_id`, or two constraints/boundaries with the same identifier, make the package **structurally invalid** (PV-8) — mirroring the rule-set's duplicate rejection (Sprint 11 `DuplicateCRLRuleError`) and CRL loader (RFC-0005 §17).
- **Unsupported material type → fail clearly.** A material item of an **unrecognized type/kind**, or an unrecognized top-level material container, makes the package **structurally invalid** (PV-9). **Unsupported material MUST fail clearly; it MUST NOT be treated as unresolved or indeterminate.** This is the *reject-unknown* stance (RFC-0005 §17: an unrecognized member MUST NOT be silently ignored) — silently dropping or deferring unknown material could hide constitutional obligations. Any controlled, explicit `extensions` container whose contents a version treats as opaque-and-inert is **deferred to a later RFC**; until then, unsupported material fails clearly.
- **Revision/binding conflict → fail clearly.** Any asserted `(package_id, package_version)` that disagrees with the package's own fields is **structural invalidity** (§30, PV-10), not authority-indeterminate.
- **Genuinely irreconcilable *semantic* conflict → defer as indeterminate.** Conflicts that structure cannot adjudicate (e.g., contradictory applicability conditions, or two references to authorities that later resolve to opposing statuses) MUST NOT be resolved by guessing; the package remains structurally valid, and the conflict is surfaced as `indeterminate` for the relevant later layer (RFC-0007 §28), never silently decided toward the more permissive reading.

---

## 33. Canonical Examples

*(Illustrative data; `null`/omitted fields follow §28. Object-model and CRL sub-objects abbreviated.)*

### 33.1 Minimal package with embedded CRL rule set

```json
{
  "package_id": "cpkg:minimal", "package_version": "1.0.0",
  "canonicalization": "intentics-canonical-json/1",
  "issuer_reference": { "principal_id": "prn:issuer:root" },
  "authority_references": [],
  "declared_purpose": "purpose:onboarding",
  "boundaries": [], "constraints": [],
  "crl_rule_set": { "rules": [ { "crl_version": "1", "rule_id": "r1", "rule_version": "1",
      "expression": { "operator": "equals", "field": "nact.action_specification.metadata.region",
                      "value": { "type": "string", "value": "EU" } } } ] },
  "metadata": {}
}
```
Structurally valid (PV-1/PV-2); standalone-evaluable; **authority-indeterminate** (empty `authority_references`).

### 33.2 Authority references but no validated authority yet

As §33.1 with `"authority_references": [ { "authority_id": "auth:root:0001", "authority_version": "1" } ]`. Structurally valid; authority **not** established here — resolution (RFC-0007) + trust decide later; until then **authority-indeterminate** (§23, PV-13a).

### 33.3 Declared purpose and jurisdiction

As §33.1 plus `"declared_jurisdiction": "jur:eu"` and `"declared_purpose": "purpose:onboarding"`. Valid (PV-14); the package claims EU/onboarding applicability — a *claim*, not a grant.

### 33.4 Missing authority references → authority-indeterminate

As §33.1 (`"authority_references": []`). Structurally valid; later authority resolution → `indeterminate` (PV-12). The package is usable and inspectable but confers no established authority.

### 33.5 `package_id` / `package_version` binding mismatch

A package with `package_id: "cpkg:minimal", package_version: "1.0.0"` is referenced/pinned as `(cpkg:minimal, 2.0.0)`, or a manifest/signature over it asserts `package_version: "2.0.0"`. **Binding-consistency violation → structural invalidity** (PV-10); no silent substitution (§30). This is a structural fault, **not** authority-indeterminate.

### 33.6 Signed package whose signer may still lack authority

As §33.1 plus `"signature_references": [ { "type": "signature", "value": "sig-pkg-0001" } ]`, and suppose the signature is confirmed `verified = true` out of band. The package is **authentic** but its authority is still **authority-indeterminate** until RFC-0007 resolution (PV-11). Signature ✓, authority ✗ — the core distinction (§22, §23).

### 33.7 Structurally valid, not yet evaluated

Any of the above. Package validation passes (structure ✓). The embedded rule set has **not** been run against any input; the package carries **no verdicts** (§26, distinct from evaluation).

### 33.8 Unsupported material → fail clearly

A package carrying `"policies": [ … ]` (an unrecognized material container) or a boundary with `"kind": "quantum-lock"` (unrecognized). Per §32, unsupported material type → **structurally invalid** (PV-9), rejected loudly — never treated as unresolved/indeterminate.

## 34. Canonical Test Vectors

"Structural" = outcome of package validation (structure only). "Authority" notes the RFC-0007 status a later layer would assign. These vectors are **normative expectations**.

| Vec | Scenario | Structural outcome | Authority (later) |
|---|---|---|---|
| **PV-1** | Valid minimal package | valid | indeterminate |
| **PV-2** | Valid, embedded CRL rule set | valid (standalone-evaluable) | indeterminate |
| **PV-3** | Reference-only (opaque `crl_rule_set_reference`, no embedded set) | valid; **carrier-only, not evaluation-capable in v1** (core resolves nothing) | indeterminate |
| **PV-4** | Missing `package_id` | **invalid** (fail clearly) | n/a |
| **PV-5** | Missing `package_version` | **invalid** (fail clearly) | n/a |
| **PV-6** | Missing `declared_purpose` | **invalid** | n/a |
| **PV-7** | Missing `issuer_reference` | **invalid** | n/a |
| **PV-8** | Duplicate material identifiers | **invalid** (fail clearly) | n/a |
| **PV-9** | Unsupported material type | **invalid** (fail clearly; never unresolved) | n/a |
| **PV-10** | `package_id`/`package_version` binding mismatch | **invalid** (structural, not indeterminate) | n/a |
| **PV-11** | Valid signature, authority not established | valid | indeterminate |
| **PV-12** | Authority reference missing (empty/absent) | valid | indeterminate |
| **PV-13a** | Authority reference well-formed but unvalidated | valid | indeterminate |
| **PV-13b** | Authority reference structurally invalid (malformed) | **invalid** | n/a |
| **PV-14** | Jurisdiction declared | valid | indeterminate |
| **PV-15** | Jurisdiction omitted | valid | indeterminate |
| **PV-16** | Metadata valid (string map) | valid | indeterminate |
| **PV-17** | Metadata invalid (non-string value) | **invalid** | n/a |

Notes: PV-11/PV-12/PV-13a confirm that signature presence, missing references, and well-formed-but-unvalidated references never upgrade authority beyond `indeterminate`. PV-13b vs PV-13a confirms the split: a *malformed* reference fails structurally; a *well-formed-but-unvalidated* reference is valid-but-indeterminate. PV-10 confirms binding mismatch is structural invalidity, not indeterminate. PV-3 confirms a reference-only package is structurally valid but **carrier-only / not evaluation-capable in v1** — the core resolves nothing (§13). PV-9 confirms unsupported material fails clearly and is never treated as unresolved.

## 35. Security Considerations

- **Package substitution.** The binding-consistency rule (§30) and exact-match identity (§10) mean a requested `(id, v)` cannot be silently replaced; any asserted-vs-declared mismatch is structural invalidity (PV-10). Digest/signature references (§21, §22) let a consumer additionally pin bytes, once the signed form is fixed by the deferred canonicalization RFC (§29).
- **Version downgrade.** No implicit cross-version acceptance (§10, §30); minor-version substitution is not defined and is deferred (OQ-7), so a downgrade cannot occur "helpfully."
- **Confused-deputy risk.** Material MUST be explicit and MUST NOT be inferred from application context (§31); a consumer cannot be tricked into supplying obligations the package omitted, nor into acting on a package's behalf beyond what it explicitly carries.
- **Signature–authority confusion.** The core boundary (§22, §23): a verified signature is authenticity, never authority. PV-11 fixes this as a test vector, foreclosing the "signed ⇒ authorized" fallacy.
- **Trusted-package confusion.** Well-formedness/signature confer no trust (§25). A package is not believed because it exists or validates.
- **Package replay.** `(package_id, package_version)` plus digest/manifest references give a stable identity for detecting reuse; freshness/replay policy (as-of context) is a later authority/decision concern (RFC-0007 as-of time), and this model embeds no clock, so it cannot be tricked by time.
- **Opaque reference ambiguity.** Rule-set/manifest/digest/signature references are opaque and **unresolved** here (§13, §20–§22); the Runtime core dereferences them by no means (network, filesystem, registry, database, external service, or ambient discovery), so an ambiguous or hostile target cannot be reached during package handling. Resolution (if ever) is a later, separately-reviewed RFC (OQ-2).
- **Unsupported material smuggling.** Reject-unknown (§32) prevents hiding obligations/authority in unrecognized material; unknown material fails clearly rather than being silently ignored or deferred.
- **Metadata injection.** Metadata is non-authoritative string-only provenance (§19); a consumer MUST derive no authority/evaluation/decision signal from it, so injected metadata cannot elevate a package.
- **Jurisdiction misbinding.** Jurisdiction is an explicit, dedicated field (§17); omission is not `global` and is not fabricated, so a package cannot be quietly widened to a jurisdiction it never claimed.
- **Purpose misbinding.** Purpose is explicit and required (§16), matched by later layers against authority/demand; a package cannot be repurposed by inference.
- **Dependency confusion (referenced rule sets).** Because references are opaque and unresolved (§13), and no retrieval of any kind is defined (§6), the classic dependency-confusion/substitution vector is closed *by construction* in this RFC. Any future retrieval RFC MUST address pinning, integrity (digest binding), and namespace control before enabling resolution (OQ-2).
- **Why network (and all) retrieval is out of scope.** Online resolution introduces non-determinism, fetch-time attack surface, TOCTOU, and dependency confusion; filesystem/registry resolution introduces ambient-authority and substitution risks — all antithetical to a deterministic, auditable, offline-reproducible substrate. Keeping references opaque preserves determinism and defers those risks to a dedicated, reviewed RFC rather than smuggling them in here.

## 36. Compatibility with the Phase 1 Integrity Substrate

- **Reuses, does not modify, Phase 1.** Packages compose the substrate's serialization conventions (§28) and are *expected* to be digestible/manifestable/signable via Phase 1 machinery — though the authoritative signed form is deferred (§29). No Phase 1 module is altered.
- **Consumes Phase 1 outputs as references only.** Manifest/digest/signature references (§20–§22) are opaque; verification, if performed, is done out of band and supplied as a fact — never performed here.
- **Preserves the honesty invariant.** Structural rejection (missing/duplicate/unsupported/binding-mismatch → fail clearly) mirrors RFC-0005 §17 / RFC-0006 EP-5; authority-indeterminacy mirrors RFC-0007 §27. The substrate never guessed; neither does the package model.
- **Purity parity.** Package validation is a pure, clock-free, I/O-free structural check over the package's own bytes; any operational timestamping (when a package was assembled) belongs to a construction layer, not to validation.

## 37. Compatibility with the RFC-0007 Authority Model

- **References, not embeddings (default).** A package declares `issuer_reference` and `authority_references` (RFC-0007 principal / authority-record references). Whether it should ever embed authority **records** directly is an open question (§38, OQ-3); the default is references.
- **Status inheritance.** Package authority status is exactly RFC-0007's: `active`/`expired`/`revoked`/`suspended`/`indeterminate`, under precedence `revoked ► suspended ► expired ► indeterminate ► active`. This model never computes it — it makes the references explicit so RFC-0007 resolution + trust can.
- **Indeterminate by default.** A package establishes **no** authority on its own; absent resolution it is `indeterminate` (§23), never `active`, consistent with RFC-0007's never-guess rule.
- **Purpose/jurisdiction alignment.** `declared_purpose` / `declared_jurisdiction` use RFC-0007 purpose/jurisdiction vocabularies (§16, §17) so authority coverage (RFC-0007 §12–§15) can be checked against the package's declarations by a later layer.

## 38. Open Questions

The CTO has ruled on the v0.1/v0.2 open questions. Each is recorded below as a
**CTO v1 position (Resolved)** where a v1 ruling fixes RFC-0008 behavior, or as
**Deferred** where the design work is directed to a dedicated later RFC. None of the
items below is left ambiguous for v1.

- **OQ-1 — Embedded rule sets for evaluation — *CTO v1 position (Resolved).*** The reference Runtime **v1 requires an embedded CRL rule set** for an **evaluation-capable** constitution package. An opaque `crl_rule_set_reference` **may exist as metadata**, but the Runtime **core MUST NOT resolve it for evaluation in v1** (§8, §13). A reference-only package is a carrier-only, non-evaluation-capable package (PV-3). Whether reference-based evaluation is ever enabled is subject to OQ-2 and a future retrieval RFC. **(Resolved for v1; extension deferred.)**
- **OQ-2 — Reference resolution by the Runtime core — *CTO v1 position (Resolved).*** Package references MUST NOT be resolvable by the Runtime core. The core MUST NOT perform **network retrieval, filesystem retrieval, registry lookup, database lookup, external service calls, or ambient package discovery** (§6, §13, §35). Resolution, if ever offered, belongs to **adapters or higher-level package management outside the core** and requires a dedicated retrieval RFC. **(Resolved for the core; adapter/retrieval work deferred.)**
- **OQ-3 — Embedded authority records vs. references only — *CTO v1 position (Resolved).*** RFC-0008 uses **authority references only**; full authority records MUST NOT be embedded inside constitution packages in this RFC (§12, §37). Embedded authority records **may be reconsidered in a later RFC**. **(Resolved for v1; reconsideration deferred.)**
- **OQ-4 — Signatures inside vs. alongside — *CTO v1 position (Resolved).*** Package signatures are **detached/referenced, not embedded** inside the package (§22). **(Resolved.)**
- **OQ-5 — Dedicated serialization RFC — *Deferred (its own RFC).*** **Canonical package serialization deserves its own later RFC.** The exact signed payload and canonical form are defined there, not here (§28, §29). **(Deferred to a dedicated RFC.)**
- **OQ-6 — Package manifests: reuse vs. bespoke — *CTO position (Resolved in principle; object deferred).*** Package manifests **reuse the Phase 1 manifest *pattern*** but are **package-specific manifest objects** — **not** literal `EvaluationRecordManifest` reuse (§20). The concrete package-manifest object is specified by a **later package-manifest RFC** (with OQ-5). **(Pattern resolved; concrete object deferred.)**
- **OQ-7 — Minor-version substitution — *CTO v1 position (Resolved).*** **No silent minor-version substitution.** Exact `(package_id, package_version)` matching is REQUIRED unless a **later explicit compatibility policy** is defined (§10, §30). **(Resolved for v1; compatibility policy deferred.)**
- **OQ-8 — Jurisdiction: free-form vs. structured — *CTO v1 position (Resolved).*** `declared_jurisdiction` **remains a free-form declaration** in RFC-0008 (§17). A **structured jurisdiction model is deferred to a later RFC** (aligned with RFC-0007 OQ-4). **(Resolved for v1; structured model deferred.)**

---

*End of RFC-0008 v0.2 (Draft — for CTO architecture review). No implementation; no Runtime source changes.*
