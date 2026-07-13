# RFC-0006: Constitutional Evaluation Input Schema

| | |
|---|---|
| **RFC** | 0006 |
| **Title** | Constitutional Evaluation Input Schema |
| **Category** | Standards Track (Normative) |
| **Status** | Accepted |
| **Version** | 1.0 |
| **Date** | 2026-07-05 |
| **Editor** | Intentics Runtime — Specification Editor |
| **Applies to** | Intentics Runtime; constitution evaluation per RFC-0003 / RFC-0005 |
| **Depends on** | RFC-0001, RFC-0002 (v1.0); RFC-0003 (v1.2); RFC-0004 (v1.1); RFC-0005 (v1.1) — all Accepted |
| **Resolves** | RFC-0003 OQ-2 (evaluation-input schema) |

## Status of This Memo

This document is a **normative specification**. It defines the **evaluation
input**: the concrete, closed set of facts a constitution's CRL rules (RFC-0005)
may read when a verifier adjudicates an NAct. It is authoritative: every
conforming implementation MUST follow it.

This is a **design specification only**. It contains no implementation. The JSON
shown is the input's **data** form, not pseudocode.

**Status:** this specification is **Accepted** as version **1.0**. Acceptance
fixes the evaluation input's namespaces, field paths, value types, exclusions, and
resolution semantics; conforming implementations MUST follow this document. Its
remaining Open Questions ([Section 8](#8-open-questions)) are deferred to later
revisions and do not block acceptance. It builds on RFC-0001, RFC-0002 (v1.0),
RFC-0003 (v1.2), RFC-0004 (v1.1), and RFC-0005 (v1.1) — all Accepted — and treats
their Decisions as settled premises. RFC-0003 §4.1 defined the evaluation input
*abstractly* (NAct fields plus admitted observations) and deferred its concrete
schema to RFC-0003 OQ-2; this document supplies that schema and **resolves OQ-2**.

## Abstract

A CRL rule (RFC-0005) reads the closed evaluation input by dotted **field
reference** (RFC-0005 §9). This document fixes what that input contains, how it is
named, and how a reference resolves. The input is a single, deterministic,
canonical projection with two namespaces — `nact` (the NAct under adjudication)
and `context` (the constitutional observations admitted by the LegitimacyContext).
It exposes **constitutional facts only**; the verifier's integrity, replay, trust,
and revocation machinery is deliberately excluded so that rules cannot re-decide
what the verifier already decides. A path outside the schema is a malformed rule;
a path inside the schema whose value is absent is *missing* (yielding CRL
`UNKNOWN`).

---

## 1. Introduction

### 1.1 Purpose

RFC-0003 §4.1 established that a constitution is evaluated over a closed input — the
fields of the NAct and the observations admitted by the LegitimacyContext, and
nothing else (RFC-0002 OM-2, INV-9). RFC-0005 established that a CRL rule reads
that input by dotted field reference but left the path vocabulary and value forms
to this document. Without them, no constitution can be written against real data.
This document closes that gap.

### 1.2 Scope

This document specifies:

- the **structure** of the evaluation input (its two namespaces and canonical
  form);
- the **`nact` namespace** — which NAct fields are exposed, and their value types;
- the **`context` namespace** — which admitted observations are exposed;
- the **exclusions** and their rationale;
- **value types and canonical forms**, mapped to the CRL primitive types;
- **path-resolution semantics**, including *missing* versus *out-of-schema*.

It does **not** specify: the CRL operators (RFC-0005); the internal structure of a
constitution (RFC-0003); the internal structure of a testimony or evidence
artifact (opaque, RFC-0002); or the object model's field catalogue (referenced,
not redefined — `docs/object-model.md`).

### 1.3 Requirements Language

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**,
**SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **MAY**, and **OPTIONAL** are to be
interpreted as described in RFC 2119.

### 1.4 Terminology

- **Evaluation input** — the closed object defined here, over which a constitution
  is evaluated (RFC-0003 §4.1).
- **Namespace** — a top-level key of the input (`nact` or `context`).
- **Field reference / path** — a dotted path into the input (RFC-0005 §9).
- **In-schema path** — a path this document defines (including any key of an open
  map).
- **Out-of-schema path** — a path this document does not define; referencing one is
  a malformed rule (RFC-0005 §17).
- **Missing** — an in-schema path that does not resolve to a value in a particular
  input (RFC-0005 §14).
- **Presence marker** — the value `true` recorded for an admitted, integrity-valid
  artifact whose content is opaque.

---

## 2. Design Principles

- **EP-1 — Constitutional facts only.** The input exposes facts that bear on
  *legitimacy*, not the verifier's mechanics. Authenticity (signature),
  replay (nonce), issuer trust (keyring), and revocation are the verifier's to
  decide (RFC-0004 §4); they are **excluded** ([Section 6](#6-exclusions)) so a
  rule cannot contradict or duplicate that adjudication.
- **EP-2 — Closed and deterministic.** The input is a pure, deterministic
  projection of `(NAct, LegitimacyContext)` (RFC-0003 INV-3; RFC-0004 INV-1). It
  admits nothing the context did not admit (RFC-0002 INV-9).
- **EP-3 — Integrity before exposure.** A resolved testimony/evidence observation
  appears **only** if its content passed the context's integrity check (RFC-0002
  OM-5); un-integral artifacts are not exposed.
- **EP-4 — Opaque content stays opaque.** Testimony and evidence artifacts are
  opaque (RFC-0002); the input exposes their **presence by type**, never their
  content.
- **EP-5 — Missing is honest; out-of-schema is an error.** An in-schema path with
  no value is *missing* → CRL `UNKNOWN` → indeterminate (RFC-0005 §14). A path the
  schema does not define is a **malformed rule** → the constitution is rejected
  (RFC-0005 §17). Authoring against a non-existent fact is a mistake; a fact merely
  being absent for one NAct is not.

---

## 3. Structure of the Evaluation Input

The evaluation input is a single JSON object with exactly two namespaces:

```json
{ "nact": { … }, "context": { … } }
```

It is canonicalized per RFC-0001 D-2 (RFC 8785 JCS) and is immutable within an
evaluation. The verifier constructs it deterministically by projecting the NAct
([Section 4](#4-the-nact-namespace)) and the admitted observations
([Section 5](#5-the-context-namespace)); the same `(NAct, context)` always yields
the identical input object. A field reference (RFC-0005 §9) is a dotted path whose
first segment is `nact` or `context`.

---

## 4. The `nact` Namespace

The `nact` namespace exposes the constitutional fields of the NAct under
adjudication (RFC-0001 §4.2). Included fields and their value types:

| Path | Type | Source |
|---|---|---|
| `nact.id` | string | RFC-0001 §4.2.1 |
| `nact.version` | string | §4.2.2 |
| `nact.issuer` | string | §4.2.3 |
| `nact.constitution_reference.hash` | string | §4.2.4 |
| `nact.constitution_reference.version` | string | §4.2.4 |
| `nact.testimony_reference` | array of `{ hash, type }` | §4.2.5 |
| `nact.evidence_reference` | array of `{ hash, type }` | §4.2.6 |
| `nact.authority_demand.constraint_identifiers` | array of string | §4.2.7 |
| `nact.authority_demand.boundary_identifiers` | array of string | §4.2.7 |
| `nact.action_specification.*` | object (see §4.1) | §4.2.8 |
| `nact.creation_time` | string (RFC 3339 UTC) | §4.2.10 |
| `nact.expiration_time` | string (RFC 3339 UTC) | §4.2.11 |
| `nact.compiler_version` | string | §4.2.13 |

`nact.signature` and `nact.nonce` are **excluded** ([Section 6](#6-exclusions)).

### 4.1 `nact.action_specification`

`action_specification` is the canonical `ConstitutionalRequest.to_dict()` object
(RFC-0001 D-8). Its subtree is exposed following that serialization's keys, as
defined by the object model (`docs/object-model.md`), which this document
references rather than redefines. The established top-level keys are `identifier`,
`actor`, `action`, `context`, `boundaries`, `constraints`, and `metadata`; each
nested object exposes its own `to_dict()` keys, and `metadata` (and any object
model map field) is an **open string map** ([Section 7.3](#73-open-maps)).

Note the two distinct actor-like facts: `nact.issuer` is the signing principal
that demands authority (RFC-0001 §4.2.3), whereas
`nact.action_specification.actor` is the actor described *within* the action.
Likewise, `nact.action_specification.constraints` are the **issuer-declared**
descriptive constraints of the request, distinct from the **constitution-defined**
constraints a rule belongs to (RFC-0003 §3.2).

Most rules read scalar leaves of this subtree (e.g., an action attribute, or an
open-map value). Array-valued paths are exposed but, under CRL v1, are directly
usable only by `exists`/`missing`; see [Section 8, OQ-2](#8-open-questions).

---

## 5. The `context` Namespace

The `context` namespace exposes the **constitutional observations** the
LegitimacyContext admits (RFC-0002 §5), and only those:

| Path | Type | Meaning |
|---|---|---|
| `context.verification_time` | string (RFC 3339 UTC) | the as-of instant (RFC-0002 §4.2.2) |
| `context.testimony.<type>` | presence marker (`true`) | an integral testimony artifact of `<type>` is admitted (RFC-0002 §4.2.5; EP-3/EP-4) |
| `context.evidence.<type>` | presence marker (`true`) | an integral evidence artifact of `<type>` is admitted (RFC-0002 §4.2.6) |

`context.testimony` and `context.evidence` are **open maps
([Section 7.3](#73-open-maps)) keyed by artifact type**. A key is present if and
only if the NAct references an artifact of that type whose content resolves and is
integrity-valid in the context (the "met" observation of RFC-0003 §4.3). A rule
tests presence with `exists`/`missing` (or `equals(…, true)`); artifact **content
is never exposed** (EP-4). The type derives from the NAct reference's `type`
(RFC-0001 §4.2.5–4.2.6); the type taxonomy is RFC-0003 OQ-3.

All other context fields are **excluded** ([Section 6](#6-exclusions)).

---

## 6. Exclusions

The following are deliberately **not** in the evaluation input. A path into any of
them is out-of-schema → a malformed rule (EP-5, RFC-0005 §17).

| Excluded | Where | Why (EP-1) |
|---|---|---|
| `nact.signature` (alg, public_key, value) | RFC-0001 §4.2.12 | authenticity is the verifier's check (RFC-0004 D2), not a constitutional predicate |
| `nact.nonce` | RFC-0001 §4.2.9 | replay is a verifier/context concern (RFC-0004 D3/D6, RFC-0002 D-9) |
| `context.issuer_keyring` | RFC-0002 §4.2.7 | issuer authorization is the verifier's check (RFC-0004 D3) |
| `context.revocation_facts` | RFC-0002 §4.2.8 | revocation is a verifier determination (RFC-0004 D5) |
| `context.nonce_ledger` | RFC-0002 §4.2.9 | replay, as above |
| `context.skew_tolerance` | RFC-0002 §4.2.3 | a temporal-check parameter (RFC-0004 D4), not a fact |
| `context.identifier`, `context.metadata` | RFC-0002 §4.2.1, §4.2.10 | provenance, not a constitutional fact |
| resolved artifact **content** | RFC-0002 §4.2.4–4.2.6 | opaque (EP-4); only presence-by-type is exposed |

A constitution that needs one of these to express a rule indicates a design error:
the corresponding condition is already adjudicated by the verifier, and duplicating
it in a rule would risk contradiction. Exclusions are therefore a safety property,
not a limitation to be worked around.

---

## 7. Value Types, Canonical Forms, and Maps

### 7.1 Value Types

Leaf values are of the CRL primitive types (RFC-0005 §12): **string**, **integer**,
**decimal**, **boolean**. There is no null value; absence is *missing*
([Section 7.4](#74-path-resolution)). Timestamps (`*_time`, `verification_time`)
are exposed as **string** in their RFC 3339 UTC canonical form. Under CRL v1 only
`exists`/`equals` are meaningful on timestamps; **chronological comparison is not
part of CRL v1** and MUST await temporal operators (RFC-0005 OQ-2). Constitutions
MUST NOT rely on lexicographic ordering of timestamp strings as temporal semantics.

### 7.2 Structured Values

A path may resolve to a **structured** value — an array (e.g.,
`nact.authority_demand.constraint_identifiers`) or an object (e.g.,
`nact.action_specification.actor`). Structured values support `exists`/`missing`.
A CRL scalar operator (comparison/membership) applied to a structured value is a
**type error → malformed** where statically detectable, else CRL `UNKNOWN` at
evaluation (RFC-0005 §17).

### 7.3 Open Maps

Some nodes are **open string maps**: any string key is in-schema and resolves to
its string value or to *missing*. These are `nact.action_specification.metadata`
(and any object-model map field), `context.testimony`, and `context.evidence`. A
key not present in a given input is *missing* (not out-of-schema). This is how
deployment-specific facts (e.g., a subject attribute placed in request metadata,
or an evidence type) are referenced without extending this schema.

### 7.4 Path Resolution

- A path is **in-schema** if it names a field defined here or a key of an open map.
- An in-schema path resolves to its value if present, else to **missing** → CRL
  `UNKNOWN` (RFC-0005 §14).
- An **out-of-schema** path (an undefined field, or any path into an excluded
  region of [Section 6](#6-exclusions)) makes the rule **malformed** → the
  constitution is rejected (RFC-0005 §17, EP-5). It is never silently *missing*.
- Resolution is deterministic and identical wherever a path appears within one
  evaluation (RFC-0005 §9).

---

## 8. Open Questions

- **OQ-1 — Depth of `action_specification` typing.** This document references the
  object model's `to_dict()` keys rather than re-enumerating them. Should the
  exposed subtree be pinned field-by-field here (coupling this RFC to the object
  model version), or remain a reference (as now)?
- **OQ-2 — Array-valued field reasoning.** CRL v1 has no operator for "literal ∈
  field-array" (e.g., "is identifier X among `constraint_identifiers`?"). Should a
  membership-against-field-array operator be added to CRL, and if so in which CRL
  revision?
- **OQ-3 — Artifact multiplicity.** Should `context.testimony.<type>` /
  `context.evidence.<type>` expose a **count** (integer) rather than only a
  presence marker, enabling "at least N of type T"? v1 exposes presence only.
- **OQ-4 — Timestamp typing.** When temporal operators arrive (RFC-0005 OQ-2),
  should timestamps become a distinct typed value rather than a string, so
  chronological comparison is well-typed?
- **OQ-5 — Per-reference correlation.** Should a rule be able to correlate a
  *specific* NAct evidence reference with its context observation (beyond
  presence-by-type), and if so, how without exposing opaque content?

---

## 9. Security Considerations

- **Exclusion is a safety boundary.** By excluding signature, nonce, keyring, and
  revocation (EP-1, [Section 6](#6-exclusions)), the schema prevents a constitution
  from re-deciding — and possibly contradicting — the verifier's integrity, replay,
  authorization, and revocation determinations. There is exactly one place each of
  those is decided.
- **No content exfiltration.** Only presence-by-type of integral artifacts is
  exposed (EP-4); a rule cannot read testimony/evidence content, so a constitution
  cannot leak or branch on opaque payloads.
- **Integrity precedes exposure.** Un-integral artifacts never appear (EP-3), so a
  rule cannot be satisfied by tampered justification.
- **Malformed-over-missing for out-of-schema paths** (EP-5) means a typo or an
  attempt to reach excluded material fails **loudly** (constitution rejected), not
  silently as an indeterminate — closing a class of authoring mistakes.

---

## 10. Relationship to Companion Specifications

- **RFC-0001 (v1.0)** — the NAct whose fields populate the `nact` namespace.
- **RFC-0002 (v1.0)** — the LegitimacyContext whose admitted observations populate
  the `context` namespace, and whose closure/INV-9 this schema enforces.
- **RFC-0003 (v1.1)** — defines the abstract evaluation input (§4.1); this document
  resolves its OQ-2.
- **RFC-0004 (v1.1)** — the verifier that constructs this input and whose
  determinations the exclusions keep separate from constitutional rules.
- **RFC-0005 (v1.0)** — CRL, whose field references (§9) resolve against this
  schema.

With this document, a constitution can be **written against a fully specified
input** and evaluated end to end. Per repository doctrine, implementation remains
suspended until directed.

---

## 11. References

### 11.1 Normative

- **RFC-0001** — *NAct Constitutional Specification* (Accepted, v1.0).
- **RFC-0002** — *LegitimacyContext Specification* (Accepted, v1.0).
- **RFC-0003** — *Constitution Specification* (Accepted, v1.1).
- **RFC-0004** — *Verifier and VerificationResult Specification* (Accepted, v1.1).
- **RFC-0005** — *Constitutional Rule Language* (Accepted, v1.0).
- **RFC 2119**; **RFC 3339**; **RFC 8785**.

### 11.2 Informative

- `docs/object-model.md` — the `ConstitutionalRequest.to_dict()` structure exposed
  under `nact.action_specification`.

---

## Appendix A. Worked References

Assume an NAct whose `action_specification` request metadata carries
`subject_age = "21"` and which references an integral KYC evidence artifact.

| Field reference | Resolves to |
|---|---|
| `nact.issuer` | `"ik1:…"` (string) |
| `nact.constitution_reference.version` | e.g. `"1"` |
| `nact.action_specification.metadata.subject_age` | `"21"` (open-map string) |
| `context.evidence.kyc` | `true` (presence marker) |
| `context.evidence.aml` | *missing* → `UNKNOWN` (no integral AML artifact) |
| `nact.signature.value` | **out-of-schema → malformed rule** |
| `context.revocation_facts` | **out-of-schema → malformed rule** |

*(RFC-0005's illustrative paths such as `action.subject.age` and `evidence.kyc`
correspond, concretely, to `nact.action_specification.metadata.subject_age` and
`context.evidence.kyc` under this schema.)*

---

*End of RFC-0006 v1.0 (Accepted).*
