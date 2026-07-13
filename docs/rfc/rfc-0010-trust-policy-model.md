# RFC-0010: Trust Policy Model

| | |
|---|---|
| **RFC** | 0010 |
| **Title** | Trust Policy Model |
| **Category** | Standards Track (Normative) |
| **Status** | **Draft** (for CTO architecture review) |
| **Version** | 0.2 (Draft) |
| **Date** | 2026-07-07 |
| **Editor** | Intentics Runtime — Specification Editor |
| **Applies to** | Intentics Runtime; Phase 2 Authority + Attestation Layer |
| **Depends on** | RFC-0001, RFC-0002 (v1.0); RFC-0003 (v1.2); RFC-0004 (v1.1); RFC-0005 (v1.1); RFC-0006 (v1.0) — Accepted; RFC-0007 (v0.2), RFC-0008 (v0.3), RFC-0009 (v0.2) — Draft; Phase 1 integrity substrate (v1.0.0) |
| **Resolves** | Opens the trust-policy model; resolves nothing prior |
| **Forward references** | RFC-0011 *Authority Resolution and Revocation*; a trust-policy-evaluator RFC; a possible trust-policy-canonicalization / manifest RFC (§30, §31, §41) |

## Status of This Memo

This document is a **normative specification draft**. It defines the **Trust Policy Model**: how the Runtime **represents** explicit trust policy over authorities, attestations, signatures, packages, and evaluation artifacts, and the **semantics** by which a future trust-policy evaluator would apply it.

This is a **design specification only**. It contains no implementation, and (per repository doctrine) **no Runtime source is created or modified by this RFC**. It defines the **model and semantics only** and **does not implement a trust evaluator**. The JSON shown is the policy's **data** form, not pseudocode.

**Revision note (v0.2).** This revision applies the CTO architecture rulings on v0.1. It keeps the **filter-vs-grant asymmetry** and makes it exact: the **closed accepted filters** are `accepted_purposes`, `accepted_jurisdictions`, `accepted_subject_types`, `accepted_claim_types`, and `scope_constraints` — a *present* value **inside** continues evaluation, a *present* value **outside** produces **`not_trusted`**, and *missing* filter material produces **`indeterminate`** unless it is structurally invalid; the **positive trust grants** are `trust_anchors`, `trusted_issuers`, `trusted_attestors`, and `trusted_authority_references` — a matching grant may establish trust (all other required conditions satisfied), and **absence of a positive grant produces `indeterminate`, not `not_trusted`**; nothing is trusted by default. Precedence stays `not_trusted ► indeterminate ► trusted`. Required-condition semantics stay (present-and-failing → `not_trusted`; missing/unresolved → `indeterminate`). **v1 defines no negative trust anchors, deny lists, or explicit distrust records** (§22). Accordingly, a **signature that verifies but whose signer is not a positive trust grant is `indeterminate`** (not `not_trusted`), while a **required signature verification that determinately fails is `not_trusted`** (§27). Canonical examples and test vectors are updated.

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**, **SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **MAY**, and **OPTIONAL** are to be interpreted as described in RFC 2119.

*(The 41 required sections are numbered as commissioned. Sections 1–3 are the front matter — Title, Status, Abstract — carried in the header table, this memo, and the Abstract respectively; the substantive body is numbered 4–41.)*

## 3. Abstract

The substrate can prove integrity (Phase 1), represent empowerment (RFC-0007), bundle constitutions (RFC-0008), and record claims (RFC-0009). None of those, by itself, answers the question a deployment must ultimately answer: **do we believe this?** A cryptographically valid signature, a structurally valid package, an `active` authority record, or a well-formed attestation is **not automatically trusted**. **Trust is not inherent; it is configured, scoped, contextual, and purpose-bound.**

This document defines the **trust policy**: an explicit, versioned, inspectable object naming the **trust anchors**, **trusted issuers/attestors/authority references**, and the **accepted purposes/jurisdictions/subject-types/claim-types/scopes** and **required conditions** (signature verification, authority status, attestation lifecycle status) under which a **trust context** accepts a subject or claim. It fixes the **trust status states** (`trusted`, `not_trusted`, `indeterminate`) and their **precedence** (`not_trusted ► indeterminate ► trusted`), the **input model** a future evaluator would consume, the **output** it would produce, a **four-regime failure model**, and the **boundaries** to authority, attestation, signature, package, evaluation, and decisioning.

**Trust is none of those things.** Trust is not identity, signature verification, authority, attestation, package validity, CRL evaluation, or constitutional decisioning. **Trust acceptance does not allow, deny, authorize, enforce, escalate, or decide.** A trusted attestation may still fail constitutional decisioning later; a trusted authority chain may still be outside the request's purpose/scope/jurisdiction; and a trust policy may accept one claim type and reject another from the same attestor. Trust references are **opaque in the Runtime core**: the core performs no network, filesystem, registry, database, external-service, or ambient resolution. This RFC defines the model and semantics; it **does not implement an evaluator**.

## 4. Motivation

By RFC-0009 the Runtime can carry intact artifacts, empowerment records, portable constitutions, and bounded claims. But every one of those can be **well-formed and still not believed**. A signature verifies — so what? An attestation is structurally valid — by whom, and do we accept them? An authority record is `active` — but is its root one we recognize, for this purpose, in this jurisdiction?

Without an explicit trust model:

- deployments would hard-code "who we believe" implicitly, unauditable and unportable;
- consumers would slide from *"signature verified"* or *"authority active"* or *"attestation valid"* straight to *"therefore trusted"* — the exact confusions this RFC forecloses; and
- the eventual decision layer would have no explicit, scoped notion of acceptance to consume.

The danger to forestall, stated plainly:

> An attestation is structurally valid, its signature verifies, and it references an `active` authority. A naïve consumer concludes "trusted." **This inference is invalid.** Structural validity is RFC-0009's; signature verification is Phase 1's; authority status is RFC-0007's. **Whether *this deployment* accepts *this attestor* for *this claim* in *this context and purpose*** is a **separate, explicit, configured** question — trust policy — resolved here (as a model) and by a later evaluator (as a computation). Nothing is trusted by default.

RFC-0010 fixes the trust-policy carrier and its semantics first, in isolation, so a future evaluator and the eventual decision layer consume one explicit, deterministic, auditable model.

## 5. Scope

This document specifies:

- the **trust policy structure** and its required/optional fields (§8–§19);
- the **trust context**, **trust subjects**, **trust anchors**, and trusted **issuers/attestors/authority references** (§9–§14);
- **accepted purposes/jurisdictions/subject-types/claim-types**, **scope constraints**, and **required conditions** (§15–§19);
- the **input** and **output** models of a future evaluator (§20, §21) — **without** implementing it;
- **trust status states** and **precedence** (§22, §23);
- the **relationships and boundaries** to package, authority, attestation, signature, evaluation record, and decisioning (§24–§29);
- the **serialization** and **canonicalization** expectations, with the exact signed form **deferred** (§30, §31);
- the **four-regime failure model** and **missing/conflicting** semantics (§32, §33);
- **canonical examples** and **canonical test vectors** (§34, §35);
- **security considerations** and compatibility with Phase 1, RFC-0007, RFC-0008, and RFC-0009 (§36–§40).

## 6. Non-goals

This document does **not** specify, and a conforming reading MUST NOT infer:

- **Allow/deny / authorization decisioning** (§29). Trust is an input to a later decision, never a decision.
- **Enforcement.** Nothing here executes, blocks, or permits any action.
- **A trust evaluator.** This RFC defines the **model and semantics**; the evaluator (the computation) is a later RFC (§20, §21).
- **Negative trust anchors / deny lists / distrust records.** v1 defines **none**; determinate `not_trusted` arises only from closed-filter mismatch or required-condition failure (§22). A deny mechanism is deferred (OQ-8).
- **Authority-resolution mechanics** (§25). Resolving authority status is RFC-0007 / RFC-0011.
- **Attestation canonicalization / signing mechanics** (§27). Those are RFC-0009's deferred concerns.
- **Key management.** No key generation/storage/loading/rotation/discovery; references only (§27, §36).
- **Retrieval of any kind.** Trust anchors and all references are **opaque identifiers**; the Runtime core performs **no network retrieval, no filesystem retrieval, no registry lookup, no database lookup, no external service call, and no ambient discovery** (§20, §36).
- **The exact signed payload / canonical serialized form.** Trust policies are *expected* to be canonicalizable (§31), but the **signed payload and canonicalization policy are deferred** (§30, §31, §41).
- **Constitutional legitimacy.** Trust acceptance is not legitimacy (§29).
- **Application-specific trust models.** The model is general and portable; domain vocabularies are referenced abstractly (§41).

## 7. Terminology

- **Trust policy** — the typed, immutable object defined here: an explicit, scoped configuration of what a trust context accepts (§8).
- **Trust context** — the named domain within which trust is evaluated; the same subject may be trusted in one context and not another (§9).
- **Trust subject** — the artifact trust is evaluated *about* (a package, authority record, attestation, signature, evaluation record/manifest, or rule set) (§10).
- **Trust anchor** — a **positive trust grant** that is a root of trust: an opaque reference the context treats as an origin of trust (§11).
- **Positive trust grant** — a `trust_anchors` / `trusted_issuers` / `trusted_attestors` / `trusted_authority_references` entry that *establishes* trust for a named principal/authority; **absence of a covering grant is `indeterminate`, never `not_trusted`** (§11–§14, §22).
- **Closed accepted filter** — one of `accepted_purposes`, `accepted_jurisdictions`, `accepted_subject_types`, `accepted_claim_types`, `scope_constraints`: a *present* value **inside** continues evaluation; **outside** → **`not_trusted`**; missing filter material → **`indeterminate`** unless structurally invalid (§15–§17, §22).
- **Required condition** — `required_signature_verification` / `required_authority_status` / `required_attestation_lifecycle_status`: present-and-failing → `not_trusted`; missing/unresolved → `indeterminate` (§18, §19).
- **Trust status** — one of `trusted`, `not_trusted`, `indeterminate` (§22).
- **Admitted trust material** — the trust policy plus the inputs (§20) supplied to a trust evaluation. The model reasons over this material only; it discovers nothing.
- **As-of time** — the instant at which time-bound conditions are evaluated (supplied); this model reads **no clock**.

---

## 8. Trust Policy Overview

A trust policy is a typed, immutable data object. Minimal structure:

```json
{
  "trust_policy_id": "tpol:onboarding-eu",
  "trust_policy_version": "1",
  "canonicalization": "intentics-canonical-json/1",
  "trust_context_id": "tctx:onboarding-eu",
  "trust_context_name": "EU Onboarding Trust Context",
  "trust_anchors": [
    { "type": "principal", "reference": { "principal_id": "prn:issuer:root", "key_reference": "key:root:2026-01" } }
  ],
  "trusted_issuers":   [ { "principal_id": "prn:issuer:root" } ],
  "trusted_attestors": [ { "principal_id": "prn:attestor:registrar" } ],
  "trusted_authority_references": [ { "authority_id": "auth:root:0001", "authority_version": "1" } ],
  "accepted_subject_types": [ "constitution_package", "attestation" ],
  "accepted_claim_types":   [ "issued_by", "approved_for_purpose" ],
  "accepted_purposes":      [ "purpose:onboarding" ],
  "accepted_jurisdictions": [ "jur:eu" ],
  "scope_constraints": [ { "domain": "constitution", "operations": ["issue"], "resources": ["*"] } ],
  "validity_window": { "start": "2026-01-01T00:00:00Z", "end": "2027-01-01T00:00:00Z" },
  "required_signature_verification": true,
  "required_authority_status": "active",
  "required_attestation_lifecycle_status": "active",
  "conflict_policy": "defer",
  "metadata": {}
}
```

Required-vs-optional summary:

| Field | Obligation | Notes |
|---|---|---|
| `trust_policy_id` | REQUIRED | stable identity (§8) |
| `trust_policy_version` | REQUIRED | explicit version (§8) |
| `canonicalization` | REQUIRED | policy id (§31) |
| `trust_context_id` | REQUIRED | the context (§9) |
| `trust_context_name` | OPTIONAL | human label |
| `trust_anchors` | REQUIRED (MAY be empty only with explicit rationale; §11) | positive grants / roots (§11) |
| `trusted_issuers` | OPTIONAL | positive grants (§12) |
| `trusted_attestors` | OPTIONAL | positive grants (§13) |
| `trusted_authority_references` | OPTIONAL | positive grants (§14) |
| `accepted_subject_types` | OPTIONAL | closed filter (§10, §16) |
| `accepted_claim_types` | OPTIONAL | closed filter (§16) |
| `accepted_purposes` | REQUIRED | closed filter (§15) |
| `accepted_jurisdictions` | OPTIONAL | closed filter (§17) |
| `scope_constraints` | OPTIONAL | closed filter (§16) |
| `validity_window` | OPTIONAL | policy time bound (§18) |
| `required_signature_verification` | OPTIONAL | condition (§18, §19) |
| `required_authority_status` | OPTIONAL | condition (§18, §19) |
| `required_attestation_lifecycle_status` | OPTIONAL | condition (§18, §19) |
| `conflict_policy` | OPTIONAL | conflict stance (§33) |
| `metadata` | OPTIONAL | string map (§32) |

- `trust_policy_id` — REQUIRED, a **stable**, non-empty string. `trust_policy_version` — REQUIRED, an **explicit**, non-empty string. `(trust_policy_id, trust_policy_version)` identifies a revision (the unit for pinning, digesting, signing). **No silent substitution / binding consistency** (mirroring RFC-0008 §30): any externally asserted `(id, version)` MUST equal the policy's own fields; a mismatch is **structural invalidity** (§33).

## 9. Trust Context

- `trust_context_id` — REQUIRED, a non-empty string naming the domain within which this policy's trust holds. `trust_context_name` — OPTIONAL human label.
- **Trust is contextual.** The same subject (attestor, authority, package) may be `trusted` in one context and `not_trusted` (or `indeterminate`) in another. A trust evaluation is always *"is subject S trusted **in context C** for purpose P?"*; a policy speaks only for its own context. Cross-context trust is never implied.

## 10. Trust Subjects

A trust evaluation is **about** a typed **trust subject**. The recognized v1 trust-subject types (closed vocabulary; reject-unknown, §32):

`constitution_package`, `authority_record`, `attestation`, `signature`, `evaluation_record`, `evaluation_manifest`, `crl_rule_set`.

- `accepted_subject_types`, when present, is a **closed filter**: a subject whose type is present and **outside** the set is a **determinate mismatch → `not_trusted`** (§22). When absent, the policy does not constrain subject type (but other filters/conditions still apply).
- An **unrecognized** subject type in the policy makes the policy **structurally invalid** (reject-unknown; §32).

## 11. Trust Anchors

- `trust_anchors` — REQUIRED, a list of **positive trust grants** that are **roots of trust**. Each anchor is an **opaque reference** (v1; OQ-6) the context treats as an origin of trust:

```json
{ "type": "principal", "reference": { "principal_id": "…", "key_reference": "…" },
  "trusted_for": { "purposes": ["…"], "subject_types": ["…"], "claim_types": ["…"] } }
```

- `type` — one of `principal`, `authority` (the anchor is a principal or an authority reference). `reference` — an opaque RFC-0007 principal/authority reference (key material never appears; `key_reference` is a locator only, §36). `trusted_for` — OPTIONAL per-anchor scoping (defaults to the policy-level accepted filters).
- **Trust anchors are the foundational root set for the context** and are **positive trust grants** (§12–§14): a **covering anchor may establish trust** (with all other required conditions satisfied); the **absence** of a covering anchor yields **`indeterminate`** (trust *not established*), **never** `not_trusted`. Anchors are **not automatically trusted for everything**: what an anchor is trusted *for* is bounded by its `trusted_for` and the policy-level accepted filters.
- A subject whose trust must be **rooted in an anchor** (notably a `signature`, §27) but whose relevant principal is **not** a covering anchor yields **`indeterminate`** (positive-grant absence), **not** `not_trusted` — unless a closed accepted filter is mismatched or a required condition determinately fails. **v1 defines no negative anchors/deny lists** (§22); there is no "non-anchor ⇒ rejected" rule.
- An **empty** `trust_anchors` list means the context has **no roots of trust**: absent any covering grant, evaluations resolve to `indeterminate` (nothing can be rooted), never `trusted`. A policy MAY declare an empty anchor set only with an explicit rationale; whether production requires non-empty anchors is a profile concern (§41).

## 12. Trusted Issuers

- `trusted_issuers` — OPTIONAL, a list of RFC-0007 principal references the context trusts **as package/constitution issuers** (RFC-0008 issuer role). Each entry is a **positive trust grant** and MAY be scoped (`trusted_for`).
- **Positive grants establish trust; their absence does not determinately reject.** An issuer **not** covered by a positive grant yields **`indeterminate`** for issuance trust (trust *not established*), **not** `not_trusted` (v1 has no deny lists, §22). A determinate rejection arises only from an accepted-filter mismatch or a required-condition failure (§22).

## 13. Trusted Attestors

- `trusted_attestors` — OPTIONAL, a list of RFC-0007 principal references the context trusts **as attestors** (RFC-0009 attestor role), optionally scoped by `trusted_for` (purposes/subject-types/claim-types).
- Same semantics as §12: presence establishes trust for the scoped claims; **absence yields `indeterminate`** (trust not established; example §34.5), never a silent rejection. **A trust policy may accept one claim type and leave another indeterminate (or reject via a filter) for the same attestor** via `trusted_for` scoping and `accepted_claim_types`.

## 14. Trusted Authority References

- `trusted_authority_references` — OPTIONAL, a list of RFC-0007 authority-record references the context trusts **as authority roots/records**, optionally scoped.
- A positive grant that the context recognizes a given authority record/root. Absence → `indeterminate` (not established), not rejection (§12 semantics). This is distinct from the authority's **status** (RFC-0007), which is a separate axis and a separate required condition (§18/§19).

## 15. Trust Purposes

- `accepted_purposes` — REQUIRED, a non-empty **closed filter** of RFC-0007 purpose identifiers the context trusts **for**. **Trust must be scoped by purpose.**
- A request/claim whose **declared purpose is present and not in `accepted_purposes`** is a **determinate mismatch → `not_trusted`** (example §34.4, vector TP-12). A **present** purpose **inside** the filter continues evaluation (necessary, not sufficient — trust still needs a positive grant and satisfied conditions). A **missing** declared purpose to match against yields **`indeterminate`** (cannot determine the match). A missing `accepted_purposes` **field** makes the policy **structurally invalid** (§32, TP-5).

## 16. Trust Scopes

- `accepted_subject_types` (§10), `accepted_claim_types`, and `scope_constraints` are OPTIONAL **closed filters** further bounding trust by subject type, RFC-0009 claim type, and RFC-0007 scope descriptor respectively.
- When present, a **present** value **inside** continues evaluation; a **present** value **outside** is a **determinate mismatch → `not_trusted`** (vectors TP-10 claim-type mismatch; scope violations); **missing** filter material → **`indeterminate`** (§22). `accepted_claim_types` uses the RFC-0009 closed claim vocabulary; an **unrecognized** claim type in the policy makes it **structurally invalid** (§32).

## 17. Trust Jurisdiction

- `accepted_jurisdictions` — OPTIONAL, a **closed filter** of RFC-0007 jurisdiction tokens (free-form in v1; structured deferred, OQ-5). **Trust may be scoped by jurisdiction.**
- When present, a **present** declared jurisdiction **inside** the set continues evaluation; a **present** declared jurisdiction **outside** the set is a **determinate mismatch → `not_trusted`** (vector TP-14); a **missing** declared jurisdiction to match against yields **`indeterminate`**. When `accepted_jurisdictions` is absent, the policy does not constrain jurisdiction. A subject that declares *no* jurisdiction is not fabricated into one (RFC-0009 §16).

## 18. Trust Conditions

The policy's **required conditions** (all OPTIONAL) and their input axes:

- `required_signature_verification` (boolean) — requires an admitted **signature-verification result** (Phase 1 / RFC-0009 §21) to be **determinately `verified = true`**. A result present and determinately `false` → `not_trusted`; **no** result admitted → `indeterminate`.
- `required_authority_status` (an RFC-0007 status, typically `active`) — requires the subject's/attestor's **authority status** (RFC-0007) to equal the required value. A determinately non-matching status (e.g. `expired`/`revoked`/`suspended` when `active` required) → `not_trusted`; an `indeterminate` status → `indeterminate`.
- `required_attestation_lifecycle_status` (an RFC-0009 lifecycle status, typically `active`) — requires the attestation's **lifecycle status** (RFC-0009 §25.2) to equal the required value. A determinately non-matching status (e.g. `withdrawn`/`superseded`/`expired` when `active` required) → `not_trusted`; an `indeterminate` lifecycle → `indeterminate`.
- `validity_window` (`{ start?, end? }`, RFC 3339 UTC) — the **policy's own** temporal bound; outside `[start, end)` at the as-of time the policy is not in force (evaluated like RFC-0009 §17: after `end` → the policy is `expired` and yields `indeterminate` for reliance; a malformed window or `end` before `start` → **structural invalidity**, §32/§33).
- **Condition vocabulary is closed (v1).** A condition of an **unsupported type/kind**, or a required-status value outside the recognized RFC-0007/RFC-0009 vocabularies, makes the policy **structurally invalid** (reject-unknown; §32, TP-6). A general namespaced `trust_conditions` extension is deferred (§41).

## 19. Trust Policy Rules

Normative rules a conforming policy and evaluator MUST honor:

- **Trust must be explicit.** Nothing is trusted by default; only what a **positive trust grant** establishes, within the accepted filters and satisfied required conditions.
- **Filters are constraints; grants establish trust.** Passing a closed accepted filter does **not** grant trust (necessary, not sufficient); it merely does not reject. Trust requires a covering positive grant (§11–§14) **and** satisfied conditions.
- **Trust must be scoped by purpose** (§15); **MAY** be scoped by jurisdiction (§17), subject_type/claim_type (§16), and attestor/issuer/authority reference (§12–§14).
- **Trust MAY require** signature verification (§18), authority status `active` (§18), and attestation lifecycle status `active` (§18); and **MAY reject** expired/revoked/suspended authority or withdrawn/superseded/expired attestations by requiring the `active` status (a determinately non-matching present status → `not_trusted`, §22).
- **Trust MAY be indeterminate** when required inputs are missing or unresolved, or when no covering positive grant is established (§22, §32).
- A trust policy **MUST NOT** infer trust from **a signature alone** (§27), from **authority-reference presence alone** (§25), from **package validity alone** (§24), or from **attestation structural validity alone** (§26).
- A trust policy (evaluated by the Runtime core) **MUST NOT** perform external lookup: no network, filesystem, registry, database, external-service, or ambient resolution (§20, §36).

## 20. Trust Policy Inputs

A future **trust-policy evaluator** (a later RFC — **not implemented here**) would consume, as **admitted trust material**:

- **one trust policy** (this object);
- **one or more authority records or authority statuses** (RFC-0007), as admitted facts/results;
- **one or more attestations** (RFC-0009), with their structural validity and lifecycle status;
- **signature-verification results** (Phase 1 / RFC-0009 §21), as admitted facts;
- **package references or package metadata** (RFC-0008);
- **evaluation-record references or manifests** (Phase 1);
- the **declared purpose**;
- the **declared jurisdiction**;
- **scope/context information** (the trust context, requested scope);
- **admitted metadata**.

All references in these inputs are **opaque**: the evaluator receives resolved statuses/results as **admitted facts** and **resolves nothing itself** in the Runtime core (§6, §36). RFC-0010 fixes *what* is consumed and *what it means*; the *how* is the evaluator RFC.

## 21. Trust Policy Outputs

A trust evaluation produces a **trust result** reporting a **trust status** (§22) for a specific `(policy, subject, purpose, context)`, with machine-readable **reasons** and the **inputs relied upon** (for audit). This RFC fixes the **status states and their semantics**; the concrete result object (fields, serialization) is defined by the evaluator RFC. A trust result is **not** an allow/deny/authorize/enforce/escalate outcome (§29) and carries no such field.

## 22. Trust Status States

A trust evaluation yields exactly one **trust status**:

| Status | Meaning |
|---|---|
| `trusted` | The trust policy **accepts** the subject/claim for the declared purpose and context: it matches a **covering positive trust grant** (§11–§14), lies **inside** all present closed accepted filters, and **satisfies** all required conditions. |
| `not_trusted` | The trust policy **determinately rejects** the subject/claim, from a v1 rejection source: **(a) a closed-filter mismatch** — a *present* value **outside** `accepted_purposes` (or, when present, `accepted_jurisdictions` / `accepted_subject_types` / `accepted_claim_types` / `scope_constraints`); or **(b) a required-condition failure** — a required condition present and determinately failing (`required_authority_status=active` with a determinately non-`active` authority; `required_attestation_lifecycle_status=active` with a determinately withdrawn/superseded/expired attestation; `required_signature_verification=true` with a verification result present and determinately `false`). |
| `indeterminate` | The Runtime **cannot determine** trust from admitted material: required material is **missing/unresolved** (no signature-verification result when required; an authority/attestation status that is itself `indeterminate`; a missing value a filter must match against; unavailable anchors/material), **or** trust is **not established** — the subject/attestor/issuer/authority/signer is **not covered by any positive trust grant**, with no determinate rejection applicable. |

**`trusted` requires positive establishment; it is never a default.** **Missing trust material is never guessed** (§32).

**No negative trust anchors in v1.** RFC-0010 v1 does **not** define **negative trust anchors, deny lists, or explicit distrust records**. Determinate `not_trusted` arises **only** from a **closed-filter mismatch**, a **required-condition failure**, a **malformed trust policy** (structural invalidity, a separate gate — §32), or a **later, explicitly defined** rejection mechanism. **Absence from a positive trust grant list is `indeterminate`, not `not_trusted`.** (A future deny-list mechanism is OQ-8.)

The **filter-vs-grant asymmetry**, stated exactly:

- **Closed accepted filters** (`accepted_purposes`; and, when present, jurisdictions/subject-types/claim-types/scopes) → a *present* value **inside** continues evaluation; a *present* value **outside** → **`not_trusted`**; **missing** filter material → **`indeterminate`** (unless the missing *policy field* is structurally required, §32).
- **Positive trust grants** (`trust_anchors`, `trusted_issuers`, `trusted_attestors`, `trusted_authority_references`) → a **covering** grant may **establish** trust (conditions satisfied); **absence** of a covering grant → **`indeterminate`** (trust not established), **never** `not_trusted`.

This is why an unaccepted attestor is `indeterminate` (§34.5) while an unaccepted purpose is `not_trusted` (§34.4), and why a verified signature from a non-anchor signer is `indeterminate` (§34.3) while a determinately-failed required signature is `not_trusted` (§34.3 note, TP-27).

**Trust status is not authority status, not attestation lifecycle status, and not constitutional decision status.** They are distinct axes (§25, §26, §29); no axis is silently promoted from another.

## 23. Trust Precedence

When multiple signals bear on one evaluation (multiple conditions, filters, or — where a composition rule applies — multiple policies), trust statuses combine under this **fixed precedence** (highest wins):

```
not_trusted  ►  indeterminate  ►  trusted
```

Worked combination rules:

- `not_trusted` + `indeterminate` = **`not_trusted`**
- `not_trusted` + `trusted` = **`not_trusted`**
- `indeterminate` + `trusted` = **`indeterminate`**

Rationale:

- **A determinate rejection dominates** uncertainty and acceptance: if any closed filter is determinately mismatched or any required condition determinately fails, the result is `not_trusted`, regardless of other satisfied conditions or matching grants.
- **`indeterminate` dominates `trusted`**: incomplete trust material cannot be treated as accepted. A covering grant elsewhere cannot override an unresolved required input.

This is the trust-layer expression of the substrate's dominance doctrine (determinate-negative ► indeterminate ► positive), aligned in shape with RFC-0007 §20.3 and RFC-0009 §25.2 while remaining a **distinct axis** (§22).

## 24. Trust Policy Package Relationship

**Package validity is not trust.** A structurally valid RFC-0008 package is **not trusted merely because it exists** (RFC-0008 §25). A trust policy accepts or rejects a package (or its issuer) for a context/purpose via `trusted_issuers` and the accepted filters; **package validity alone MUST NOT infer trust** (§19). A `constitution_package` trust subject binds an exact RFC-0008 `(package_id, package_version)` (no silent substitution, §33/§36).

## 25. Trust Policy Authority Relationship

**Authority is not trust.** An `active` authority (RFC-0007) is **not automatically trusted** (example §34.4): its root may not be a covering positive grant, or the request may be outside its purpose/scope/jurisdiction. A trust policy **MAY require** `required_authority_status=active` (a condition over an admitted RFC-0007 status), and **MUST NOT** infer trust from **authority-reference presence alone** (§19). A trusted authority chain **may still be outside the request's purpose/scope/jurisdiction** — which the closed filters reject independently (§15–§17). Resolving authority status is RFC-0007 / RFC-0011, not this RFC.

## 26. Trust Policy Attestation Relationship

**Attestation validity is not trust.** A structurally valid attestation (RFC-0009) is **trust-indeterminate** until a trust policy accepts its attestor (RFC-0009 §23; example §34.5). A policy **MAY require** `required_attestation_lifecycle_status=active` and **MAY reject** withdrawn/superseded/expired attestations (§18, example §34.7). **Attestation structural validity alone MUST NOT infer trust** (§19). Trust status is **not** attestation lifecycle status (§22).

## 27. Trust Policy Signature Relationship

**Signature verification is not trust.** A **verified** signature (Phase 1 / RFC-0009 §21) proves **cryptographic possession or control** of a key — not that the signer is trusted (example §34.3).

- For a `signature` trust subject, trust requires the signer be a **covering positive trust grant** (a trust anchor / trusted principal, §11). A signer that is **not** a covering grant → **`indeterminate`** (trust not established, §22) — **not** `not_trusted`, since v1 defines no non-anchor rejection (no deny lists; OQ-8). *(A policy could only make non-anchor signers a determinate rejection through a future, explicitly defined closed rejection mechanism, which v1 does not provide.)*
- A policy **MAY require** `required_signature_verification=true`, consuming an **admitted verification result**: a result present and determinately **`false`** → **`not_trusted`** (required-condition failure, TP-27); **no** result admitted → **`indeterminate`** (missing material, TP-16).
- A trust policy **MUST NOT** infer trust from **a signature alone** (§19). Key material never appears (references only, §36); the Runtime does not verify signatures here (that is Phase 1's, out of band, admitted as a fact).

## 28. Trust Policy Evaluation-Record Relationship

**CRL evaluation is not trust.** An evaluation record/result (RFC-0005 / Phase 1) is a *collection of verdicts*, not a trust judgment. A trust policy may take an `evaluation_record`/`evaluation_manifest` as a **subject** or admitted input, but a verdict never *is* trust and trust never *produces* a verdict. The axes are orthogonal (§22).

## 29. Trust Policy Decisioning Relationship

**Trust acceptance is not a constitutional decision.** `trusted` does **not** allow, deny, authorize, enforce, escalate, or decide (§6). It is a **precondition and input** to a later decision layer that composes trust with authority status (RFC-0007), evaluation verdicts (RFC-0005), integrity (Phase 1), and the constitution. Concretely:

- **A trusted attestation may still fail constitutional decisioning later** (its claim, though believed, may not satisfy the constitution).
- **A trusted authority chain may still be outside the request's purpose/scope/jurisdiction** (rejected by filters or by the later decision).
- **Trust acceptance is not constitutional legitimacy** (§36). Decisioning is a **later phase, out of scope**.

---

## 30. Trust Policy Serialization Model

A trust policy is a typed, immutable data object with **explicit** serialization (a `to_dict()`-style form; no hidden state).

- Leaves are **string / boolean / array / nested-object**; there is **no null-as-value** — absence is **omission** (matching RFC-0006 §7.1, RFC-0007 §29, RFC-0008 §28, RFC-0009 §26). (Illustrative `null` fields are omitted from the canonical form.)
- **Composed sub-objects reuse their accepted shapes**: principal/authority references (RFC-0007), scope descriptors (RFC-0007 §12), subject/claim vocabularies (RFC-0009), package references (RFC-0008).

## 31. Trust Policy Canonicalization Expectations

- A trust policy carries a `canonicalization` policy id (§8). Policies are **expected to be canonicalizable** — the RECOMMENDED expectation is UTF-8 canonical JSON with **recursively sorted object keys**, **stable compact separators**, **no null values**, and **significant array order** (e.g. `trust_anchors`, `accepted_purposes`), consistent with RFC-0001 D-2 (RFC 8785 JCS) / the Phase 1 `intentics-canonical-json/1` policy.
- **The exact signed payload and binding canonicalization policy are deferred** to a later **trust-policy-canonicalization / manifest RFC** (§30, §41, OQ-2/OQ-3). This RFC states only the *expectation* of deterministic canonicalizability so that digest/signature references over a policy can be meaningful; it does **not** fix the normative signed bytes. Whatever that later RFC fixes MUST preserve determinism and MUST make **signing/verifying a trust policy establish authenticity, not trust** (a signed policy is still just a configured policy).

## 32. Missing Material Semantics (the four-regime failure model)

RFC-0010 separates **four failure regimes**. It fixes regime 1 precisely; regimes 3 and 4 are the trust-status outcomes (§22); regime 2 resolves to `indeterminate`.

**Regime 1 — Structural invalidity → fail clearly (defined here).** A missing required field — `trust_policy_id` (TP-2), `trust_policy_version` (TP-3), `trust_context_id` (TP-4), `trust_anchors`, `accepted_purposes` (TP-5), or `canonicalization` — an **unsupported condition type** or required-status value (TP-6), an **unrecognized subject/claim type** in the policy, a **malformed `validity_window`** or `end` before `start`, a **binding mismatch** (§8/§33), or **non-string metadata** (TP-25) makes the policy **structurally invalid**. Rejected loudly, never repaired, never inferred from application context. Mirrors RFC-0005 §17 / RFC-0006 EP-5 / RFC-0008 / RFC-0009.

**Regime 2 — Missing trust material → `indeterminate`.** Required trust material — anchors, authority statuses, signature-verification results, authority records, or attestations — that is **unavailable** yields **`indeterminate`** (§22). The material is supplied as admitted facts; the Runtime core resolves nothing (§20, §36). Never guessed.

**Regime 3 — Determinate trust rejection → `not_trusted`.** A **closed-filter mismatch** (a *present* value outside `accepted_purposes`/jurisdiction/subject-type/claim-type/scope) **or** a **required-condition failure** (a required condition present and determinately failing) yields **`not_trusted`**. **v1 defines no deny lists / negative anchors** (§22); absence of a positive grant is *not* a rejection.

**Regime 4 — Trust indeterminacy → `indeterminate`.** Admitted material **insufficient to establish** trust — a subject/attestor/issuer/authority/signer not covered by any positive grant, with no determinate rejection — yields **`indeterminate`** (trust not established; §22).

**Missing is never guessed.** Absent optional fields are absent; absent required structure fails; missing/insufficient trust material is `indeterminate`; nothing is trusted by default.

## 33. Conflicting Trust Policy Semantics

- **Within one policy**, contradictory declarations (e.g. a value both required and excluded by a closed filter; a malformed/inconsistent window or binding) make the policy **structurally invalid** (§32) — a policy must not be internally self-contradictory. *(v1 has no deny lists, so the "trusted-and-denied same principal" contradiction cannot arise until a deny mechanism is defined, OQ-8.)*
- **Across multiple policies**, two policies may disagree about the same subject (one `trusted`, one `not_trusted`, example §34.8). **RFC-0010 does not define multi-policy composition.** Whether policies compose by **intersection**, **union**, **priority**, or **explicit profile** — and thus how a cross-policy conflict resolves — is deferred (OQ-9); whether conflict resolution belongs here at all is OQ-4. Absent an adopted composition rule, a cross-policy conflict is **surfaced, not guessed**, and never resolved toward the more permissive policy. *(Note: where a composition rule applies the trust precedence of §23, a determinate `not_trusted` from any composed policy would dominate — but adopting such composition is deferred.)*
- `conflict_policy` — OPTIONAL, declares a policy's stance (`defer` | `reject_on_conflict`); its precise composition semantics are deferred with OQ-9. `conflict_policy` never *resolves* a constitutional decision (§29).

---

## 34. Canonical Examples

*(Illustrative data; `null`/omitted fields follow §30. As-of time `t = 2026-07-07T00:00:00Z` where time-bound.)*

### 34.1 Trust a named attestor for one claim type and purpose

```json
{
  "trust_policy_id": "tpol:onboarding-eu", "trust_policy_version": "1",
  "canonicalization": "intentics-canonical-json/1",
  "trust_context_id": "tctx:onboarding-eu",
  "trust_anchors": [ { "type": "principal", "reference": { "principal_id": "prn:attestor:registrar" } } ],
  "trusted_attestors": [ { "principal_id": "prn:attestor:registrar",
      "trusted_for": { "claim_types": ["approved_for_purpose"], "purposes": ["purpose:onboarding"] } } ],
  "accepted_claim_types": ["approved_for_purpose"],
  "accepted_purposes": ["purpose:onboarding"],
  "metadata": {}
}
```
Trusts `registrar` for `approved_for_purpose` / `purpose:onboarding` (TP-1/TP-7/TP-9/TP-11). A `purpose:reporting` claim → closed-filter mismatch → `not_trusted` (TP-12); an `issued_by` claim → `accepted_claim_types` mismatch → `not_trusted` (TP-10). A *different attestor* not covered by a grant → `indeterminate` (TP-8) — *a trust policy may accept one claim/purpose and leave others indeterminate or reject via filters.*

### 34.2 Trust an issuer for package issuance only

```json
{
  "trust_policy_id": "tpol:issuers", "trust_policy_version": "1",
  "canonicalization": "intentics-canonical-json/1",
  "trust_context_id": "tctx:issuers",
  "trust_anchors": [ { "type": "principal", "reference": { "principal_id": "prn:issuer:root" } } ],
  "trusted_issuers": [ { "principal_id": "prn:issuer:root",
      "trusted_for": { "subject_types": ["constitution_package"] } } ],
  "accepted_subject_types": ["constitution_package"],
  "accepted_purposes": ["purpose:issuance"],
  "scope_constraints": [ { "domain": "constitution", "operations": ["issue"], "resources": ["*"] } ],
  "metadata": {}
}
```
Trusts `root` **as a package issuer** only; the same principal is not thereby trusted as an attestor or for other scopes.

### 34.3 Signature verifies but signer is not a trust anchor

A `signature` subject whose Phase-1 verification is `verified = true`, but whose signer principal is **not** a covering `trust_anchor`/trusted principal. → **`indeterminate`** (positive-grant absence, §11/§27; TP-26). Verified ✓, but trust **not established** — *signature verification is not trust*.

*Contrast:* if the policy sets `required_signature_verification=true` and an admitted verification result is present and **determinately `false`**, that is a **required-condition failure → `not_trusted`** (TP-27). Missing verification result when required → `indeterminate` (TP-16).

### 34.4 Active authority, not trusted for the requested purpose

An RFC-0007 authority resolves to `active`, but the requested purpose is **not** in `accepted_purposes`. → **`not_trusted`** (closed-filter mismatch, §15; TP-12). *Authority is not trust.*

### 34.5 Structurally valid attestation, trust-indeterminate

A structurally valid RFC-0009 attestation whose attestor is **not** covered by a positive grant (`trusted_attestors`) and cannot be established from admitted material, with no determinate rejection. → **`indeterminate`** (trust not established, §22/§32 regime 4; TP-8). *Attestation validity is not trust.*

### 34.6 Require active authority and active attestation lifecycle

```json
{
  "trust_policy_id": "tpol:strict", "trust_policy_version": "1",
  "canonicalization": "intentics-canonical-json/1",
  "trust_context_id": "tctx:strict",
  "trust_anchors": [ { "type": "authority", "reference": { "authority_id": "auth:root:0001", "authority_version": "1" } } ],
  "trusted_attestors": [ { "principal_id": "prn:attestor:registrar" } ],
  "accepted_purposes": ["purpose:onboarding"],
  "required_signature_verification": true,
  "required_authority_status": "active",
  "required_attestation_lifecycle_status": "active",
  "metadata": {}
}
```
Trusts only when the signature verifies, the attestor-authority is `active`, and the attestation lifecycle is `active` (TP-15/TP-17/TP-20). A determinately non-`active` authority (`expired`/`revoked`) → `not_trusted` (TP-18/TP-19); a missing verification result → `indeterminate` (TP-16); an `indeterminate` authority status → `indeterminate`.

### 34.7 Reject withdrawn or superseded attestations

As §34.6 (`required_attestation_lifecycle_status=active`). An attestation whose lifecycle is determinately `withdrawn` or `superseded` → **`not_trusted`** (required-condition failure, TP-21). *(A withdrawn attestation is not a revoked subject — RFC-0009 §25.2; here it merely fails the lifecycle condition.)*

### 34.8 Two conflicting trust policies

`tpol:A` (`trusted`) and `tpol:B` (`not_trusted`) disagree about the same attestor. **RFC-0010 does not resolve this** (§33): the conflict is surfaced for a later composition rule (intersection/union/priority/profile, OQ-9), **never guessed** (TP-23).

## 35. Canonical Test Vectors

"Structural" = policy validation (structure only). "Trust" = the trust status a future evaluator would yield for the described `(subject, purpose, context)` under admitted material. These vectors are **normative expectations**.

| Vec | Scenario | Structural | Trust |
|---|---|---|---|
| **TP-1** | Valid minimal trust policy | valid | (n/a until evaluated) |
| **TP-2** | Missing `trust_policy_id` | **invalid** | n/a |
| **TP-3** | Missing `trust_policy_version` | **invalid** | n/a |
| **TP-4** | Missing `trust_context_id` | **invalid** | n/a |
| **TP-5** | Missing `accepted_purposes` | **invalid** | n/a |
| **TP-6** | Unsupported condition type | **invalid** (reject-unknown) | n/a |
| **TP-7** | Trusted attestor match (covering grant) | valid | `trusted` |
| **TP-8** | Trusted attestor mismatch (no covering grant) | valid | `indeterminate` (not established) |
| **TP-9** | Accepted `claim_type` match (inside filter) | valid | `trusted` |
| **TP-10** | Accepted `claim_type` mismatch (outside filter) | valid | `not_trusted` (closed-filter) |
| **TP-11** | Accepted purpose match (inside filter) | valid | `trusted` |
| **TP-12** | Accepted purpose mismatch (outside filter) | valid | `not_trusted` (closed-filter) |
| **TP-13** | Jurisdiction match (inside filter) | valid | `trusted` |
| **TP-14** | Jurisdiction mismatch (outside filter) | valid | `not_trusted` (closed-filter) |
| **TP-15** | Signature verified and required | valid | `trusted` |
| **TP-16** | Signature missing but required | valid | `indeterminate` (missing material) |
| **TP-17** | Authority active and required | valid | `trusted` |
| **TP-18** | Authority expired when active required | valid | `not_trusted` (condition fails) |
| **TP-19** | Authority revoked when active required | valid | `not_trusted` (condition fails) |
| **TP-20** | Attestation active and required | valid | `trusted` |
| **TP-21** | Attestation withdrawn when active required | valid | `not_trusted` (condition fails) |
| **TP-22** | Missing required trust material | valid | `indeterminate` |
| **TP-23** | Conflicting trust policies | each valid | conflict **deferred** (§33) |
| **TP-24** | Metadata valid (string map) | valid | (n/a until evaluated) |
| **TP-25** | Metadata invalid (non-string value) | **invalid** | n/a |
| **TP-26** | Signature verifies but signer not a positive grant | valid | `indeterminate` (grant absence) |
| **TP-27** | Signature verification determinately false when required | valid | `not_trusted` (condition fails) |

Notes: **TP-8 / TP-26** vs **TP-10 / TP-12 / TP-14** confirm the asymmetry (§22): **absence of a covering positive grant → `indeterminate`**, **a present value outside a closed filter → `not_trusted`**. **TP-16 / TP-22** confirm missing material → `indeterminate`, never guessed. **TP-18 / TP-19 / TP-21 / TP-27** confirm required conditions present-and-failing → `not_trusted`. **TP-26 vs TP-27** confirm a non-anchor signer is `indeterminate` while a determinately-failed required signature is `not_trusted`. TP-23 confirms cross-policy conflicts are deferred, not resolved.

## 36. Security Considerations

- **Signature–trust confusion.** A verified signature is not trust (§27); a signer must be a covering positive grant, and trust never follows from a signature alone. A non-anchor signer is `indeterminate`, not silently trusted.
- **Authority–trust confusion.** An `active` authority is not trusted by default (§25); trust requires the context to accept it (positive grant) for the purpose/scope/jurisdiction.
- **Attestation–trust confusion.** A valid attestation is trust-indeterminate until accepted (§26).
- **Package–trust confusion.** A valid package is not trusted merely by existing (§24, RFC-0008 §25).
- **Trusted-but-unauthorized confusion.** Trust is not authority: a trusted attestor may lack authority for the claim (resolved by RFC-0007); trust acceptance does not supply authority.
- **Trusted-but-out-of-scope confusion.** A trusted authority chain may be outside the request's purpose/scope/jurisdiction (§25, §29); closed filters reject it independently.
- **Trust anchor compromise.** Anchors are explicit, enumerable, auditable positive grants (§11), and (v1) opaque references with no ambient expansion; compromising an anchor is the highest-value attack, so anchors are minimal and reviewable. v1 has **no** negative anchors/deny lists (OQ-8); rotation/expiry are profile/lifecycle concerns.
- **Stale trust anchors.** The policy `validity_window` (§18) and per-context versioning bound how long a policy (and its anchors) is in force; an out-of-window policy yields `indeterminate` for reliance, not silent continued trust.
- **Trust policy substitution.** `(trust_policy_id, trust_policy_version)` identity plus binding-consistency (§8, §33) forbids silent substitution; digest/signature references pin bytes once the signed form is fixed (§31).
- **Trust policy downgrade.** No implicit cross-version acceptance; whether production requires explicit expiry and how versions compare are profile/open questions (OQ-7); a downgrade cannot occur "helpfully."
- **Conflicting trust policies.** Surfaced, not guessed (§33); resolution/composition is deferred (OQ-4/OQ-9), never toward the more permissive policy.
- **Purpose misbinding.** Purpose is explicit and required (§15); a present mismatch is a determinate `not_trusted`, and purpose cannot be inferred.
- **Jurisdiction misbinding.** Jurisdiction is an explicit closed filter when present (§17); omission constrains nothing and is not fabricated.
- **Metadata injection.** Metadata is non-authoritative string-only provenance (§32); no trust/authority/decision signal may be derived from it. Trust lives in grants/filters/conditions, nowhere else.
- **Confused-deputy risk.** Grants/filters/conditions are explicit and never inferred from application context (§19, §32); a consumer cannot be tricked into supplying or assuming trust the policy did not establish.
- **Ambient trust leakage.** Trust is contextual (§9) and never inherent (§19); there is no default/ambient trust, and no cross-context bleed. Absence establishes nothing (it is `indeterminate`, §22).
- **External lookup risks.** All references are opaque and unresolved in core (§20, §6); the core dereferences nothing (network/filesystem/registry/database/external/ambient), so a hostile target cannot be reached during trust handling.
- **Why the Runtime core must not perform network retrieval.** Online/ambient resolution introduces non-determinism, fetch-time attack surface, TOCTOU, and dependency/anchor confusion — antithetical to a deterministic, auditable, offline-reproducible substrate. Resolution, if ever, is a dedicated later RFC (§20).
- **Why trust acceptance is not constitutional decisioning.** Collapsing `trusted` into "allowed" would let a trust judgment silently authorize action, bypassing authority scope, evaluation verdicts, and the constitution (§29). Trust is one input among several to a later, separately-reviewed decision.

## 37. Compatibility with the Phase 1 Integrity Substrate

- **Reuses, does not modify, Phase 1.** Trust policies compose the substrate's serialization conventions (§30) and are *expected* to be digestible/manifestable/signable via Phase 1 machinery — though the authoritative signed form is deferred (§31). No Phase 1 module is altered.
- **Consumes Phase 1 outputs as references/facts only.** Signature-verification results and manifest/digest references (§20) are admitted facts/opaque; verification is Phase 1's, out of band — never performed here.
- **Preserves the honesty invariant.** Structural rejection (fail clearly) mirrors RFC-0005 §17 / RFC-0006 EP-5 / RFC-0008 / RFC-0009; missing/insufficient trust → `indeterminate`, never guessed. The substrate never guessed; neither does trust.
- **Purity parity.** Policy validation and trust evaluation (when built) are pure, clock-free, I/O-free over admitted material; any operational timestamping belongs to a construction/entry layer.

## 38. Compatibility with the RFC-0007 Authority Model

- **Trust is not authority** (§25). The two are distinct axes; trust `MAY require` an admitted RFC-0007 authority status as a condition (§18) but never computes it and never substitutes for it.
- **Status vocabularies reused.** `required_authority_status` uses RFC-0007's status set; a determinately non-`active` status (`expired`/`revoked`/`suspended`) fails an `active` requirement → `not_trusted`; an `indeterminate` authority status → trust `indeterminate` (never guessed).
- **References only.** Anchors/grants use RFC-0007 principal/authority references (opaque); no authority records are embedded or resolved here.

## 39. Compatibility with the RFC-0008 Constitution Package Model

- **Package validity is structural; trust is semantic** (§24). A valid package is not trusted by existing; `trusted_issuers` + filters establish issuance trust.
- **Exact package binding.** `constitution_package` subjects/references bind RFC-0008 `(package_id, package_version)`; no silent substitution (§24, §33).
- **Shared discipline.** Reject-unknown, fail-clearly structure, indeterminate-by-default for unestablished trust, detached/referenced signatures, and no-core-resolution of opaque references are consistent with RFC-0008.

## 40. Compatibility with the RFC-0009 Attestation Model

- **Trust is the RFC-0009 trust axis.** RFC-0009 declared trust status a distinct, deferred axis (RFC-0009 §25.4); RFC-0010 supplies its model: a structurally valid attestation is **trust-indeterminate** until a policy accepts its attestor (§26; RFC-0009 §23).
- **Lifecycle reused, not conflated.** `required_attestation_lifecycle_status` uses RFC-0009's lifecycle vocabulary; trust status is **not** lifecycle status (§22). A withdrawn/superseded attestation fails an `active` lifecycle condition → `not_trusted`, but that is a *trust* outcome, not a *lifecycle* transition (RFC-0009 §25.2).
- **Closed vocabularies aligned.** `accepted_subject_types`/`accepted_claim_types` reuse RFC-0009's closed subject/claim vocabularies; unrecognized values make the policy structurally invalid (reject-unknown).

## 41. Open Questions

- **OQ-1 — Embedded vs. referenced trust policies.** Should trust policies be **embedded in constitution packages** (RFC-0008) or **referenced separately** (as here, standalone)? Embedding aids offline determinism; referencing aids reuse across packages/contexts. **(Open.)**
- **OQ-2 — Dedicated trust-policy-canonicalization RFC.** Does canonical trust-policy serialization (and the exact signed payload) deserve its **own RFC** (§30, §31), as with RFC-0008 OQ-5 / RFC-0009 OQ-2? **(Open.)**
- **OQ-3 — Trust-policy manifests.** Should trust-policy manifests **reuse the Phase 1 manifest pattern** (as a policy-specific manifest object, à la RFC-0008 OQ-6) (§31)? **(Open.)**
- **OQ-4 — Conflict resolution locus.** Does trust-policy **conflict resolution** belong in RFC-0010 or a **later RFC** (§33)? RFC-0010 currently defers it. **(Open.)**
- **OQ-5 — Jurisdiction: free-form vs. structured.** Should `accepted_jurisdictions` remain **free-form** (§17) or become a **structured model**, aligned with RFC-0007 OQ-4 / RFC-0008 OQ-8 / RFC-0009 OQ-8? **(Open.)**
- **OQ-6 — Trust anchors opaque-only in v1?** Should `trust_anchors` be **opaque references only** in v1 (as specified, §11), or gain typed structure/key-binding now? **(Open.)**
- **OQ-7 — Explicit expiry in production.** Should trust policies **require an explicit `validity_window`** in production profiles (§18, §36), so no policy is unbounded in force? **(Open.)**
- **OQ-8 — Negative trust anchors / deny lists.** Should trust support **negative trust anchors / deny lists / distrust records** (a determinate `not_trusted` for listed principals), beyond positive grants? v1 defines **none** (§22); this is the mechanism referenced by "later explicitly defined rejection." **(Open.)**
- **OQ-9 — Multi-policy composition.** Should multiple trust policies compose by **intersection**, **union**, **priority**, or **explicit profile** (§33)? This governs cross-policy conflict resolution and interacts with OQ-4. **(Open.)**
- **OQ-10 — CRL-based vs. dedicated evaluator.** Should trust-policy evaluation be **CRL-based** (reusing RFC-0005) or use a **dedicated trust-policy evaluator** (§20, §21)? **(Open.)**

---

*End of RFC-0010 v0.2 (Draft — for CTO architecture review). No implementation; no repository changes.*
