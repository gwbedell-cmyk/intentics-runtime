# RFC-0007: Constitutional Authority Model

| | |
|---|---|
| **RFC** | 0007 |
| **Title** | Constitutional Authority Model |
| **Category** | Standards Track (Normative) |
| **Status** | **Draft** (for CTO architecture review) |
| **Version** | 0.2 (Draft) |
| **Date** | 2026-07-07 |
| **Editor** | Intentics Runtime — Specification Editor |
| **Applies to** | Intentics Runtime; Phase 2 Authority + Attestation Layer |
| **Depends on** | RFC-0001, RFC-0002 (v1.0); RFC-0003 (v1.2); RFC-0004 (v1.1); RFC-0005 (v1.1); RFC-0006 (v1.0) — all Accepted; Phase 1 integrity substrate (v1.0.0) |
| **Resolves** | Opens the Phase 2 authority model; resolves nothing prior |
| **Forward references** | RFC-0011 *Authority Resolution and Revocation* (revocation-discovery policy, deferred) |

## Status of This Memo

This document is a **normative specification draft**. It defines the **Constitutional Authority Model**: how *authority* is represented, identified, scoped, delegated, timed, revoked, and given a **status** inside the Runtime — before any attestation mechanics, trust policy, constitution packaging, or constitutional decisioning are specified or implemented.

This is a **design specification only**. It contains no implementation, and (per repository doctrine) **no Runtime source is created or modified by this RFC**. The JSON shown is the model's **data** form, not pseudocode.

**Revision note (v0.2).** This revision applies the CTO architecture rulings on v0.1: the authority status state formerly named `unknown` is renamed **`indeterminate`** throughout, aligning verbatim with RFC-0005/RFC-0006 and the standing dominance doctrine; the minimal status set is fixed at `active` / `expired` / `revoked` / `suspended` / `indeterminate`; the status precedence is confirmed as `revoked ► suspended ► expired ► indeterminate ► active`; not-yet-active authority is treated as `indeterminate` (no `pending` state is introduced); and the **revocation-discovery policy (open-world vs. closed-world) is explicitly deferred to RFC-0011**. The terminology open question is resolved and removed.

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**, **SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **MAY**, and **OPTIONAL** are to be interpreted as described in RFC 2119.

*(The 34 required sections are numbered as commissioned. Sections 1–3 are the front matter — Title, Status, Abstract — carried in the header table, this memo, and the Abstract respectively; the substantive body is numbered 4–34.)*

## 3. Abstract

Phase 1 built the **Computational Integrity Substrate**: it can canonicalize, digest, manifest, sign, and **verify signatures** over evaluation artifacts. A verified signature proves that some holder of a key produced a value over exact bytes. It proves **cryptographic possession or control — and nothing more**.

It does **not** prove that the signer is *constitutionally empowered* to perform the operation the artifact represents. A signer may hold a perfectly valid key, produce a perfectly valid signature, and still possess **no authority** for the constitutional operation at hand. Conversely, an authority may exist that no signature by itself reveals.

This document defines **authority as a first-class Runtime concept**, distinct from identity, signature, attestation, trust, and the eventual authorization decision. It specifies the **authority record** (a grant from an issuer to a subject), its **scopes**, **purposes**, **boundaries**, **jurisdiction**, **delegation** and **chains**, its **temporal window** and **revocation**, and a minimal **status state model** (`active`, `expired`, `revoked`, `suspended`, `indeterminate`). It fixes **missing-authority** semantics (missing authority is never guessed; it resolves to `indeterminate`) and **conflicting-authority** semantics (irreconcilable signals resolve to `indeterminate` for a later layer, never to a fabricated grant). It defines a deterministic, auditable **serialization model** that reuses the Phase 1 canonical-JSON substrate, so authority records are themselves digestible, manifestable, signable, and verifiable — while stressing that signing an authority record establishes its *authenticity*, not its *authority*.

This RFC deliberately does **not** define allow/deny decisioning, enforcement, attestation mechanics, trust-policy mechanics, key management, or external registry/network lookup. It draws each of those boundaries and stops at them.

---

## 4. Motivation

Phase 1 closes the integrity gap: given an artifact and a signature, the Runtime can establish, deterministically and offline, that the bytes are intact and that the signature checks out against a caller-supplied verification function (RFC-0004; Phase 1 `EvaluationManifestSignatureVerifier`). That is essential and it is not enough.

Consider the recurring failure mode the Runtime must make impossible to commit *by accident*:

> A principal `P` signs an evaluation manifest asserting a constitutional operation `O`. The signature verifies. A naïve consumer concludes "`P` is authorized to do `O`." **This inference is invalid.** The signature establishes that `P` controls a key and produced these bytes. Whether `P` is *empowered* to do `O` — under some issuer, within some scope, for some purpose, in some jurisdiction, at this time, without having been revoked — is an **entirely separate question** that the signature cannot answer.

Authority is the missing concept. Before the Runtime can ever make a constitutional decision, it needs a first-class, auditable representation of *who is empowered to do what, granted by whom, within what limits, and whether that empowerment currently holds*. Building attestation, trust policy, or decisioning **before** fixing this representation would smuggle an implicit, unreviewed authority model into higher layers — exactly the anti-pattern Phase 1 discipline exists to prevent.

RFC-0007 therefore fixes the authority representation and its status semantics **first**, in isolation, so that every later layer consumes one explicit, deterministic model rather than inventing its own.

---

## 5. Scope

This document specifies:

- the **authority record** — a grant binding an issuer, a subject, one or more scopes and purposes, optional boundaries and jurisdiction, a temporal window, and delegation parameters;
- **authority principals** (issuers, subjects, delegates) and their identifiers;
- **authority scopes, purposes, boundaries, and jurisdiction**, and the deterministic **matching** of a grant against an authority *demand*;
- **delegation** and **authority chains**, including attenuation and depth;
- **expiry** and **revocation** as explicit, evidence-referenced signals;
- the minimal **authority status state model** and the **precedence** by which per-record, chain, and aggregate statuses combine;
- **missing-authority** and **conflicting-authority** resolution semantics;
- **authority evidence references** (opaque handles to supporting artifacts);
- **identifiers, versioning, and supersession**;
- the **serialization model** (canonical JSON over the Phase 1 substrate);
- **canonical examples** and **canonical test vectors** fixing expected status outcomes;
- the **boundaries** to signatures, attestations, trust policy, and constitutional decisions.

## 6. Non-goals

This document does **not** specify, and a conforming reading MUST NOT infer:

- **Allow/deny / authorization decisioning.** Authority status is an *input* to a later decision layer; producing a decision is out of scope (§26).
- **Enforcement.** Nothing here executes, blocks, or permits any action.
- **Attestation mechanics.** Only the *boundary* to attestation is described (§24); how attestations are formed, signed, or interpreted is a later RFC.
- **Trust-policy mechanics.** Only the *boundary* to trust is described (§25); which issuers/roots are believed, and with what weight, is a later RFC.
- **Key management.** No key generation, storage, loading, rotation, or discovery. Principals carry *key references* only (§9).
- **Revocation-discovery policy.** RFC-0007 defines revocation **as a status** and defines status **precedence**. It does **not** define whether revocation discovery is **open-world or closed-world**; that policy is deferred to **RFC-0011 Authority Resolution and Revocation** (§19, §34).
- **External registry / network lookup.** Revocation and evidence are represented as **explicitly supplied facts and opaque references**; this RFC defines no fetch, no directory, no online check (§19, §21).
- **Application-specific authority models.** The model is general; domain vocabularies (concrete scope grammars, jurisdiction taxonomies) are referenced abstractly and deferred (§34).
- **Constitution packaging.** Whether authority records ship inside constitution packages or are referenced externally is an open question (§34, OQ-1).

---

## 7. Terminology

- **Authority** — a *constitutional empowerment*: the standing of a subject to perform a class of constitutional operations, conferred by an issuer under stated limits. Authority is **not** identity, signature, attestation, trust, or a decision (§23–§26).
- **Authority record (grant)** — the typed, immutable data object that expresses one conferral of authority (§9–§22).
- **Principal** — a named party in the authority model: an **issuer**, a **subject**, or a **delegate** (§9–§11).
- **Issuer** — the principal that confers authority in a given record (§10).
- **Subject** — the principal to whom authority is conferred (§11).
- **Scope** — the bounded set of constitutional operations/resources a grant covers (§12).
- **Purpose** — the constitutional reason for which a grant may be exercised (§13).
- **Boundary** — an additional condition constraining exercise (context-, purpose-, or jurisdiction-bound) (§14).
- **Jurisdiction** — the domain within which a grant is valid (§15), primitive/opaque in this RFC.
- **Delegation** — an issuer authorizing a subject to further grant (a portion of) its authority (§16).
- **Authority chain** — an ordered sequence of records from a root issuer to the exercising subject (§17).
- **Authority demand** — the description of the authority a later layer *requires*: `(subject, scope, purpose, jurisdiction, as-of time)`. Analogous to the NAct authority demand (RFC-0001 §4.2.7) but generalized.
- **Admitted authority material** — the set of authority records and explicit facts (revocation/suspension facts, as-of time, boundary satisfiers) supplied to a resolver. The model reasons over this material only; it discovers nothing (cf. RFC-0002 INV-9).
- **Authority status** — one of `active`, `expired`, `revoked`, `suspended`, `indeterminate` (§20).
- **`indeterminate` authority** — the condition in which the Runtime **cannot determine** authority status from the admitted authority material. It does **not** mean authority is active, absent, denied, or revoked (§20.1). It is **absorbing** against a positive `active` conclusion and is dominated by determinate negatives (§20.3, §27, §28).
- **As-of time** — the instant at which authority is evaluated (supplied, analogous to RFC-0002 `verification_time`); this model reads **no clock**.

---

## 8. Authority Model Overview

The model has three layers, each **pure and deterministic** over its explicit inputs (no clock, no randomness, no I/O — matching Phase 1 and RFC-0005 §18):

1. **Representation.** The **authority record** (§9–§22) is a typed, immutable grant. Records are self-describing data; they contain references (to principals, keys, parents, evidence), never embedded secrets and never live lookups.

2. **Status derivation.** Given a record, an **as-of time**, and **explicitly supplied** revocation/suspension facts, a record has a deterministic **status** (§20). Given a **chain**, links combine under a fixed **precedence** into a chain status (§17, §20.3). This layer answers *"does this grant currently hold?"* — it does **not** answer *"should this action be allowed?"*.

3. **Resolution against a demand.** Given an **authority demand** and admitted authority material, resolution asks whether some valid chain **covers** the demand (scope ⊇, purpose ∈, jurisdiction ⊇, time ∈) and is `active`. The output is an **authority status / coverage condition**, not a decision. Missing coverage → `indeterminate` (§27); irreconcilable conflict → `indeterminate` for a later layer (§28).

**Core principle, restated normatively:** an `active` authority status MUST NOT be produced by fabrication. It MUST be the deterministic consequence of a located, valid, unrevoked, in-scope, in-purpose, in-jurisdiction, in-time chain. In every other case the model MUST report a determinate negative (`expired`/`revoked`/`suspended`) **or** `indeterminate` — never a guessed `active`.

**Dominance doctrine (carried from the substrate).** Consistent with RFC-0005 §16 (UNKNOWN absorbing) and the standing CTO ruling that *indeterminate dominates* across composition layers, authority resolution treats `indeterminate` as **absorbing against a positive conclusion**: the presence of an unresolved signal can never be overridden into `active`. Determinate negatives (`revoked`, `suspended`, `expired`) are stronger still and dominate both `indeterminate` and `active` (§20.3), so an `indeterminate` can never *mask* a determinate revocation.

---

## 9. Authority Principals

A **principal** is a named party. Principals are referenced, not embedded as identities-with-secrets.

```json
{
  "principal_id": "prn:issuer:root",
  "principal_kind": "issuer",
  "key_reference": "key:root:2026-01"
}
```

- `principal_id` — REQUIRED, a stable, non-empty string identifier. Its namespace/grammar is opaque to this RFC.
- `principal_kind` — REQUIRED, one of `issuer`, `subject`, `delegate`. `principal_kind` is **role-in-this-record**, not a global property: the same `principal_id` may be a `subject` in one record and an `issuer` in the next (that is precisely delegation, §16).
- `key_reference` — OPTIONAL, an opaque **reference** to a public key (a key id/URI/fingerprint), never key bytes and never a private key. It links a principal to the Phase 1 signature layer **as a locator only** (§23). Its presence does not imply the key was resolved or the record was verified.

Principals carry **no trust level and no authority level** (those are §25 and the record itself). Identity here is a name plus an optional key locator; **identity is not authority** (§23).

## 10. Authority Issuers

The **issuer** of a record is the principal conferring the authority. The issuer's *standing to confer* is established by one of:

- being the **root** of a chain that a later **trust layer** recognizes (recognition is out of scope, §25); or
- being the **subject** of a parent record that made it a **delegate** with delegation enabled and budget remaining (§16–§17).

This RFC fixes **how issuance is represented and chained**; it does **not** decide **which roots are recognized** — that is a trust-policy boundary (§25). An issuer that is neither a recognized root nor a valid delegate yields a chain that cannot resolve to `active` (§17, §20.3); the model reports this as a broken chain → `indeterminate`, never as a silent success.

## 11. Authority Subjects

The **subject** is the principal to whom the record confers authority. A subject:

- MAY be the party that will later present a verifiable signature (its `key_reference` linking the two), but the model does **not** require or assume this; and
- MAY itself become an issuer in a delegated child record iff the granting record permits delegation (§16).

The binding a record asserts is exactly *"issuer confers `<scopes/purposes>` upon subject, within `<boundaries/jurisdiction/window>`."* Nothing about the subject's identity or key, on its own, constitutes authority.

## 12. Authority Scopes

A **scope** bounds *what* a grant covers. To make matching deterministic and testable while leaving room for domain refinement, this RFC fixes a general, structured scope descriptor:

```json
{ "domain": "manifest", "operations": ["sign", "attest"], "resources": ["*"] }
```

- `domain` — REQUIRED non-empty string; the operation family.
- `operations` — REQUIRED non-empty array of non-empty strings; the covered operations. The single wildcard element `"*"` means *all operations in the domain*.
- `resources` — REQUIRED non-empty array; the covered resources, with `"*"` meaning *all resources*.

**Scope matching (deterministic).** A grant scope `G` **covers** a demand scope `D` iff:

1. `D.domain == G.domain`; **and**
2. every element of `D.operations` is in `G.operations`, or `G.operations == ["*"]`; **and**
3. every element of `D.resources` is in `G.resources`, or `G.resources == ["*"]`.

A record covers a demand's scope iff **any** of its scopes covers `D`. Matching is pure set/string containment; it introduces no ordering or inference. A demand scope not covered by any grant scope is a **scope mismatch** (§20, test vector AV-7), which yields no coverage — resolution reports `indeterminate` for that demand, never a downgraded "partial allow" (there is no allow here).

*(The concrete scope grammar — hierarchical resources, patterns beyond a single `"*"` — is deliberately minimal here and flagged for refinement, §34.)*

## 13. Authority Purposes

A **purpose** is the constitutional reason for which a grant may be exercised. It is a non-empty string identifier (`"purpose:onboarding"`); its taxonomy is opaque to this RFC.

- A record carries `purposes`: a REQUIRED non-empty array of purpose identifiers. The wildcard `"*"` means *any purpose* and MUST be used sparingly (it is the least attenuated grant).
- **Purpose matching:** a record covers a demand's purpose `p` iff `p ∈ record.purposes` or `record.purposes == ["*"]`.
- A **scoped-to-one-purpose** grant is simply a record whose `purposes` is a singleton (canonical example §30.2). A demand whose purpose is not covered yields no coverage → `indeterminate`, never a purpose substitution.

Purpose is **orthogonal** to scope: both MUST match for coverage. This separation lets the same operational scope be granted for one constitutional purpose but withheld for another.

## 14. Authority Boundaries

A **boundary** is an additional condition constraining exercise beyond scope/purpose/time. Boundaries make authority **context-bound**, **purpose-bound**, and **jurisdiction-bound**.

```json
{ "kind": "context", "reference": "ctx:region-eu", "satisfied_by": null }
```

- `kind` — REQUIRED; one of `context`, `purpose`, `jurisdiction` (extensible in a later RFC).
- `reference` — REQUIRED opaque handle naming the condition.
- `satisfied_by` — OPTIONAL opaque reference to the fact/evidence that would discharge the boundary; **not** evaluated here.

This RFC represents boundaries and defines their **effect on status resolution**: a boundary that is **not established** (its `satisfied_by` absent and not otherwise provided as an explicit fact to the resolver) makes the record's applicability to a demand **indeterminate** → contributes `indeterminate` (never assumed satisfied). This RFC does **not** define how a boundary is *checked* (that couples to context/attestation layers, §24) — only that an unestablished boundary can never be silently treated as met. This mirrors RFC-0006 EP-3 (integrity precedes exposure) and the never-guess rule (§27).

## 15. Authority Jurisdiction

**Jurisdiction** is the domain within which a grant is valid. In this RFC jurisdiction is a **primitive, opaque token** (`"jur:eu"`, `"jur:global"`), carried on the record and compared by:

- **Jurisdiction matching:** a grant with jurisdiction `J` covers a demand jurisdiction `d` iff `J == d` or `J == "jur:global"` (the explicit universal token). No hierarchy, inclusion lattice, or geographic reasoning is defined here.

Whether jurisdiction should remain primitive or be refined into a structured, hierarchical concept (with containment such as `jur:eu ⊂ jur:global`) is **OQ-4** (§34). Until then, a demand jurisdiction not matched yields no coverage → `indeterminate`.

## 16. Authority Delegation

**Delegation** lets a subject become an issuer of further (attenuated) grants. A record's delegation parameters:

```json
"delegation": { "delegable": true, "max_depth": 2 }
```

- `delegable` — REQUIRED boolean. If `false`, the subject MUST NOT issue child records; any purported child is a **broken chain** (§17).
- `max_depth` — REQUIRED when `delegable` is `true`; a non-negative integer bounding how many further delegations may follow **this** record. `0` means "may be exercised but not further delegated."

**Attenuation (non-amplification) rule.** A delegated child record MUST NOT exceed its parent. Normatively, for a child `C` with parent `P`:

- `C.scopes` MUST be covered by `P.scopes` (every child scope is covered per §12);
- `C.purposes ⊆ P.purposes` (or `P.purposes == ["*"]`);
- `C`'s jurisdiction MUST be covered by `P`'s (§15);
- `C`'s temporal window MUST lie within `P`'s effective window (§18) — the effective window is the **intersection** down the chain;
- `C.delegation.max_depth` MUST be `≤ P.delegation.max_depth − 1`.

A child that amplifies **any** dimension is **invalid** and breaks the chain (§17, AV-9). Delegation never widens authority; it only narrows or preserves it.

Whether delegation depth should be **bounded by the model itself** (a Runtime-wide cap) in addition to per-record `max_depth` is **OQ-2** (§34).

## 17. Authority Chains

An **authority chain** is an ordered list of records `[R0, R1, …, Rn]` where `R0` is a **root** (`parent_authority_id == null`) and each `Ri` (i > 0) links to `Ri-1`:

```json
"parent_authority_id": "auth:root:0001"
```

**Chain validity** (all REQUIRED):

1. **Linkage:** `Ri.parent_authority_id == R(i-1).authority_id`, and `Ri.issuer.principal_id == R(i-1).subject.principal_id` (the delegate becomes the next issuer).
2. **Delegation permission:** for each i > 0, `R(i-1).delegation.delegable == true` and depth budget holds (§16).
3. **Attenuation:** each `Ri` attenuates `R(i-1)` (§16).
4. **Presence:** every referenced parent is present in the admitted authority material; a missing parent is a **broken chain**.

**Chain status** is the combination of link statuses under the precedence of §20.3, over the **effective window** (intersection of link windows) and the **effective scope/purpose/jurisdiction** (the most-attenuated, i.e. the leaf's, which by rule 3 is covered by all ancestors). A chain resolves to `active` **iff** it is valid **and** every link is individually `active` at the as-of time. If validity fails at any point, the chain contributes **`indeterminate`** (it cannot establish authority) — unless a determinate negative link (`revoked`/`suspended`/`expired`) is present, which dominates (§20.3) and is reported as such. A broken chain never resolves to `active` and is never silently dropped in favor of a shorter valid-looking sub-chain (AV-9).

## 18. Authority Expiry

A record carries an OPTIONAL temporal window:

- `not_before` — RFC 3339 UTC string, OPTIONAL.
- `not_after` — RFC 3339 UTC string, OPTIONAL.

Given an **as-of time** `t` (supplied; the model reads no clock):

- `t ∈ [not_before, not_after)` → temporally **active** (subject to other signals).
- `t ≥ not_after` → **expired** (status `expired`, §20).
- `t < not_before` → **not-yet-active**: the record confers no authority yet. Per CTO ruling, RFC-0007 introduces **no `pending` state**; not-yet-active authority is treated as **`indeterminate`** (with reason `not_yet_active`), so nothing is fabricated. A distinct lifecycle state, if ever warranted, is left to a later RFC.
- `not_before`/`not_after` absent → that bound is unconstrained.
- **as-of time `t` itself absent or indeterminate** → the temporal predicate is `indeterminate` (never assumed in-window). This preserves the never-guess rule.

For a chain, the **effective window** is the intersection of all link windows (§17); expiry of any link expires the chain.

## 19. Authority Revocation

**Revocation** invalidates a grant before its natural expiry. This RFC represents revocation as an **explicit signal**, never a live lookup:

- A record MAY carry `revocation_reference`: an OPTIONAL opaque handle to revocation evidence.
- A resolver is supplied a set of **explicit revocation facts** — each naming an `authority_id` (and optionally an as-of instant from which revocation is effective). This mirrors RFC-0002 `revocation_facts` / RFC-0004 D5: revocation is data provided to the pure function, not fetched by it.

**Semantics:**

- If an explicit revocation fact names a record's `authority_id` effective at/before the as-of time → status `revoked` (§20). Revocation of a link revokes the chain (§20.3).

**Revocation-discovery policy is out of scope for RFC-0007.** RFC-0007 defines revocation **as a status** and defines status **precedence** (§20.3). It does **not** define whether revocation discovery is **open-world** (absent revocation facts mean not-revoked) or **closed-world** (a revocable grant with no revocation evidence available resolves to `indeterminate` for the revocation dimension). That policy — and whether revocation checking belongs in the Runtime core or an external adapter — is **deferred to RFC-0011 Authority Resolution and Revocation** (§34, OQ-3). Whatever RFC-0011 adopts, it MUST be explicit, deterministic, and auditable, and MUST NOT resolve the revocation dimension by silently assuming the more permissive answer without a recorded reason.

## 20. Authority Status States

### 20.1 The minimal state set

An authority (record, chain, or resolved demand) has exactly one status, drawn from this **final minimal set**:

| Status | Meaning |
|---|---|
| `active` | Established, in-window, unrevoked, unsuspended, and (for a chain) valid and attenuated. |
| `expired` | Determinately past its effective window (`t ≥ not_after`) (§18). |
| `revoked` | Determinately invalidated by an explicit revocation fact (§19). |
| `suspended` | Determinately, temporarily inactive by an explicit suspension fact or a superseding version (§22), without being revoked. |
| `indeterminate` | The Runtime **cannot determine** authority status from the admitted authority material: missing record, unestablished boundary, indeterminate/absent as-of time, not-yet-active window, broken chain, or an unresolved revocation dimension (per RFC-0011 policy). |

`active` is the **only** status that affirms authority. The determinate negatives (`expired`, `revoked`, `suspended`) are the ways authority is determinately **absent**. `indeterminate` is the one **unresolved** status.

**Meaning of `indeterminate` (normative).** `indeterminate` means the Runtime cannot determine authority status from the admitted authority material. It does **not** mean authority is active, absent, denied, or revoked. It is an honest non-answer, to be carried forward as an unresolved condition — never collapsed into any other status without new, admitted material.

### 20.2 `suspended` vs `revoked`

`revoked` is **terminal** for the affected grant; `suspended` is **temporary and reversible** and is used for (a) an explicit suspension fact, or (b) a version that has been **superseded** but not revoked (§22). A resolver treats both as non-`active`; the distinction is preserved for audit and for a later layer that may treat them differently.

### 20.3 Status precedence (combination)

When multiple signals bear on one grant, or multiple links form a chain, statuses combine under this **fixed precedence** (highest wins):

```
revoked  ►  suspended  ►  expired  ►  indeterminate  ►  active
```

Worked combination rules (per CTO ruling):

- `revoked` + `indeterminate` = **`revoked`**
- `suspended` + `indeterminate` = **`suspended`**
- `expired` + `indeterminate` = **`expired`**
- `indeterminate` + `active` = **`indeterminate`**

Rationale, and its consistency with the substrate:

- **Determinate negatives dominate `indeterminate`** so an `indeterminate` can never *mask* a revocation, suspension, or expiry. (A determinate "no" outranks "cannot determine.")
- **`indeterminate` dominates `active`** so a positive conclusion can never be reached while any required signal is unresolved. This is the authority-layer expression of RFC-0005 §16 UNKNOWN-absorption and the standing ruling that *indeterminate dominates* — an unavailable fact forces a non-affirmative outcome rather than a fabricated grant.
- **Among determinate negatives**, `revoked ► suspended ► expired` orders from most to least severe/terminal, so the reported reason is the strongest applicable.

This ordering is total and deterministic; the same admitted material always yields the same status.

## 21. Authority Evidence References

A record MAY reference the artifacts that evidence it, as **opaque references only**:

```json
"evidence_references": [
  { "type": "manifest",  "value": "manifest-0001" },
  { "type": "digest",    "value": "d733b4fe…" },
  { "type": "signature", "value": "signature-0001" }
]
```

- `type` — REQUIRED opaque string (`manifest`, `digest`, `signature`, `external`, …).
- `value` — REQUIRED opaque handle. It MAY name a Phase 1 artifact (a manifest id, a digest value, a signature id) or an external artifact.

This RFC defines **no resolution, dereferencing, fetching, or validation** of evidence references. They exist so a later layer can *locate* supporting material; presence of a reference asserts nothing about the referenced artifact's validity. Whether evidence should remain **opaque references only** in this RFC (as specified) or gain typed structure is **OQ-5** (§34).

## 22. Authority Identifiers and Versioning

- `authority_id` — REQUIRED, stable, non-empty string uniquely naming a grant. It is the linkage target for `parent_authority_id` (§17) and revocation facts (§19).
- `authority_version` — REQUIRED, non-empty string. A new version with the same `authority_id` **supersedes** prior versions.
- `canonicalization` — REQUIRED policy id of the record's canonical form (§29), e.g. `intentics-canonical-json/1`, matching the Phase 1 substrate.

**Supersession semantics.** For a given `authority_id`, resolution uses the **highest applicable version**. A superseded version is treated as `suspended` (§20.2) — non-`active`, non-terminal — unless independently revoked. If two versions present **conflicting** and non-orderable signals (e.g., version strings that do not establish precedence, or two "current" records), the model does **not** guess: it yields `indeterminate` for a later resolution layer (§28, AV-10).

---

## 23. Authority Relationship to Signatures

**Signature is not authority.** Phase 1's `EvaluationManifestSignatureVerifier` (and RFC-0004's verifier) establishes that a signature value checks out over exact canonical bytes under a caller-supplied verification function — i.e., **cryptographic possession or control** of a key.

An authority record MAY itself be canonicalized, digested, manifested, signed, and verified using the Phase 1 substrate. Doing so establishes the record's **authenticity and integrity** — that the issuer principal (via its `key_reference`) controlled the key over the grant bytes. It does **not** establish the issuer's **standing to grant** (that is chain + trust, §17, §25), nor that the grant currently holds (that is status, §20).

Therefore:

- A **verified signature over a manifest** proves the signer produced those bytes; it says nothing about the signer's authority for the operation (canonical example §30.6; test vector AV-5).
- A **verified signature over an authority record** proves the record is authentic; the record's *authority* still depends on chain validity, scope/purpose/jurisdiction/time coverage, and non-revocation.
- An **unsigned** authority record is not thereby "unauthorized" — it is *unauthenticated*; its status may still be `indeterminate` pending authentication, but authentication and authority remain distinct axes.

Signature verification is **necessary-but-not-sufficient** evidence in an authority determination, and it is supplied to this model only as **references and explicit facts**, never performed here.

## 24. Authority Relationship to Attestations

**Attestation is not authority.** An attestation (a later RFC) is a **signed claim about a fact** — e.g., "issuer `X` asserts that subject `Y` holds property `Z`." An attestation may serve as **evidence** that discharges a boundary (§14) or supports a grant (§21), but:

- an attestation *about* authority is still a claim, not the empowerment itself; and
- the mechanics of forming, signing, transporting, and interpreting attestations are **out of scope** (§6).

This RFC fixes only the **boundary**: authority records MAY carry opaque references to attestations as evidence (§21) or boundary satisfiers (§14), and a later attestation layer MAY *produce* such references — but attestation validity is never assumed here, and an unestablished attestation-backed boundary contributes `indeterminate` (§14, §27), never a satisfied condition.

## 25. Authority Relationship to Trust Policy

**Trust is not authority.** Trust policy (a later RFC) decides **which issuers/roots are believed, and with what weight**. Authority is the empowerment a record expresses, independent of whether its issuer is trusted.

- A grant from an **untrusted** issuer is still a *grant*; its **weight** is a trust-layer concern, not a reason for this model to alter the grant's representation or its intrinsic status.
- A **trusted** issuer that has granted nothing confers no authority; trust does not manufacture grants.
- **Root recognition** — deciding that a chain's root is a legitimate authority origin — is explicitly a trust-policy determination (§10) that this RFC references but does not make.

The boundary: this model produces **authority status and chain structure**; a trust layer consumes them (plus its policy) to weight or accept them. This RFC neither ranks issuers nor encodes a trust level on any principal (§9).

## 26. Authority Relationship to Constitutional Decisions

**Authorization decision is not authority.** A constitutional decision (a later phase) consumes authority status — together with the constitution's verdict (RFC-0003/0004/0005), integrity results (Phase 1), and trust (§25) — to produce an allow/deny/authorize outcome. That outcome is **out of scope** (§6).

Normatively: authority status is a **precondition and input** to decisioning, never the decision. `active` authority does **not** mean "allowed"; it means "the empowerment exists." `indeterminate` authority does **not** mean "denied"; it means "the empowerment could not be determined," which a decision layer MUST be able to represent as an **indeterminate/unresolved** decision input rather than a fabricated allow or deny. This preserves the substrate's honesty guarantee end-to-end: missing facts never become verdicts (RFC-0005 §14; RFC-0006 EP-5).

---

## 27. Missing Authority Semantics

**Missing authority MUST NOT be guessed.** Where a demand requires authority and no covering, valid, `active` chain can be located from the admitted authority material, the resolver MUST report status **`indeterminate`**, with a machine-readable reason, and MUST NOT fabricate an `active` grant, downgrade the demand, or substitute a different scope/purpose/jurisdiction.

Concretely, `indeterminate` (unresolved) arises from, at least:

- **no record** covering the demand's subject/scope/purpose/jurisdiction (§12–§15);
- a **broken chain** (missing parent, delegation not permitted, amplification) (§17);
- an **unestablished boundary** (§14);
- an **indeterminate/absent as-of time** or **not-yet-active** window (§18);
- an **unresolved revocation dimension** (per RFC-0011 policy) (§19).

`indeterminate` is **absorbing against `active`** (§20.3): it can never be overridden into a positive conclusion. It is, however, dominated by determinate negatives so that a locatable `revoked`/`suspended`/`expired` signal is reported in preference to a bare `indeterminate`.

This is the direct authority-layer analogue of RFC-0006 EP-5 and RFC-0005 §14: an absent fact yields an honest non-answer, never a manufactured one. Later layers (decision, §26) MUST be able to carry this unresolved condition forward as indeterminate rather than collapsing it to allow or deny.

## 28. Conflicting Authority Semantics

Authority signals may **conflict**: e.g., an `active` grant plus a revocation fact for the same `authority_id`; two versions each presenting as current (§22); or overlapping grants with divergent windows/scopes.

Resolution proceeds deterministically:

1. **Precedence-resolvable conflicts** are resolved by §20.3. A revocation of a grant beats that grant's `active` window → `revoked`. A superseded version beats an older one → the newer governs; the older is `suspended`. These are *not* true conflicts once precedence applies.

2. **Existential coverage across independent grants.** Authority for a demand exists iff **some** valid chain covers it and is `active`. An unrelated `expired` grant for the same subject does not negate an independent `active` one; a revocation targeting grant `A` does not touch independent grant `B`. Resolution is existential over valid chains, conservative within each chain.

3. **Genuinely irreconcilable conflict** — signals that §20.3 and existential coverage cannot order (e.g., two non-orderable "current" versions with contradictory scopes; a revocation whose effective time is itself indeterminate) — MUST resolve to **`indeterminate`**, explicitly flagged for a **later resolution/trust layer** (RFC-0011). The model MUST NOT pick a side by default, MUST NOT prefer the more permissive record, and MUST NOT prefer the more restrictive one silently; it records the conflict and defers (AV-10).

This keeps conflict handling deterministic and auditable while refusing to fabricate a resolution the data does not support — again mirroring "indeterminate dominates."

## 29. Serialization Model

Authority records reuse the **Phase 1 canonical-JSON substrate** so they are digestible, manifestable, signable, and verifiable by existing machinery.

- An authority record serializes to a JSON object with **string / boolean / array / nested-object** leaves; there is **no null-as-value** — absence is omission (matching RFC-0006 §7.1 and the substrate's string-typed records), so canonicalization has no number/format ambiguity. (Where a field such as `parent_authority_id` is shown as `null` in illustrative JSON, the canonical form **omits** the absent field rather than serializing a null.)
- The **canonical form** is UTF-8 bytes of canonical JSON with **recursively sorted object keys** and **stable compact separators**, per RFC-0001 D-2 (RFC 8785 JCS) / the Phase 1 `intentics-canonical-json/1` policy. Array order (e.g. `scopes`, chain link order) is **preserved and significant**; object-key order is **not** (canonicalization sorts it).
- The `canonicalization` field (§22) records the policy id, exactly as Phase 1 digests/manifests do.
- Because the record is canonicalizable, the Phase 1 pipeline applies unchanged: `record → canonical bytes → digest → manifest → signature → signature verification`. **Signing/verifying an authority record establishes authenticity, not authority** (§23).

A record's serialization is deterministic: equal record content always yields identical canonical bytes (a REQUIRED property, so digests and signatures over records are stable and comparable).

## 30. Canonical Examples

*(Illustrative data; identifiers and windows chosen for clarity. As-of time `t = 2026-07-07T00:00:00Z` unless stated. Illustrative `null` fields are omitted from the canonical form, §29.)*

### 30.1 Direct authority grant (issuer → subject)

```json
{
  "authority_id": "auth:root:0001", "authority_version": "1",
  "canonicalization": "intentics-canonical-json/1",
  "issuer":  { "principal_id": "prn:issuer:root", "principal_kind": "issuer", "key_reference": "key:root:2026-01" },
  "subject": { "principal_id": "prn:subject:alice", "principal_kind": "subject" },
  "scopes":  [ { "domain": "manifest", "operations": ["*"], "resources": ["*"] } ],
  "purposes": ["*"], "jurisdiction": "jur:global",
  "delegation": { "delegable": true, "max_depth": 2 },
  "parent_authority_id": null,
  "not_before": "2026-01-01T00:00:00Z", "not_after": "2027-01-01T00:00:00Z",
  "boundaries": [], "revocation_reference": null, "evidence_references": [], "metadata": {}
}
```
Resolution at `t` for demand `(alice, manifest/sign, "*", jur:global)`: chain `[auth:root:0001]` valid, in-window, unrevoked → **`active`**.

### 30.2 Scoped grant limited to one purpose

```json
{
  "authority_id": "auth:scoped:0002", "authority_version": "1",
  "canonicalization": "intentics-canonical-json/1",
  "issuer":  { "principal_id": "prn:issuer:root", "principal_kind": "issuer" },
  "subject": { "principal_id": "prn:subject:bob", "principal_kind": "subject" },
  "scopes":  [ { "domain": "manifest", "operations": ["sign"], "resources": ["*"] } ],
  "purposes": ["purpose:onboarding"], "jurisdiction": "jur:eu",
  "delegation": { "delegable": false, "max_depth": 0 },
  "parent_authority_id": null,
  "not_before": "2026-01-01T00:00:00Z", "not_after": "2027-01-01T00:00:00Z",
  "boundaries": [], "revocation_reference": null, "evidence_references": [], "metadata": {}
}
```
Demand `(bob, manifest/sign, purpose:onboarding, jur:eu)` → **`active`**. Demand `(bob, manifest/sign, purpose:reporting, jur:eu)` → purpose mismatch → **`indeterminate`** (§27).

### 30.3 Grant with expiry

Record `auth:temp:0003` with `not_after: "2026-06-01T00:00:00Z"`. At `t = 2026-07-07` → `t ≥ not_after` → **`expired`** (§18).

### 30.4 Revoked grant

Record `auth:root:0001` (as §30.1) plus an explicit revocation fact `{ "authority_id": "auth:root:0001", "effective": "2026-05-01T00:00:00Z" }`. At `t` → **`revoked`** (§19); dominates its otherwise-`active` window (§20.3).

### 30.5 Delegated authority chain

```
[ auth:root:0001  (root: root → alice, delegable, depth 2, scope manifest/*),
  auth:deleg:0004 (alice → carol, parent auth:root:0001, scope manifest/sign ⊆ root, depth ≤ 1) ]
```
`auth:deleg:0004` attenuates the root (narrower scope, depth decremented). Demand `(carol, manifest/sign, "*", jur:global)` at `t`: chain valid, both links `active` → **`active`** (AV-8).

### 30.6 Valid signature, no constitutional authority

A principal `prn:subject:mallory` presents an `EvaluationManifestSignature` that the Phase 1 verifier confirms `verified = true` over the manifest. **No** authority record names `mallory` as subject for `manifest/sign`. Authority resolution for the demand → **`indeterminate`** (§27), despite the valid signature. This is the motivating case (§4): signature ✓, authority ✗ (AV-5).

### 30.7 Missing authority → indeterminate

Demand `(dave, manifest/attest, purpose:audit, jur:eu)` with empty admitted material (or no covering record). Resolution → **`indeterminate`** with reason `no_covering_grant`; the resolver fabricates nothing (§27) (AV-4).

### 30.8 Conflicting signals → defer, don't guess

Two records share `authority_id: auth:dup:0005` with versions `"1"` and `"1"` (non-orderable), presenting contradictory scopes (`operations:["sign"]` vs `operations:["attest"]`), neither revoked. Resolution cannot order them by §22/§20.3 → **`indeterminate`**, flagged `conflicting_records` for a later layer (§28) (AV-10). *(Had one been version `"2"`, §22 supersession would resolve it deterministically instead.)*

## 31. Canonical Test Vectors

As-of time `t = 2026-07-07T00:00:00Z`. "Expected" is the resolved authority status for the stated demand. These vectors are **normative expectations** a conforming implementation MUST reproduce.

| Vec | Scenario | Inputs (record / signals) | Demand | Expected |
|---|---|---|---|---|
| **AV-1** | Active authority | §30.1 root, in-window, unrevoked | `(alice, manifest/sign, "*", jur:global)` | `active` |
| **AV-2** | Expired authority | §30.3, `not_after` in past | `(subject, manifest/sign, "*", jur:global)` | `expired` |
| **AV-3** | Revoked authority | §30.4, explicit revocation fact | `(alice, manifest/sign, "*", jur:global)` | `revoked` |
| **AV-4** | Indeterminate / missing | empty or non-covering admitted material (§30.7) | `(dave, manifest/attest, purpose:audit, jur:eu)` | `indeterminate` |
| **AV-5** | Valid signature, missing authority | Phase 1 `verified=true`; no covering grant (§30.6) | `(mallory, manifest/sign, "*", jur:global)` | `indeterminate` (authority); signature status orthogonal |
| **AV-6** | Scoped match | §30.2 | `(bob, manifest/sign, purpose:onboarding, jur:eu)` | `active` |
| **AV-7** | Scoped mismatch | §30.2 | `(bob, manifest/sign, purpose:reporting, jur:eu)` | `indeterminate` |
| **AV-8** | Delegated chain | §30.5, valid attenuated chain | `(carol, manifest/sign, "*", jur:global)` | `active` |
| **AV-9** | Broken delegation | §30.5 but child amplifies scope to `["*"]`, or parent `delegable:false`, or parent absent | `(carol, manifest/sign, "*", jur:global)` | `indeterminate` (broken chain) |
| **AV-10** | Conflicting records | §30.8, two non-orderable current records, contradictory scopes | `(subject, manifest/*, …)` | `indeterminate` (deferred) |

Notes: AV-3 vs AV-9 confirm precedence (§20.3): a determinate `revoked` outranks `indeterminate`, while a broken chain with no determinate negative yields `indeterminate`. AV-5 confirms the axis separation (§23): a `verified` signature never upgrades authority. AV-7/AV-9/AV-10 confirm the never-guess rule (§27–§28).

## 32. Security Considerations

- **Signature ≠ authority is a safety boundary.** By making authority a distinct, explicit concept (§23), the model prevents the most dangerous confused-deputy error: treating cryptographic control as constitutional empowerment. A later layer cannot *accidentally* authorize from a bare signature.
- **Never-guess prevents privilege fabrication.** Missing/broken/unresolved authority yields `indeterminate`, never `active` (§27). An attacker cannot obtain authority by *omitting* records, breaking a chain, or withholding a boundary satisfier — absence never helps them.
- **Determinate negatives dominate `indeterminate`** (§20.3), so an attacker cannot *hide* a revocation or suspension behind an induced `indeterminate`; a locatable revocation is always reported.
- **Non-amplification bounds delegation blast radius.** Attenuation (§16) guarantees a delegate can never exceed its delegator; a compromised delegate cannot widen scope, purpose, jurisdiction, time, or depth.
- **No live lookup, no ambient authority.** Revocation and evidence are explicit inputs/opaque references (§19, §21); the model performs no network I/O, eliminating fetch-time attack surface and non-determinism, and preventing "authority by reachable directory."
- **No secret material.** Principals carry key *references* only (§9); like Phase 1 objects, authority records are safe to share, log, and transmit.
- **Auditable determinism.** Every status is a pure function of admitted material under a total precedence, so any resolution can be independently reproduced and reviewed — a prerequisite for constitutional accountability.
- **Deferred conflicts are surfaced, not silently chosen** (§28), so an ambiguous authority state cannot be quietly resolved in an attacker's favor.

## 33. Compatibility with the Phase 1 Integrity Substrate

- **Reuses, does not modify, Phase 1.** Authority records serialize under the same canonical-JSON policy (§29) and flow through the existing `record → digest → manifest → signature → verification` pipeline unchanged. No Phase 1 module is altered by this RFC.
- **Consumes Phase 1 outputs as references/facts.** Signature-verification outcomes, manifest ids, and digests appear only as opaque `evidence_references` (§21) or explicit facts (§19, §23) — never re-computed here.
- **Preserves the honesty invariant end-to-end.** RFC-0005 §14 (missing → indeterminate), RFC-0006 EP-5 (out-of-schema → error, missing → honest UNKNOWN), and the CTO-ruled UNKNOWN-absorption doctrine extend into the authority layer as §27–§28 and §20.3. The substrate never guessed; neither does authority.
- **Purity parity.** Status derivation and resolution are clock-free, randomness-free, I/O-free pure functions over admitted material (§8), matching Phase 1's pure evaluation layers; any operational timestamping (as-of time capture) belongs to a construction/entry layer, not to resolution — mirroring the Phase 1 pure/operational split.
- **Additive layering.** Nothing here creates decisioning, enforcement, attestation, or trust behavior; those remain later, separately reviewed layers, exactly as Phase 1 deferred verification until its substrate was fixed.

## 34. Open Questions

- **OQ-1 — Packaging vs. external reference.** Should authority records be packaged **inside constitution packages** (shipped and versioned with the constitution) or **referenced externally** (resolved by handle)? Packaging aids reproducibility and offline determinism; external reference aids revocation freshness and reuse. *Deferred to the constitution-package RFC; affects §21/§29.* **(Open.)**
- **OQ-2 — Bounded delegation depth.** Beyond per-record `max_depth` (§16), should the Runtime impose a **global maximum delegation depth** to bound chain length categorically (defense-in-depth, simpler audit) — and if so, what value and is it configurable? **(Open.)**
- **OQ-3 — Revocation-discovery policy and locus.** Should revocation discovery be **open-world** (absent facts ⇒ not-revoked) or **closed-world** (a revocable grant lacking revocation evidence ⇒ `indeterminate`), and should revocation checking live in the **Runtime core** or an **external adapter**? RFC-0007 fixes revocation as a status and its precedence but leaves discovery policy unspecified. *Deferred to **RFC-0011 Authority Resolution and Revocation** (§19).* **(Open.)**
- **OQ-4 — Jurisdiction: primitive vs. structured.** Should jurisdiction remain an **opaque primitive token** with equality/`global` matching (§15), or be refined into a **structured, hierarchical** concept (containment lattice, e.g. `jur:eu ⊂ jur:global`) in a later RFC? Structuring adds power but also a taxonomy and matching grammar to specify. **(Open.)**
- **OQ-5 — Evidence opacity.** Should authority **evidence references remain opaque handles only** in this RFC (as specified, §21), or gain typed structure/validation now? Keeping them opaque preserves the boundary to attestation (§24); typing them may be premature before the attestation RFC exists. **(Open.)**

*(Resolved in v0.2 and removed: the v0.1 `unknown`-vs-`indeterminate` terminology question — the state is now `indeterminate` throughout, per CTO ruling.)*

---

*End of RFC-0007 v0.2 (Draft — for CTO architecture review). No implementation; no Runtime source changes.*
