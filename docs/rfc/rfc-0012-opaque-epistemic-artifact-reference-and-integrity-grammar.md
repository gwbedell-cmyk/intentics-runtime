# RFC-0012: Opaque Epistemic Artifact Reference and Integrity Grammar

| | |
|---|---|
| **RFC** | 0012 |
| **Title** | Opaque Epistemic Artifact Reference and Integrity Grammar |
| **Category** | Standards Track (Normative) |
| **Status** | **Accepted** |
| **Version** | 1.0 |
| **Date** | 2026-07-12 |
| **Editor** | Intentics Runtime — Specification Editor |
| **Applies to** | Intentics Runtime; verification of NAct format version `1` |
| **Depends on** | RFC-0001 (Accepted, v1.0), RFC-0002 (Accepted, v1.0), RFC-0003 (Accepted, v1.0) |
| **Amends** | RFC-0002 §4.2.5, §4.2.6, §5; RFC-0003 §3.4, §4.3; resolves the requirement-matching slice of RFC-0003 OQ-3 |
| **Ratifies** | CTO rulings R-1, R-2, O-1, O-2, O-3 |

## Status of This Memo

This document is a **normative specification**. It is **Accepted** as version **1.0**;
its rulings (R-1, R-2, O-1, O-2, O-3) are incorporated as the settled decisions below.
Conforming implementations MUST follow it. It authorizes Sub-Sprint 74b-2 (the
requirement presence/integrity evaluator) and nothing beyond it.

It exists because Sub-Sprint 74b scope verification proved that the RFC-0003 §4.3
requirement presence/integrity **evaluator** could not be implemented deterministically
until the artifact reference grammar, the type-match relation, and the artifact
integrity grammar for **testimony and evidence** were fixed. RFC-0002 (§4.2.5/§4.2.6)
declares these artifacts *opaque* and fixes no hash function, canonicalization, or
address encoding; RFC-0003 (§3.4) defers the type taxonomy to OQ-3. This document
supplies exactly the missing grammar, and no more.

This is a **design specification only**. It contains no implementation and no
pseudocode.

## Abstract

RFC-0001 (D-6) establishes that testimony and evidence are referenced by
content-addressed `{hash, type}` pairs and that a **constitution** — not the NAct —
declares which types must be present and integrity-valid. RFC-0002 (§4.2.5, §4.2.6, §5,
OM-5, INV-5) establishes that a LegitimacyContext supplies these artifacts keyed by
content address, that each artifact's content MUST hash to its key, and that an artifact
failing this check is treated as absent. RFC-0003 (§3.4, §4.3) establishes that a
requirement names a testimony/evidence **type** that must be present and
integrity-valid, with the three-valued outcome *met* / *unmet* / *indeterminate*.

This document fixes, for opaque testimony/evidence artifacts: the **presence source**
(NAct-reference-driven, context-resolved — R-1); the **type-token grammar and match
relation** (validate → NFC → UTF-8 → exact byte equality — R-1); the **carriage** of
artifacts (opaque JSON values — O-3); the **integrity grammar** (RFC 8785 JCS →
domain-separated preimage → SHA-256 → base32lower → the versioned `ea1:` address — R-2);
the handling of **duplicates, missing, malformed, mismatch, and unsupported versions**;
and the complete mapping into the three-valued outcome (O-1). Every rule is fail-closed:
no ambiguous, malformed, unverifiable, duplicated, mismatched, or unsupported input may
produce *met*.

---

## 1. Introduction

### 1.1 Purpose

Verification is a pure function of `(NAct, LegitimacyContext)` (RFC-0001 INV-6). One
condition of a *valid* adjudication is that every requirement declared by the applicable
constitution is satisfied — an admitted observation of the required type is **present**
and **integrity-valid** (RFC-0003 §4.3). This document specifies exactly the machinery
that answers "present and integrity-valid" for an *opaque* testimony/evidence artifact,
and nothing else.

### 1.2 Scope

**In scope (normative):** the governed artifact families; family-by-collection
semantics; NAct-reference-driven, context-resolved presence; the type-token grammar and
NFC/UTF-8 byte-equality match; JSON-value carriage; RFC 8785 canonicalization; the exact
domain-separated hash preimage; SHA-256; lowercase unpadded RFC 4648 base32; the `ea1:`
address grammar and version semantics; duplicate/missing/malformed/mismatch/
unsupported-version handling; and the complete three-valued mapping.

**Out of scope:** the DirectVerifier, authority/trust resolution, signature verification,
μ/ξ scoring, and RFC-0001–RFC-0004 closure (Sub-Sprint 74c); any change to the
Constitution content-address format, the NAct/issuer-key `na1:`/`ik1:` grammar, the JCS
*policy*, CRL semantics, or the `VerificationInput` / `VerificationResult` /
`LegitimacyContext` / `NAct` schemas; the broader OQ-3 taxonomy (namespacing beyond
family separation, version *ordering*, subtyping).

### 1.3 Relationship to existing content-address families

Two content-address grammars already exist and MUST NOT be reused for this family
(R-2 — different families carry different canonicalization commitments):

1. **Constitution address** — `b + base32lower(multihash_sha2_256(jcs_bytes))`:
   multibase/multihash over RFC 8785 JCS bytes of a *structured* Constitution.
2. **NAct / issuer-key** — `na1:` / `ik1:`: a bespoke tag then unpadded lowercase RFC
   4648 base32 of the **raw** SHA-256 digest (no multibase, no multihash).

This document defines a **third, domain-separated family**, the `ea1:` epistemic-artifact
address (§6). Its digest preimage and address encoding are distinct from both existing
families, and its `ea1:` tag collides with no existing prefix (verified against the RFC
and repository namespaces at ratification).

---

## 2. Settled Premises (restated, not re-litigated)

- **P-1 (RFC-0001 D-6).** A testimony/evidence reference is a content-addressed
  `{ hash, type }`. The **constitution** declares required types; the NAct carries
  references.
- **P-2 (RFC-0002 §4.2.5/§4.2.6).** `resolved_testimony` and `resolved_evidence` are
  artifacts **keyed by content address**, **opaque** to the runtime; keys are unique;
  each artifact's content MUST hash to its key.
- **P-3 (RFC-0002 §5).** Given `{hash, type}`, look it up in the relevant collection and
  confirm the content hashes to `hash`; **absent or mismatched content is
  unobservable**; if the constitution requires that item, the NAct MUST NOT be *valid*.
- **P-4 (RFC-0002 OM-5 / INV-5).** A resolved artifact that fails its content-address
  check MUST be treated as **absent**.
- **P-5 (RFC-0002 OM-4 / INV-6).** An unobservable fact is surfaced, never assumed, and
  never silently resolved to *valid*.
- **P-6 (RFC-0003 §4.3).** A requirement is *met*, *unmet*, or *indeterminate*. This
  vocabulary is fixed.

---

## 3. Governed Artifact Families (O-2, O-3)

This document governs exactly two opaque epistemic artifact families:

- **testimony** — artifacts admitted through `LegitimacyContext.resolved_testimony`,
  referenced by an NAct's `testimony_reference`;
- **evidence** — artifacts admitted through `LegitimacyContext.resolved_evidence`,
  referenced by an NAct's `evidence_reference`.

**Family is fixed by collection (O-2).** A testimony reference resolves **only** against
`resolved_testimony`; an evidence reference resolves **only** against `resolved_evidence`.
An artifact in one collection MUST NOT satisfy a reference of the other family, even if
its type token or content is identical. The type token identifies artifact **type only
within a family**; family is never redundantly encoded inside the token.

**Carriage is an opaque JSON value (O-3).** An epistemic artifact is retained as an
opaque JSON value (not a raw byte payload); this preserves the existing
`LegitimacyContext` representation and needs no schema change. *Opaque* means the
evaluator does not interpret the artifact's domain meaning; it does **not** mean the
artifact lacks a defined representation or integrity calculation. The runtime uses the
artifact's content solely to (a) compute its `ea1:` address (§6) and (b) — via the
reference that points to it — match a requirement's type. The artifact's content is
inert: it is never executed, parsed-for-meaning, or otherwise acted on.

---

## 4. Reference and Type-Token Grammar

### 4.1 Reference structure (settled by P-1)

An epistemic artifact reference is `{ hash, type }` (the repository's `NActReference`):
`hash` is the required `ea1:` content address (§6); `type` is a type token (§4.2). An
NAct carries zero or more such references in `testimony_reference` and
`evidence_reference`. This structure is unchanged.

### 4.2 Type-token grammar and match (R-1)

- **T-1 Token validity.** A type token is a **non-empty** string that contains **no**
  Unicode whitespace and **no** control, format, surrogate, private-use, or unassigned
  code point (general categories `Cc`, `Cf`, `Cs`, `Co`, `Cn`, and any `Z*`). Any other
  string is a **malformed** type token.
- **T-2 Match relation.** To compare two **valid** tokens: (1) normalize each to Unicode
  **NFC**; (2) encode each as **UTF-8**; (3) require **exact byte equality**. Matching is
  case-**sensitive**. There is no subtype, prefix, substring, case-insensitive, alias,
  semantic, or family-crossing compatibility. A malformed token never matches.
- **T-3 Family.** Family is established by the reference list / collection (O-2, §3),
  not by the token.
- **T-4 Versioning.** If a token carries a version component, version equality is byte
  equality under T-2. Version ordering / compatibility is **not** defined here; only an
  exact match is *met*.

*(Non-NFC input is valid and is normalized by T-2; it is not malformed. Two tokens that
differ only by Unicode normalization form therefore match.)*

---

## 5. Presence and Match (R-1 — Option A: NAct-reference-driven, context-resolved)

An epistemic requirement of type `T` is evaluated against the NAct's epistemic
references (both families) and the LegitimacyContext's resolved collections. The NAct
**declares** what artifact is required; the LegitimacyContext **supplies** the artifact
used to satisfy it.

- **PR-1 Applicable reference.** A reference is *applicable* to a requirement iff its
  `type` is a valid token that **matches** `T` under §4.2. Malformed-type references are
  not applicable.
- **PR-2 Exactly one.** Presence requires **exactly one** applicable reference across
  both families. Zero applicable references → the artifact is **absent**. More than one
  applicable reference → **ambiguous** (§7 duplicate rules).
- **PR-3 Required address.** The applicable reference's `hash` is the **required
  address**; it MUST be a syntactically valid `ea1:` address of a supported version
  (§6).
- **PR-4 Candidate.** The candidate artifact is the entry stored under the required
  address in the collection of the applicable reference's family (§3). Because keys are
  unique (P-2) there is at most one candidate.
- **PR-5 Integrity.** Presence is **integral** iff recomputing the candidate's `ea1:`
  address (§6) equals the required address exactly (P-3/P-4, I-1).

Presence MUST NOT be inferred from display-name similarity, free-text mention, model
interpretation, partial identifier match, type coercion, a related-but-nonidentical
artifact, or any external lookup. No context-only type index is introduced and the
`LegitimacyContext` schema is unchanged.

---

## 6. Integrity and the `ea1:` Address Grammar (R-2)

The epistemic-artifact content address is computed as follows over an opaque JSON
artifact value `v`:

1. **Canonicalize.** Produce the RFC 8785 (JCS) canonical UTF-8 bytes of `v` using the
   shared `jcs-rfc8785/1` primitive. (JCS is reused as a **canonicalization primitive**;
   the Constitution *address* grammar is **not** reused.)
2. **Domain-separate.** Form the preimage as the fixed ASCII domain tag with an explicit
   NUL terminator, immediately followed by the JCS bytes:

   ```text
   intentics:epistemic-artifact:v1\0  ||  jcs_utf8_bytes(v)
   ```

   where `\0` is a single `0x00` byte. The tag is fixed ASCII with an explicit
   terminator so concatenation is unambiguous.
3. **Digest.** Compute **SHA-256** over the domain-separated preimage.
4. **Encode.** Encode the 32-byte digest as **lowercase, unpadded RFC 4648 base32**
   (alphabet `a-z2-7`, no `=` padding), with **no** multibase and **no** multihash
   wrapping.
5. **Prefix.** The address is `ea1:` followed immediately by that base32 payload:

   ```text
   ea1:<lowercase-unpadded-base32-sha256>
   ```

**Grammar and version semantics.**

- **A-1.** A well-formed `ea1:` address is the literal prefix `ea1:` followed by a
  non-empty payload drawn solely from `a-z2-7`.
- **A-2.** The version is carried by the tag: `ea1` is version 1. An address whose tag
  is `ea` followed by a different version number (e.g. `ea2:`) is a **recognized but
  unsupported** version. A string that is neither is **malformed**.
- **A-3 Domain separation (mandatory).** The `ea1:` preimage (domain tag + JCS bytes),
  digest scope, and encoding are distinct from the Constitution address and the
  `na1:`/`ik1:` grammar. An address of one family MUST NOT validate as another. Any
  future family or address grammar MUST be explicitly versioned and domain-tagged.
- **A-4 Reuse primitives, not families.** Implementations MUST reuse the existing JCS
  and SHA-256 primitives and MUST NOT reimplement hashing or canonicalization, and MUST
  NOT reuse the Constitution, `na1:`, `ik1:`, Evaluation-Record, or Manifest address
  grammars.
- **A-5 Integrity is recomputation.** An artifact keyed under address `A` is integral iff
  recomputing its `ea1:` address over `A`'s own JSON value yields exactly `A`
  (P-2/P-3/P-4). Presence does not imply integrity; a matching type does not imply
  matching content; a trusted context does not imply every artifact is integral.
- **A-6 No cryptographic backend.** `ea1:` integrity is a digest recomputation, not
  signature verification. This document introduces **no** cryptographic signature
  backend.

`ea1:` is a content-integrity address for an opaque epistemic artifact. It is **not** an
NAct identifier, Constitution identifier, issuer-key identifier, or general artifact
identifier.

---

## 7. Three-Valued Outcome Mapping (O-1)

The evaluator returns the existing `ConstitutionRequirementStatus` (*met* / *unmet* /
*indeterminate*). It is fail-closed: no missing, malformed, duplicated, mismatched,
unsupported, or unverifiable input may produce *met*. A **wrong-typed argument** to the
evaluator (not a requirement / not the evaluation input) is a caller programming error
and is raised as a structured exception — it is never one of the three truth values.

### 7.1 `met`

Return **met** only when **all** hold: the requirement's type token is valid; there is
**exactly one** applicable reference (§5); that reference's required address is a valid,
supported `ea1:` address; the corresponding collection contains a candidate under that
address; the candidate is a valid JSON value that canonicalizes; and the candidate's
recomputed `ea1:` address **equals** the required address (integral). No duplicate or
ambiguity condition exists.

### 7.2 `unmet`

Return **unmet** when evaluation completes reliably and establishes non-satisfaction:

- **U-1 Absent (no reference).** The type token is valid but **no** applicable reference
  exists.
- **U-2 Ambiguous references.** **More than one** applicable reference exists (duplicate
  or multiple), including exact duplicates — ambiguity cannot satisfy an authority-
  sensitive requirement, and references are **not** silently deduplicated.
- **U-3 Absent (no artifact).** Exactly one applicable, valid reference exists but the
  collection holds **no** candidate under its required address.
- **U-4 Address mismatch.** A candidate exists and canonicalizes, but its recomputed
  `ea1:` address **differs** from the required address (P-4/INV-5; O-1). A successfully
  verified non-equality is *unmet*, not *indeterminate*.

*(A candidate can never be of the wrong family: by PR-4 the candidate is drawn from the
applicable reference's own family collection, so a cross-family match is structurally
impossible.)*

### 7.3 `indeterminate`

Return **indeterminate** when the evaluator cannot safely establish satisfaction or
ordinary non-satisfaction because the relevant input or mechanism is unusable or
unsupported:

- **I-1 Malformed requirement type token** (violates T-1).
- **I-2 Malformed required address** — the single applicable reference's `hash` is not a
  well-formed `ea1:` address (A-1).
- **I-3 Unsupported address version** — the required address is a recognized `ea`-family
  address of an unsupported version (A-2).
- **I-4 Uncanonicalizable candidate** — the candidate under the required address is not a
  JCS-canonicalizable JSON value (unsupported representation / canonicalization failure).
- **I-5 Internal evaluation failure** that prevents a reliable comparison.

No *indeterminate* condition may be promoted to *met*.

### 7.4 Missing / malformed separation (mandatory)

- valid requirement + absent artifact → **unmet** (U-1/U-3);
- malformed requirement type token → **indeterminate** (I-1);
- valid requirement + valid non-matching artifact/reference → **unmet** (U-1/U-4);
- malformed required address → **indeterminate** (I-2);
- unsupported address version → **indeterminate** (I-3);
- successfully verified integrity mismatch → **unmet** (U-4).

---

## 8. Duplicate Rules (explicit)

- **D-1.** Duplicate applicable references (same family, type, and address) → **unmet**
  (U-2). Exact duplicates are still duplicates; storage/byte equivalence does not make
  repeated logical entries unique.
- **D-2.** More than one applicable reference of any kind (same type, differing address,
  or spanning families) → **unmet** (U-2).
- **D-3.** Multiple context artifacts under the same required address cannot occur —
  collection keys are unique (P-2); the single required address selects at most one
  candidate.
- **D-4.** Unrelated additional artifacts in a collection (not under the required
  address) are ignored and never affect the outcome.
- **D-5.** The evaluator MUST NOT silently deduplicate authority-sensitive inputs.

---

## 9. Fail-Closed Invariants

- **B-INV-1.** Ambiguity, malformed input, an unverifiable mechanism, a duplicate, a
  mismatch, or an unsupported version never yields *met*.
- **B-INV-2.** Presence alone does not establish integrity (A-5); integrity alone does
  not establish type compatibility (§5); all of a single applicable reference, an
  integral candidate, and an exact type match are required for *met* (§7.1).
- **B-INV-3.** Structured errors (wrong-typed arguments) are never truth values; every
  epistemic-data defect maps to *unmet* or *indeterminate* (§7), never a false grant.
- **B-INV-4.** Existing canonicalization and address grammars are unchanged; the `ea1:`
  family is explicitly versioned and domain-separated (A-3).
- **B-INV-5.** The evaluator is deterministic and closed: no clock, randomness, network,
  filesystem, or environment; every artifact, type, and version is supplied through
  immutable input.
- **B-INV-6.** Artifact content is inert: no `eval`/`exec`, dynamic import, arbitrary
  deserialization, subprocess, or plugin loading.

---

## 10. Canonical Examples and Counterexamples (illustrative)

- **E-1 (met).** Requirement `kyc.identity`. NAct `evidence_reference` has exactly one
  `{hash: ea1:X, type: "kyc.identity"}`. `resolved_evidence[ea1:X]` is a JSON value whose
  recomputed address is `ea1:X`. → **met**.
- **E-2 (unmet, absent).** No applicable reference, or no candidate under the required
  address. → **unmet** (U-1/U-3).
- **E-3 (unmet, mismatch).** `resolved_evidence[ea1:X]` recomputes to `ea1:Y ≠ ea1:X`. →
  **unmet** (U-4).
- **E-4 (unmet, ambiguous).** Two applicable references of type `kyc.identity`. →
  **unmet** (U-2).
- **CE-1 (unmet, wrong family).** An evidence requirement matches only a *testimony*
  reference/artifact. Family-by-collection forbids the match; the evidence side is
  absent. → **unmet**, not *met*.
- **CE-2 (unmet, version/case).** Requirement `kyc/v2` with only `kyc/v1`, or `KYC` vs
  `kyc`. Byte-inequality → no match → **unmet**, not *met*.
- **CE-3 (met, JCS order-independence).** The candidate's members are supplied in a
  different order than when its address was minted; JCS canonicalization makes the
  recomputed address identical. → **met**.
- **CE-4 (indeterminate).** The requirement type token contains whitespace (I-1), or the
  required address is `xyz...`/`ea2:...` (I-2/I-3). → **indeterminate**, never *unmet*/
  *met*.

---

## 11. Implementation Consequences (Sub-Sprint 74b-2)

Sub-Sprint 74b-2 may implement, and only:

1. A domain-separated **`ea1:` address function** per §6, reusing the existing JCS and
   SHA-256 primitives (A-4), with its own tests and vectors — not touching the
   Constitution or `na1:`/`ik1:` grammars.
2. An immutable **requirement-evaluation input** carrying only the §5/§6 material: the
   requirement, the NAct's testimony/evidence references (both families), and the two
   resolved collections — a narrow projection, **not** the whole `VerificationInput`.
3. A deterministic **requirement evaluator** producing the already-shipped
   `ConstitutionRequirementOutcome` / `ConstitutionRequirementStatus` (Sub-Sprint 74b-1)
   via the §7 mapping. Collect-all over a constitution's requirements (a tuple of
   outcomes, order-preserving, no aggregate status — the §4.4 composer is the combiner)
   is realized by the caller mapping the evaluator over per-requirement inputs.

74b-2 MUST NOT implement the DirectVerifier, μ/ξ, authority/trust/signature verification,
`EvaluationRecord` creation, execution, or any RFC-0004 closure (Sub-Sprint 74c), and
MUST NOT change `NAct`, `LegitimacyContext`, `VerificationInput`, `VerificationResult`,
CRL semantics, the Constitution address, or the `na1:`/`ik1:` grammar. The §4.4 verdict
composer that consumes these outcomes already exists (Sub-Sprint 74b-1) and needs no
rework.

---

## 12. Resolved Rulings

- **R-1** — presence source & type-match: **Adopted Option A** (NAct-reference-driven,
  context-resolved; exact-token, NFC + UTF-8 byte equality; family by collection).
- **R-2** — integrity & address grammar: **JSON-value carriage; RFC 8785 JCS;
  domain-separated preimage `intentics:epistemic-artifact:v1\0`; SHA-256; lowercase
  unpadded RFC 4648 base32; the versioned `ea1:` address; no reuse of existing grammars.**
- **O-1** — content-address mismatch → **unmet** (a successfully verified mismatch is
  denial, not uncertainty).
- **O-2** — artifact family **fixed by collection**.
- **O-3** — artifact carriage: **opaque JSON value**.

No open questions block implementation. Any future broadening (OQ-3 taxonomy, version
ordering, opaque-byte carriage) requires a new versioned amendment.

---

## 13. Security Consequences

This bridge governs a security-authority path: a false *met* is a false legitimacy
grant. Every rule is fail-closed (§9): exact matching (no fuzz), mandatory integrity
recomputation (no "present implies intact"), mandatory domain separation (no cross-family
address confusion), duplicates and ambiguity denied (never *met*), inert artifact content
(no execution), and every epistemic-data defect confined to *unmet*/*indeterminate*
rather than a grant. The residual risks are canonicalization ambiguity (mitigated by the
single audited JCS primitive) and domain-tag collision (mitigated by the explicit,
terminated, verified-unique `ea1:` tag and preimage).

## 14. Compatibility Consequences

Under the ratified rulings this bridge requires **no** change to any existing schema,
canonicalization family, or content address: it adds a new domain-separated address
function and a new evaluator that produces the already-shipped
`ConstitutionRequirementOutcome`. The `LegitimacyContext` representation (opaque JSON
artifacts) is preserved (O-3). The `ea1:` prefix and the `intentics:epistemic-artifact:v1`
domain tag were verified to collide with no existing RFC or repository namespace at
ratification.
