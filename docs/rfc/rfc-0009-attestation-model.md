# RFC-0009: Attestation Model

| | |
|---|---|
| **RFC** | 0009 |
| **Title** | Attestation Model |
| **Category** | Standards Track (Normative) |
| **Status** | **Draft** (for CTO architecture review) |
| **Version** | 0.2 (Draft) |
| **Date** | 2026-07-07 |
| **Editor** | Intentics Runtime — Specification Editor |
| **Applies to** | Intentics Runtime; Phase 2 Authority + Attestation Layer |
| **Depends on** | RFC-0001, RFC-0002 (v1.0); RFC-0003 (v1.2); RFC-0004 (v1.1); RFC-0005 (v1.1); RFC-0006 (v1.0) — Accepted; RFC-0007 (v0.2, Draft); RFC-0008 (v0.3, Draft); Phase 1 integrity substrate (v1.0.0) |
| **Resolves** | Opens the attestation model; resolves nothing prior |
| **Forward references** | RFC-0011 *Authority Resolution and Revocation* (revocation semantics); a trust-policy RFC; a possible attestation-canonicalization / attestation-manifest RFC (§26, §27, §36) |

## Status of This Memo

This document is a **normative specification draft**. It defines the **Attestation Model**: how a **bounded claim about a constitutional artifact**, made by an **attestor**, is represented as a portable, versioned, inspectable object that later Runtime layers can validate structurally and (elsewhere) resolve for authority and trust.

This is a **design specification only**. It contains no implementation, and (per repository doctrine) **no Runtime source is created or modified by this RFC**. The JSON shown is the attestation's **data** form, not pseudocode.

**Revision note (v0.2).** This revision applies the CTO architecture rulings on v0.1: it keeps the four **orthogonal status axes** (structural validity, attestation lifecycle, attestor-authority, trust) and clarifies that **structural validity is a gate — not trust, authority, or decisioning** (§25.1); keeps the lifecycle states and precedence and clarifies that **lifecycle precedence resolves only the lifecycle axis** (not authority, not trust) (§25.2); adds that a **`withdrawn` attestation is not a revocation of the underlying artifact** (§25.2); keeps the **three-regime failure model** (structural invalidity defined here; authority and trust indeterminacy deferred) (§28); keeps `attestor_authority_reference` **optional in v1** and adds a **production-profile note** that specific claim types/purposes/trust contexts may require it (§11); keeps **closed v1 vocabularies** and **reject-unknown** for `subject_type`/`claim_type`, with namespaced extension **deferred** (§12, §13); keeps claims **descriptive and non-self-executing** and clarifies that an **`authority_revoked` attestation records an assertion, not an actual revocation** — real revocation semantics belong to authority-resolution / revocation RFC work (§13, §24, §29); keeps **detached/referenced signatures** and clarifies that **RFC-0009 defines no attestation signed payload, canonicalization, manifest, or signature-verification mechanics** (§21, §27). Canonical examples and test vectors are updated accordingly.

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**, **SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **MAY**, and **OPTIONAL** are to be interpreted as described in RFC 2119.

*(The 36 required sections are numbered as commissioned. Sections 1–3 are the front matter — Title, Status, Abstract — carried in the header table, this memo, and the Abstract respectively; the substantive body is numbered 4–36.)*

## 3. Abstract

The substrate can prove integrity (Phase 1), represent empowerment (RFC-0007), and bundle constitutional materials (RFC-0008). What it still lacks is a way to record **claims about** those artifacts — "this package was issued by X," "this record was evaluated under that package," "this authority record has been revoked." Such a claim is an **attestation**.

An attestation is a **bounded claim about a constitutional artifact made by an attestor**. It is **not** automatically trusted, authoritative, or decision-producing. A **signature is not an attestation**, and **signature verification is not attestation validation**; **authority is not attestation**; **trust is not attestation**; a **constitution package is not an attestation**; a **CRL evaluation result is not an attestation**; and an **attestation is not a constitutional decision**. A validly signed attestation may still be **untrusted**; a structurally valid attestation may still be **authority-indeterminate**; and an identifiable attestor may still **lack authority** to make the attested claim.

This document fixes the attestation's structure (identity, attestor and attestor-authority references, subject, claim, scope, purpose, jurisdiction, validity window, and opaque evidence/package/record/manifest/signature references), its **status axes and states**, its **serialization and canonicalization expectations**, and a **three-regime failure model** — **structural invalidity** (fail clearly), **authority indeterminacy/invalidity** (RFC-0007), and **trust indeterminacy** (deferred). It defines structural validity precisely and **defers full authority and trust resolution to later RFCs**. Attestation references are **opaque in the Runtime core**: the core performs no network, filesystem, registry, database, external-service, or ambient resolution. Claim types are **descriptive** at this layer; RFC-0009 fixes no trust-policy or decision behavior for them, and no claim is self-executing.

## 4. Motivation

Phase 1 and RFC-0007/0008 give the Runtime intact artifacts, empowerment records, and portable constitutions. But constitutional practice is full of **claims about** those artifacts that are not themselves rules, authority, or decisions:

- a registrar asserts *"constitution package `P` was issued by issuer `I`"*;
- an auditor asserts *"evaluation record `R` was produced under package `P`"*;
- an authority asserts *"authority record `A` is revoked"*.

Each is a **claim by someone about something** — an attestation. Without a first-class model:

- such claims would be smuggled into metadata, signatures, or ad-hoc side channels, with no explicit attestor, subject, scope, or validity;
- consumers would be tempted to treat a **verified signature** over a claim as proof the claim is **true, authorized, or trusted** — the central confusion this RFC forecloses; and
- later authority/trust/decision layers would each invent their own claim shape.

The danger to forestall, stated plainly:

> An attestation arrives, well-formed and **signed**, asserting "package `P` is approved for purpose `Q`." A naïve consumer concludes "`P` is approved." **This inference is invalid.** The signature establishes only that some key produced the claim bytes. Whether the **attestor had authority** to approve `P` for `Q` (RFC-0007), and whether **anyone trusts** the attestor (a trust policy), are **separate questions** resolved by later layers — not by the attestation's existence or its signature.

RFC-0009 fixes the claim carrier and its references first, in isolation, so every later layer consumes one explicit, deterministic, auditable attestation model.

## 5. Scope

This document specifies:

- the **attestation structure** and its required/optional fields (§8–§18);
- **attestation identity**, the **attestor** and optional **attestor-authority** references (§9–§11);
- the **subject** (typed) and the **claim** (type/value/scope), plus declared **purpose**/**jurisdiction** and **validity window** (§12–§17);
- **evidence/package/record/manifest/signature references** as opaque handles (§18–§21);
- the **relationships and boundaries** to authority, trust, and decisioning (§22–§24);
- **attestation status axes and states** (§25);
- the **serialization** and **canonicalization** expectations, with the exact signed form **deferred** (§26, §27);
- the **three-regime failure model** and **missing/conflicting** semantics (§28, §29);
- **canonical examples** and **canonical test vectors** (§30, §31);
- **security considerations** and compatibility with Phase 1, RFC-0007, and RFC-0008 (§32–§35).

## 6. Non-goals

This document does **not** specify, and a conforming reading MUST NOT infer:

- **Allow/deny / authorization decisioning** (§24). An attestation is an input to a later decision, never a decision.
- **Enforcement.** Nothing here executes, blocks, or permits any action.
- **Final trust-policy mechanics** (§23). Whether an attestation is *accepted* is deferred to a trust-policy RFC.
- **Authority-resolution / revocation mechanics** beyond the boundary (§22). Resolving the attestor's authority, and effecting any revocation, is RFC-0007 + RFC-0011 + trust, later.
- **Key management.** No key generation/storage/loading/rotation/discovery; references only (§21, §32).
- **Retrieval of any kind.** Evidence/package/record/manifest/signature references are **opaque identifiers**; the Runtime core performs **no network retrieval, no filesystem retrieval, no registry lookup, no database lookup, no external service call, and no ambient discovery** (§18–§21, §32).
- **The exact signed payload / canonical serialized form / manifest / signature-verification mechanics.** Attestations are *expected* to be canonicalizable (§27), but the **attestation signed payload, canonicalization, manifest, and signature-verification mechanics are deferred** to later RFCs (§21, §26, §27, §36).
- **Final trust or decision semantics for claim types.** Claim types are **descriptive** here (§13); their trust/decision consequences are later layers, and no claim is self-executing.
- **Application-specific attestation formats.** The model is general and portable; domain vocabularies are referenced abstractly (§36).

## 7. Terminology

- **Attestation** — the typed, immutable object defined here: a bounded claim about a constitutional artifact, made by an attestor (§8).
- **Attestor** — the principal (RFC-0007 §9) making the claim (§10).
- **Attestor-authority reference** — a reference to the RFC-0007 authority record claimed to empower the attestor to make this claim (§11).
- **Subject** — the constitutional artifact the claim is about, named by `subject_type` + `subject_reference` (§12).
- **Claim** — the assertion itself: `claim_type` + `claim_value`, bounded by `claim_scope` (§13, §14).
- **Structural validity** — the attestation parses, carries required fields, has recognized subject/claim types, a well-formed validity window, consistent identity/subject binding, and well-formed leaves (§28, §29). It is a **gate**, distinct from lifecycle, authority, and trust.
- **Authority-indeterminate** — the attestor's authority for the claim is `indeterminate` (RFC-0007 §20) pending later resolution: structurally valid, but authority not established (§11, §22, §28).
- **Trust-indeterminate** — no trust policy has (yet) accepted the attestation (§23, §28); fully deferred.
- **Attestation validation** — the deterministic check of **structural validity only**. It is *not* signature verification, *not* authority resolution, *not* trust acceptance, and *not* decisioning.
- **As-of time** — the instant at which lifecycle status is evaluated (supplied, analogous to RFC-0002 `verification_time`); this model reads **no clock**.

---

## 8. Attestation Model Overview

An attestation is a typed, immutable data object. Minimal structure:

```json
{
  "attestation_id": "att:pkg-issued:0001",
  "attestation_version": "1",
  "canonicalization": "intentics-canonical-json/1",
  "attestor_reference": { "principal_id": "prn:attestor:registrar", "key_reference": "key:reg:2026-01" },
  "attestor_authority_reference": { "authority_id": "auth:registrar:0001", "authority_version": "1" },
  "subject_type": "constitution_package",
  "subject_reference": { "package_id": "cpkg:onboarding", "package_version": "1.0.0" },
  "claim_type": "issued_by",
  "claim_value": "prn:issuer:root",
  "claim_scope": { "domain": "constitution", "operations": ["issue"], "resources": ["cpkg:onboarding"] },
  "declared_purpose": "purpose:onboarding",
  "declared_jurisdiction": "jur:eu",
  "validity_start": "2026-01-01T00:00:00Z",
  "validity_end": "2027-01-01T00:00:00Z",
  "evidence_references": [ { "type": "manifest", "value": "manifest-pkg-0001" } ],
  "package_reference": { "package_id": "cpkg:onboarding", "package_version": "1.0.0" },
  "evaluation_record_reference": null,
  "manifest_reference": { "type": "manifest", "value": "manifest-pkg-0001" },
  "signature_reference": { "type": "signature", "value": "sig-att-0001" },
  "metadata": {}
}
```

Required-vs-optional summary:

| Field | Obligation | Notes |
|---|---|---|
| `attestation_id` | REQUIRED | stable identity (§9) |
| `attestation_version` | REQUIRED | explicit version (§9) |
| `canonicalization` | REQUIRED | policy id (§27) |
| `attestor_reference` | REQUIRED | RFC-0007 principal (§10) |
| `attestor_authority_reference` | OPTIONAL in v1 (§11, OQ-1) | RFC-0007 authority record |
| `subject_type` | REQUIRED | one of the recognized types (§12) |
| `subject_reference` | REQUIRED | typed per `subject_type` (§12) |
| `claim_type` | REQUIRED | one of the recognized types (§13) |
| `claim_value` | REQUIRED | the asserted value (§13) |
| `claim_scope` | REQUIRED | RFC-0007 scope descriptor (§14) |
| `declared_purpose` | REQUIRED | RFC-0007 purpose (§15) |
| `declared_jurisdiction` | OPTIONAL | RFC-0007 jurisdiction (§16) |
| `validity_start` / `validity_end` | OPTIONAL | RFC 3339 UTC; window (§17) |
| `evidence_references` | OPTIONAL | opaque (§18) |
| `package_reference` / `evaluation_record_reference` / `manifest_reference` / `signature_reference` | OPTIONAL | opaque (§19–§21) |
| `metadata` | OPTIONAL | string map (§28) |

## 9. Attestation Identity

- `attestation_id` — REQUIRED, a **stable**, non-empty string uniquely naming the attestation across revisions.
- `attestation_version` — REQUIRED, an **explicit**, non-empty string. `(attestation_id, attestation_version)` identifies a revision and is the unit for pinning, digesting, and signing.
- **No silent substitution / binding consistency.** Any `(attestation_id, attestation_version)` **asserted about** an attestation by an external reference, manifest, or signature MUST equal the attestation's own fields; a **mismatch is structural invalidity** (§29) — not authority- or trust-indeterminacy. This mirrors RFC-0008 §30.

## 10. Attestor Identity / Reference

- `attestor_reference` — REQUIRED, a reference to the RFC-0007 **principal** making the claim: `{ "principal_id": …, "key_reference"?: … }`.
- The attestor reference is a **claim of authorship**, not proof: it does not establish that the named principal actually produced the attestation (that is *authenticity*, established by a verified signature over the attestation, §21) nor that the principal had **authority** to make the claim (§11, §22).
- A missing `attestor_reference` makes the attestation **structurally invalid** (§28, AT-9).

## 11. Attestor Authority Reference

- `attestor_authority_reference` — **OPTIONAL in v1** (OQ-1), a reference to the RFC-0007 **authority record** claimed to empower the attestor to make *this* claim: `{ "authority_id": …, "authority_version"?: … }`. It is optional **precisely so that authority-indeterminate attestations are representable** (examples §30.4/§30.5).
- **A reference does not prove authority.** Its presence asserts *"the attestor claims authority `A` for this attestation"*; it does not establish that `A` exists, is `active`, covers the claim's scope/purpose/jurisdiction, or is untampered. **Authority validation is RFC-0007 resolution + trust, later** (§22).
- **Missing or well-formed-but-unvalidated → authority-indeterminate** (§28, AT-20/AT-21). Absence is not a structural error in v1; it means the attestor's authority is `indeterminate` (RFC-0007 §20) until a later layer resolves it. **An identifiable attestor may still lack authority to make the claim** — identity is not authority (RFC-0007 §23).
- **Structurally malformed reference → fail clearly** (§29). A reference that is not a well-formed reference object is a **structural** fault, distinct from a well-formed-but-unvalidated one.
- **Production-profile note.** Although v1 leaves this field OPTIONAL, **production profiles MAY require `attestor_authority_reference` for specific claim types, purposes, or trust contexts** (e.g. requiring it for `authority_revoked` or `approved_for_purpose` claims). Such a requirement is a **profile/policy** concern layered above this RFC; RFC-0009 neither mandates nor forbids it (OQ-1).

## 12. Attestation Subject

- `subject_type` — REQUIRED, one of the recognized types (**v1 closed set**): `constitution_package`, `evaluation_record`, `evaluation_manifest`, `authority_record`, `crl_rule_set`. An **unrecognized** subject type makes the attestation **structurally invalid** (reject-unknown; §29, AT-12).
- `subject_reference` — REQUIRED, an opaque reference **typed by `subject_type`**:
  - `constitution_package` → `{ "package_id", "package_version" }` (RFC-0008 revision);
  - `evaluation_record` → an evaluation-record reference (e.g. `{ "record_id", "trace_id" }` or a digest handle);
  - `evaluation_manifest` → a manifest reference (`{ "type": "manifest", "value" }`);
  - `authority_record` → `{ "authority_id", "authority_version"? }` (RFC-0007);
  - `crl_rule_set` → a rule-set reference/identifier.
- **Subject-binding consistency.** Where a typed reference field also appears (e.g. `package_reference` with a `constitution_package` subject), it MUST equal `subject_reference`; a mismatch is **structural invalidity** (§29), closing subject-reference and package/record substitution (§32).
- A missing `subject_type` or `subject_reference` makes the attestation **structurally invalid** (§28, AT-10/AT-11).
- The subject reference is **opaque**: the Runtime core does not dereference it (§6).

## 13. Attestation Claim

- `claim_type` — REQUIRED, one of the recognized types (**v1 closed set**): `issued_by`, `approved_for_purpose`, `evaluated_under`, `conforms_to_package`, `supersedes`, `revokes`, `authority_granted`, `authority_revoked`, `authority_suspended`. An **unrecognized** claim type makes the attestation **structurally invalid** (reject-unknown; §29, AT-15).
- `claim_value` — REQUIRED, the asserted value (a string, or a structured value appropriate to the claim — e.g. a principal id for `issued_by`, a purpose id for `approved_for_purpose`, a package revision for `conforms_to_package`, an authority reference for `authority_revoked`). A missing `claim_value` makes the attestation **structurally invalid** (§28, AT-14).
- **Claim types are descriptive and non-self-executing.** RFC-0009 fixes the *vocabulary and structure* of claims; it does **NOT** define their **trust-policy** or **constitutional-decision** consequences, and **no claim executes itself**. In particular, an **`authority_revoked` attestation records an assertion that an authority was revoked; it does not itself revoke authority.** Actual revocation semantics — whether, when, and how a revocation takes effect — belong to **authority-resolution / revocation RFC work (RFC-0007 / RFC-0011)** (§24, §29, OQ-4). The same holds for `authority_granted`, `authority_suspended`, `revokes`, and `supersedes`: each is a recorded claim, never an effecting action.
- A **namespaced extension** mechanism for domain-specific claim types is **deferred to a later RFC** (OQ-5); until then the vocabulary is closed and reject-unknown applies.

## 14. Attestation Scope

- `claim_scope` — REQUIRED, an RFC-0007 **scope descriptor** (`{ "domain", "operations", "resources" }`, §12 of RFC-0007) bounding what the claim covers. Scope matching (containment, with `"*"` wildcard) is defined by RFC-0007 and applied by later layers, not here.
- Scope makes an attestation's reach **explicit and bounded**: a claim is never open-ended. A later layer checks the attestor's authority scope against `claim_scope` (RFC-0007 §12) before giving the claim any weight.

## 15. Attestation Purpose

- `declared_purpose` — REQUIRED, an RFC-0007 **purpose** identifier stating the constitutional purpose for which the claim is made (`"purpose:onboarding"`). A missing `declared_purpose` makes the attestation **structurally invalid** (§28, AT-16).
- Purpose is the claim's **self-declaration**; it is matched against the attestor's authority `purposes` and any demand purpose by later layers (RFC-0007 §13). Declaring a purpose does not grant authority for it.

## 16. Attestation Jurisdiction

- `declared_jurisdiction` — OPTIONAL, an RFC-0007 **jurisdiction** token (free-form/opaque in v1; structured model deferred, OQ-8). When present it declares the domain in which the claim is made; when omitted, the attestation makes **no jurisdiction claim** (not `"jur:global"`, not fabricated).

## 17. Attestation Validity Window

- `validity_start` / `validity_end` — OPTIONAL, RFC 3339 UTC strings. When present they bound the claim's currency.
- **Well-formedness is structural.** A malformed timestamp (§28, AT-17) or `validity_end` **before** `validity_start` (§29, AT-18) makes the attestation **structurally invalid**.
- **Currency is lifecycle status** (§25.2), evaluated against a supplied **as-of time**: within `[validity_start, validity_end)` → temporally current; at/after `validity_end` → `expired`; before `validity_start` → not-yet-current, reported as `indeterminate` (reason `not_yet_valid`; no `pending` state, mirroring RFC-0007 §18); an **indeterminate/absent as-of time** for a window-bearing attestation → lifecycle `indeterminate`. Absent bounds are unconstrained. The model reads **no clock**.
- Whether validity windows are **mandatory for production** is an open question (§36, OQ-7).

## 18. Attestation Evidence References

- `evidence_references` — OPTIONAL, a list of opaque references `{ "type": <opaque>, "value": <opaque> }` to artifacts supporting the claim (a manifest, digest, signature, external evidence).
- References only: presence asserts nothing about the referenced artifact's validity, and the Runtime core does not dereference them (§6). They let a later layer *locate* supporting material.

## 19. Attestation Package Relationship

- `package_reference` — OPTIONAL, an opaque RFC-0008 package revision reference `{ "package_id", "package_version" }`.
- An attestation **about** a package (subject `constitution_package`) or **referencing** one is not the package and confers nothing on it. **A constitution package is not an attestation**, and an attestation does not make a package authorized, trusted, or legitimate (RFC-0008 §23–§27). Where both `subject_reference` (of a `constitution_package` subject) and `package_reference` appear, they MUST agree (§12, §29).

## 20. Attestation Evaluation-Record Relationship

- `evaluation_record_reference` — OPTIONAL, an opaque reference to a Phase-1 evaluation record.
- An attestation **binding** a record to a package (e.g. `evaluated_under`, `conforms_to_package`) records a *claim* about provenance; it is **not** the record and **not** the record's verdicts. **A CRL evaluation result is not an attestation**, and an attestation neither produces nor overrides evaluation verdicts (§24).

## 21. Attestation Manifest / Signature Relationship

- `manifest_reference` / `signature_reference` — OPTIONAL, opaque references to a manifest describing the attestation's provenance and to a **detached** signature over the attestation.
- **Signatures are detached/referenced, not embedded** (mirroring RFC-0008 §22): an attestation references its signature; it does not carry it inline.
- **RFC-0009 defines no attestation signed payload, no attestation canonicalization, no attestation manifest, and no signature-verification mechanics.** What bytes a signature covers, under which canonicalization policy, in what manifest, and how it is verified are **deferred to later RFCs** (§26, §27, OQ-2/OQ-3). Until then, manifest/signature references are provenance handles only.
- **A signature is not an attestation, and signature verification is not attestation validation.** Even a *verified* signature over an attestation establishes only that some key produced the attestation bytes — **cryptographic possession or control** (RFC-0007 §23). It does **not** establish that the claim is **true**, that the attestor had **authority**, or that anyone **trusts** it. **A validly signed attestation may still be untrusted** (§23) and authority-indeterminate (§22). Signature verification, if performed, is Phase 1's, out of band, supplied as a fact — never performed here.

---

## 22. Attestation Authority Relationship

**Authority is not attestation.** An attestation *claims*; it does not *empower*. The attestor's authority to make the claim is established only by **RFC-0007 authority resolution** over admitted authority material, combined with a later **trust policy** (§23):

- an attestation with a **well-formed but unvalidated** (or **missing**, in v1) `attestor_authority_reference` is **authority-indeterminate** (RFC-0007 §20; AT-20/AT-21) — structurally valid, authority not established;
- an attestation whose attestor-authority later resolves to `revoked`/`suspended`/`expired`/`indeterminate` inherits that status per RFC-0007 §20.3 — **never** upgraded to authorized here;
- **an identifiable attestor may still lack authority** for the claim (RFC-0007 §23): identity ≠ authority.

This model makes the authority claim **explicit and referenceable**; establishing it is out of scope.

## 23. Attestation Trust-Policy Relationship

**Trust is not attestation.** A trust policy (a later RFC) decides which attestors/attestations are believed, and with what weight. An attestation's existence, well-formedness, or even valid signature confers **no trust**:

- a **validly signed** attestation may still be **untrusted** (§21);
- **trust-indeterminate** is the default: no trust policy has accepted the attestation (§28);
- **attestation-trust confusion** (§32) — treating an attestation as believed because it is well-formed or signed — is exactly the error this boundary forecloses.

RFC-0009 defines **no** final trust-policy mechanics; it only exposes the claim and its references for a trust layer to weigh.

## 24. Attestation Decisioning Relationship

**An attestation is not a constitutional decision.** Even a fully valid, authorized, trusted attestation is a *recorded claim*, not an allow/deny/authorize/legitimacy outcome. Constitutional decisioning — composing attestations, authority status (RFC-0007), trust, evaluation verdicts (RFC-0005), and integrity (Phase 1) into a decision — is a **later phase, out of scope** (§6). A claim is **never self-executing** (§13): an `authority_revoked` attestation does not, by itself, revoke anything; it records that someone asserts revocation, awaiting authority-resolution / revocation work (RFC-0007 / RFC-0011) and trust.

---

## 25. Attestation Status States

An attestation is reported along **four orthogonal axes**, each consumed by later layers. Conflating them is the family of confusions §32 forecloses. **No axis may be silently promoted from another.**

### 25.1 Structural validity (a gate)

`valid` | `invalid`. Structural validity is a **gate** — **not** trust, **not** authority, **not** decisioning. `invalid` = **fail clearly** (regime 1, §28/§29): a malformed attestation is rejected loudly and none of the axes below are reported for it. `valid` means only that the attestation is well-formed; it implies nothing about lifecycle currency, authority, or trust. All axes below assume structural validity.

### 25.2 Attestation lifecycle status (owned by this RFC)

The currency of the claim **as a claim**, under a supplied as-of time and explicit withdrawal/supersession signals — **not** trust, **not** authority:

| Status | Meaning |
|---|---|
| `active` | Structurally valid, within its validity window (or unbounded), not withdrawn, not superseded. |
| `expired` | Past `validity_end` (§17). |
| `withdrawn` | Determinately withdrawn by the attestor or by a `revokes`/withdrawal signal (explicit). |
| `superseded` | Replaced by a newer attestation version/claim (explicit signal). |
| `indeterminate` | Currency cannot be determined: indeterminate/absent as-of time for a window-bearing attestation, not-yet-valid window, or unresolved lifecycle signal. |

Lifecycle precedence (highest wins), mirroring RFC-0007 §20.3:

```
withdrawn  ►  superseded  ►  expired  ►  indeterminate  ►  active
```

**This precedence resolves ONLY the attestation lifecycle axis.** It does **not** resolve the attestor-authority axis (§25.3, RFC-0007) and does **not** resolve the trust axis (§25.4). A later layer combines the axes under their own rules; lifecycle precedence never speaks for authority or trust.

`active` lifecycle status means **only** that the claim currently holds as an unwithdrawn, in-window, structurally valid claim. It does **not** mean the attestor had authority, nor that anyone trusts the claim.

**A `withdrawn` (or `superseded`) attestation is not a revocation of the underlying artifact.** Lifecycle status governs the **claim**, never its **subject**: withdrawing an attestation means *the claim has been withdrawn* — it does **not** itself revoke, suspend, replace, or otherwise alter the underlying authority record, constitution package, CRL rule set, evaluation record, or any constitutional artifact the claim was about. (Actual revocation of a subject is authority-resolution / revocation work, not a lifecycle transition of a claim about it; §24, OQ-4.)

### 25.3 Attestor-authority status (RFC-0007; resolved later)

The RFC-0007 status of the attestor's authority for the claim: `active`/`expired`/`revoked`/`suspended`/`indeterminate`, under RFC-0007 precedence. **Default `indeterminate`** in v1 (missing/unvalidated reference). Resolved by a later authority layer, never here.

### 25.4 Trust status (deferred)

Whether a trust policy has accepted the attestation. **Fully deferred** (§23); default **trust-indeterminate**. RFC-0009 defines no trust states beyond naming the axis.

**Orthogonality is required.** An attestation may be lifecycle-`active`, authority-`indeterminate`, and trust-`indeterminate` simultaneously (canonical example §30.5) — that is a structurally valid, current claim whose authority and trust are simply not yet established.

## 26. Attestation Serialization Model

An attestation is a typed, immutable data object with **explicit** serialization (a `to_dict()`-style form; no hidden state).

- Leaves are **string / boolean / array / nested-object**; there is **no null-as-value** — absence is **omission** (matching RFC-0006 §7.1, RFC-0007 §29, RFC-0008 §28). (Illustrative `null` fields are omitted from the canonical form.)
- **Composed sub-objects reuse their accepted shapes**: `attestor_reference` / `attestor_authority_reference` use RFC-0007 principal/authority-reference shapes; `claim_scope` uses the RFC-0007 scope descriptor; typed `subject_reference`s use RFC-0007/RFC-0008 reference shapes.

## 27. Attestation Canonicalization Expectations

- An attestation carries a `canonicalization` policy id (§8). Attestations are **expected to be canonicalizable** — the RECOMMENDED expectation is UTF-8 canonical JSON with **recursively sorted object keys**, **stable compact separators**, **no null values**, and **significant array order** (e.g. `evidence_references`), consistent with RFC-0001 D-2 (RFC 8785 JCS) / the Phase 1 `intentics-canonical-json/1` policy.
- **RFC-0009 does not fix the attestation signed payload, canonicalization policy, manifest, or signature-verification mechanics.** These are **deferred** to a later **attestation-canonicalization / attestation-manifest RFC** (§21, §26, §36, OQ-2/OQ-3). This RFC states only the *expectation* of deterministic canonicalizability so that digest/signature references can be meaningful; it does **not** fix the normative bytes a signature is computed over, nor how such a signature is verified. Whatever that later RFC fixes MUST preserve determinism and MUST make **signing/verifying an attestation establish authenticity, not the claim's truth, authority, or trust** (§21).

## 28. Missing Material Semantics (the three-regime failure model)

RFC-0009 separates **three failure regimes**. It fixes regime 1 precisely and **defers** the resolution behavior of regimes 2 and 3 to later RFCs.

**Regime 1 — Structural invalidity → fail clearly (defined in RFC-0009).** A missing required field — `attestation_id` (AT-7), `attestation_version` (AT-8), `attestor_reference` (AT-9), `subject_type` (AT-10), `subject_reference` (AT-11), `claim_type` (AT-13), `claim_value` (AT-14), `claim_scope`, `declared_purpose` (AT-16), or `canonicalization` — an **unsupported** `subject_type` (AT-12) or `claim_type` (AT-15), a **malformed validity window** (AT-17) or `validity_end` before `validity_start` (AT-18), a **binding mismatch** (identity or subject; §29), a **malformed reference object**, or **non-string metadata** (AT-23) makes the attestation **structurally invalid**. Structure is rejected loudly, never repaired, never inferred from application context (confused-deputy, §32). This mirrors RFC-0005 §17 / RFC-0006 EP-5 / RFC-0008 §31–§32.

**Regime 2 — Authority indeterminacy/invalidity → deferred to authority resolution.** A **missing** (v1) or **well-formed-but-unvalidated** `attestor_authority_reference`, or an attestor authority that resolves to `expired`/`revoked`/`suspended`/`indeterminate`, yields the corresponding **RFC-0007 authority status** on the authority axis (§25.3) — **default `indeterminate`**. Resolution is **deferred to a later authority-resolution RFC** (RFC-0007 / RFC-0011); it is **never guessed** and never silently upgraded to authorized.

**Regime 3 — Trust indeterminacy/invalidity → deferred to trust policy.** A structurally valid, possibly authorized attestation whose **trust policy has not (yet) accepted it** is **trust-indeterminate** (§23, §25.4). RFC-0009 defines no trust acceptance; the default is unaccepted, and it is **never** treated as accepted by default. Resolution is **deferred to a later trust-policy RFC**.

**Missing is never guessed.** Absent optional fields are absent; absent required structure fails; absent authority is `indeterminate`; absent trust is unaccepted. No default manufactures a claim, authority, purpose, jurisdiction, or trust.

## 29. Conflicting Attestation Semantics

Attestations may **conflict**: two attestations making contradictory claims about the same subject (e.g. one `authority_granted` and one `authority_revoked` for the same `authority_record`; or two `conforms_to_package` naming different packages for the same record).

- **Each attestation's structural validity is independent**: a conflict does not make either attestation structurally invalid.
- **RFC-0009 does not resolve conflicts.** It **surfaces** them as a deferred condition for later layers. **How** conflicting attestations are resolved — by **authority precedence** (RFC-0007), **trust policy**, **timestamp**, **package/attestation version**, or **later decision semantics** — is explicitly an open question (§36, OQ-6). Until a later RFC fixes it, a conflict is reported, **never guessed**, and never resolved toward the more permissive claim.
- **A claim is not self-executing** (§13, §24): an `authority_revoked` attestation conflicting with an `authority_granted` one does not, by itself, revoke or grant — both are recorded assertions awaiting authority-resolution / revocation and trust work. (Whether revocation should be modeled as an attestation at all, versus an RFC-0007 authority record/fact resolved by RFC-0011, is OQ-4.)

---

## 30. Canonical Examples

*(Illustrative data; `null`/omitted fields follow §26. As-of time `t = 2026-07-07T00:00:00Z` where lifecycle is discussed.)*

### 30.1 Package issued by a named issuer

```json
{
  "attestation_id": "att:issued:0001", "attestation_version": "1",
  "canonicalization": "intentics-canonical-json/1",
  "attestor_reference": { "principal_id": "prn:attestor:registrar" },
  "subject_type": "constitution_package",
  "subject_reference": { "package_id": "cpkg:onboarding", "package_version": "1.0.0" },
  "claim_type": "issued_by", "claim_value": "prn:issuer:root",
  "claim_scope": { "domain": "constitution", "operations": ["issue"], "resources": ["cpkg:onboarding"] },
  "declared_purpose": "purpose:onboarding",
  "metadata": {}
}
```
Structurally `valid` (AT-1/AT-2); lifecycle `active` (no window); **authority-indeterminate** (no `attestor_authority_reference`); trust-indeterminate.

### 30.2 Package approved for a declared purpose

As §30.1 with `"claim_type": "approved_for_purpose"`, `"claim_value": "purpose:onboarding"`. A *claim* of approval — not an approval decision (§24). Authorized/trusted only after later resolution.

### 30.3 Binding an evaluation record to a package

```json
{
  "attestation_id": "att:evaluated:0003", "attestation_version": "1",
  "canonicalization": "intentics-canonical-json/1",
  "attestor_reference": { "principal_id": "prn:attestor:auditor" },
  "subject_type": "evaluation_record",
  "subject_reference": { "record_id": "rec-1", "trace_id": "req-1" },
  "claim_type": "conforms_to_package",
  "claim_value": { "package_id": "cpkg:onboarding", "package_version": "1.0.0" },
  "claim_scope": { "domain": "evaluation", "operations": ["bind"], "resources": ["rec-1"] },
  "declared_purpose": "purpose:audit",
  "package_reference": { "package_id": "cpkg:onboarding", "package_version": "1.0.0" },
  "metadata": {}
}
```
Structurally `valid` (AT-3); binds record→package as a *claim* about provenance, not a verdict (§20).

### 30.4 Signed attestation, signature verifies, attestor authority unvalidated

As §30.1 plus `"signature_reference": { "type": "signature", "value": "sig-att-0001" }` and an out-of-band `verified = true`. The attestation is **authentic** but its attestor authority is **indeterminate** (AT-19/AT-21). Signature ✓, authority ✗ (§21, §22).

### 30.5 Structurally valid but authority-indeterminate

§30.1 exactly: no `attestor_authority_reference`. Structural `valid`; lifecycle `active`; authority `indeterminate`; trust `indeterminate` (AT-20). The orthogonality case (§25.4).

### 30.6 Structurally invalid — missing `subject_reference`

§30.1 with `subject_reference` omitted → **structurally invalid** (AT-11), rejected loudly (§28).

### 30.7 Claim of authority revocation

```json
{
  "attestation_id": "att:revoke:0007", "attestation_version": "1",
  "canonicalization": "intentics-canonical-json/1",
  "attestor_reference": { "principal_id": "prn:attestor:root" },
  "attestor_authority_reference": { "authority_id": "auth:root:0001", "authority_version": "1" },
  "subject_type": "authority_record",
  "subject_reference": { "authority_id": "auth:deleg:0004", "authority_version": "1" },
  "claim_type": "authority_revoked",
  "claim_value": { "authority_id": "auth:deleg:0004" },
  "claim_scope": { "domain": "authority", "operations": ["revoke"], "resources": ["auth:deleg:0004"] },
  "declared_purpose": "purpose:governance",
  "metadata": {}
}
```
A **recorded assertion** of revocation — **not self-executing** (§13, §24). It does **not** itself revoke `auth:deleg:0004`; whether revocation takes effect is authority-resolution / revocation work (RFC-0007 / RFC-0011) plus trust. Whether revocation should even be an attestation vs. an RFC-0007 authority fact is OQ-4.

### 30.8 Two conflicting attestations

`att:grant:0008a` claims `authority_granted` for `auth:deleg:0004`; `att:revoke:0008b` claims `authority_revoked` for the same record. **Both structurally valid**; the conflict is **surfaced, not resolved** (§29) — later authority-precedence/trust/timestamp/version/decision logic decides (OQ-6). Neither claim self-executes; never guessed (AT-24).

## 31. Canonical Test Vectors

"Structural" = attestation validation (structure only, the gate). "Authority"/"Trust" note the later-layer axes. These vectors are **normative expectations**.

| Vec | Scenario | Structural | Authority / Trust (later) |
|---|---|---|---|
| **AT-1** | Valid minimal attestation | valid | indeterminate / indeterminate |
| **AT-2** | Valid, `constitution_package` subject | valid | indeterminate / indeterminate |
| **AT-3** | Valid, `evaluation_record` subject | valid | indeterminate / indeterminate |
| **AT-4** | Valid, `evaluation_manifest` subject | valid | indeterminate / indeterminate |
| **AT-5** | Valid, `authority_record` subject | valid | indeterminate / indeterminate |
| **AT-6** | Valid, `crl_rule_set` subject | valid | indeterminate / indeterminate |
| **AT-7** | Missing `attestation_id` | **invalid** | n/a |
| **AT-8** | Missing `attestation_version` | **invalid** | n/a |
| **AT-9** | Missing `attestor_reference` | **invalid** | n/a |
| **AT-10** | Missing `subject_type` | **invalid** | n/a |
| **AT-11** | Missing `subject_reference` | **invalid** | n/a |
| **AT-12** | Unsupported `subject_type` | **invalid** (reject-unknown) | n/a |
| **AT-13** | Missing `claim_type` | **invalid** | n/a |
| **AT-14** | Missing `claim_value` | **invalid** | n/a |
| **AT-15** | Unsupported `claim_type` | **invalid** (reject-unknown) | n/a |
| **AT-16** | Missing `declared_purpose` | **invalid** | n/a |
| **AT-17** | Malformed validity window | **invalid** | n/a |
| **AT-18** | `validity_end` before `validity_start` | **invalid** | n/a |
| **AT-19** | Signature reference present but not verified | valid | indeterminate / indeterminate (authenticity unproven) |
| **AT-20** | Authority reference missing | valid | **indeterminate** / indeterminate |
| **AT-21** | Authority reference present but not resolved | valid | **indeterminate** / indeterminate |
| **AT-22** | Metadata valid (string map) | valid | indeterminate / indeterminate |
| **AT-23** | Metadata invalid (non-string value) | **invalid** | n/a |
| **AT-24** | Conflicting attestations present | each valid | conflict **deferred** (§29) |

Notes: AT-19/AT-20/AT-21 confirm signature presence, missing authority, and unresolved authority never upgrade the authority/trust axes beyond `indeterminate`. AT-12/AT-15 confirm reject-unknown for subject/claim types. AT-24 confirms conflicts are surfaced, not guessed, and no claim self-executes.

## 32. Security Considerations

- **Signature–attestation confusion.** A signature is not an attestation, and verifying a signature is not validating an attestation (§21). A verified signature proves authorship of bytes, not the truth/authority/trust of the claim.
- **Attestation–authority confusion.** An attestation is a claim, not empowerment (§22). An identifiable (even signed) attestor may lack authority; authority is resolved by RFC-0007, later.
- **Attestation–trust confusion.** A validly signed attestation may be untrusted (§23). Well-formedness/signature confer no trust.
- **Attestation–decision confusion.** An attestation is not a decision and is never self-executing (§24); an `authority_revoked` claim does not revoke by itself.
- **Claim smuggling through metadata.** Metadata is non-authoritative string-only provenance (§28); a consumer MUST derive no claim/authority/trust/decision signal from it. The *claim* lives in `claim_type`/`claim_value`/`claim_scope`, nowhere else.
- **Unsupported claim/subject types.** Reject-unknown (§29) prevents smuggling obligations via unrecognized claim or subject types; they fail clearly, never silently ignored.
- **Subject-reference substitution.** `subject_type`+`subject_reference` are required and typed, and any typed reference field (e.g. `package_reference`) MUST agree with `subject_reference` (§12); mismatch is structural invalidity.
- **Package substitution.** A `constitution_package` subject binds an exact RFC-0008 `(package_id, package_version)` (§12, §19); no silent substitution.
- **Evaluation-record substitution.** An `evaluation_record` subject binds an explicit record reference (§12, §20); a claim cannot be re-pointed to a different record silently.
- **Manifest/signature misbinding.** Manifest/signature references are opaque and detached (§21); the binding-consistency rule (§9) rejects any asserted identity that disagrees with the attestation's own fields.
- **Replayed attestations.** `(attestation_id, attestation_version)` plus manifest/digest references give a stable identity for detecting reuse; freshness is an as-of/lifecycle and later-layer concern (§17, §25), and the model embeds no clock.
- **Stale attestations.** Validity windows (§17) let a consumer detect `expired` claims via lifecycle status; an expired claim is never `active`.
- **Revoked authority claiming active status.** The authority axis is RFC-0007's, under precedence `revoked ► suspended ► expired ► indeterminate ► active` (§25.3); a determinate `revoked` attestor-authority can never be reported as `active`, and a claim cannot self-assert its attestor's authority (§13, §22).
- **Conflicting attestations.** Surfaced, not guessed (§29); resolution is deferred (OQ-6), never resolved toward the more permissive claim, and no claim self-executes.
- **Confused-deputy risk.** Subject/claim/authority are explicit and never inferred from application context (§28); a consumer cannot be tricked into supplying or assuming a claim the attestation did not carry.
- **Jurisdiction misbinding.** Jurisdiction is an explicit, dedicated field (§16); omission is not `global` and is not fabricated.
- **Purpose misbinding.** Purpose is explicit and required (§15); a claim cannot be repurposed by inference.
- **Opaque reference ambiguity.** All references are opaque and unresolved in core (§6, §18–§21); the core dereferences nothing (network/filesystem/registry/database/external/ambient), so a hostile target cannot be reached during attestation handling.
- **Why network retrieval is out of scope.** Online/ambient resolution introduces non-determinism, fetch-time attack surface, TOCTOU, and dependency confusion — antithetical to a deterministic, auditable, offline-reproducible substrate. Resolution, if ever, is a dedicated later RFC (OQ-9).
- **Why key management is out of scope.** Principals carry key *references* only (§10); no keys are generated, stored, or handled here, so attestations are safe to share/log/transmit, and no secret can leak through the model.

## 33. Compatibility with the Phase 1 Integrity Substrate

- **Reuses, does not modify, Phase 1.** Attestations compose the substrate's serialization conventions (§26) and are *expected* to be digestible/manifestable/signable via Phase 1 machinery — though the authoritative signed form and verification mechanics are deferred (§27). No Phase 1 module is altered.
- **Consumes Phase 1 outputs as references only.** Manifest/digest/signature references (§18–§21) are opaque; verification, if performed, is done out of band and supplied as a fact — never performed here.
- **Preserves the honesty invariant.** Structural rejection (missing/unsupported/malformed/binding-mismatch → fail clearly) mirrors RFC-0005 §17 / RFC-0006 EP-5 / RFC-0008; authority/trust indeterminacy mirrors RFC-0007 §27 / RFC-0008 §31. The substrate never guessed; neither does the attestation model.
- **Purity parity.** Attestation validation is a pure, clock-free, I/O-free structural check over the attestation's own bytes; any operational timestamping belongs to a construction layer, not to validation.

## 34. Compatibility with the RFC-0007 Authority Model

- **References, not embeddings.** Attestations reference RFC-0007 principals (`attestor_reference`) and authority records (`attestor_authority_reference`, `authority_record` subjects); they do not embed authority records.
- **Status inheritance.** The attestor-authority axis (§25.3) is exactly RFC-0007's status set and precedence; RFC-0009 never computes it — it makes the reference explicit so RFC-0007 resolution + trust can.
- **Indeterminate by default.** An attestation establishes **no** authority; absent resolution its authority axis is `indeterminate` (§22), consistent with RFC-0007's never-guess rule.
- **Scope/purpose/jurisdiction alignment.** `claim_scope`/`declared_purpose`/`declared_jurisdiction` use RFC-0007 vocabularies (§14–§16) so a later layer can check the attestor's authority coverage (RFC-0007 §12–§15) against the claim.
- **Revocation belongs to authority work.** An `authority_revoked` claim is a recorded assertion (§13, §29); actual revocation semantics are RFC-0007 / RFC-0011, not this RFC (OQ-4).

## 35. Compatibility with the RFC-0008 Constitution Package Model

- **Packages are subjects/references, not attestations.** A `constitution_package` subject or `package_reference` binds an exact RFC-0008 `(package_id, package_version)` (§12, §19); RFC-0008's no-silent-substitution rule is honored via subject-binding consistency (§12, §29).
- **Complementary, orthogonal validity.** RFC-0008 package validity is *structural*; an attestation's authority/trust are *semantic* and resolved later. An attestation does not make a package authorized, trusted, or legitimate (RFC-0008 §23–§27), and a package is not an attestation.
- **Shared discipline.** Reject-unknown, fail-clearly structure, authority-indeterminacy, detached/referenced signatures, and no-core-resolution of opaque references are consistent across RFC-0008 and RFC-0009.

## 36. Open Questions

- **OQ-1 — `attestor_authority_reference` required in production profiles?** v1 keeps it **OPTIONAL** (§11), so authority-indeterminate attestations are representable (examples §30.4/§30.5). Should **production profiles require it** for specific claim types, purposes, or trust contexts (§11 production-profile note)? **(Open.)**
- **OQ-2 — Dedicated attestation-canonicalization RFC?** Does canonical attestation serialization (and the exact signed payload/manifest) deserve its **own RFC** (§26, §27), as with the package-serialization question (RFC-0008 OQ-5)? **(Open.)**
- **OQ-3 — Signature pattern.** Should attestation signatures use the **Phase 1 signature-object pattern** (`EvaluationManifestSignature`-style) or a **new attestation-specific** signature pattern (§21)? **(Open.)**
- **OQ-4 — Revocation as attestation vs. authority record.** Should revocation claims (`authority_revoked`, `revokes`) **remain attestations** (as here, descriptively) or **become authority records/facts** in future **authority-resolution work (RFC-0007 / RFC-0011)** (§13, §29, §30.7)? **(Open.)**
- **OQ-5 — Closed vs. namespaced-extensible `claim_type`.** Should `claim_type` **remain closed** (reject-unknown, §13) or later **allow namespaced extensions** for domain claims? **(Open.)**
- **OQ-6 — Conflict resolution basis.** How should conflicting attestations be resolved — by **authority precedence**, **trust policy**, **timestamp**, **package/attestation version**, or **later decision semantics** (§29)? RFC-0009 defers this entirely. **(Open.)**
- **OQ-7 — Mandatory validity windows for production.** Should `validity_start`/`validity_end` be **mandatory in production** deployments (§17), so every claim is time-bounded? **(Open.)**
- **OQ-8 — Jurisdiction: free-form vs. structured.** Should `declared_jurisdiction` remain **free-form** (§16) or become a **structured model**, aligned with RFC-0007 OQ-4 / RFC-0008 OQ-8? **(Open.)**
- **OQ-9 — Core reference resolution.** Should attestation references **ever be resolvable by the Runtime core**? **Current v1 recommendation is no** (§6, §32); resolution, if ever, lives in adapters/higher-level management and needs a dedicated retrieval RFC. **(Open.)**

---

*End of RFC-0009 v0.2 (Draft — for CTO architecture review). No implementation; no repository changes.*
