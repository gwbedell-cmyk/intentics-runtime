# RFC-0003: Constitution Specification

| | |
|---|---|
| **RFC** | 0003 |
| **Title** | Constitution Specification |
| **Category** | Standards Track (Normative) |
| **Status** | Accepted |
| **Version** | 1.2 |
| **Date** | 2026-07-05 |
| **Editor** | Intentics Runtime — Specification Editor |
| **Applies to** | Intentics Runtime; verification of NAct format version `1` |
| **Depends on** | RFC-0001 (Accepted, v1.0), RFC-0002 (Accepted, v1.0) |

## Status of This Memo

This document is a **normative specification**. It defines the **Constitution**:
the versioned normative framework — the constitutional language and its
evaluation semantics — against which an NAct's authority is adjudicated. It is
authoritative: every conforming implementation of the Intentics Runtime MUST
follow it.

This is a **design specification only**. It contains no implementation. It uses
semantic notation in [Section 4](#4-evaluation-semantics) only where necessary to
state the evaluation contract precisely; that notation is not pseudocode and
prescribes no implementation.

**Status:** this specification is **Accepted** as version **1.2**. Acceptance
fixes the constitution's abstract syntax, evaluation semantics, version semantics,
and invariants; conforming implementations MUST follow this document. Revisions:
**v1.1** resolved OQ-9 (optional scoring-only weights); **v1.2** records OQ-2 as
resolved by **RFC-0006** (the evaluation-input schema). Both are additive and do
not alter the three-valued verdict. The concrete rule language (OQ-1) was resolved
by RFC-0005 (Accepted). Remaining Open Questions
([Section 9](#9-open-questions)) are deferred to companion RFCs and do not block
acceptance. It builds on **RFC-0001** and **RFC-0002** (both Accepted, v1.0) and
treats their Decisions as settled premises.

**Scope discipline.** This document fixes the constitution's **abstract syntax**
(its data model and components) and its **evaluation semantics** (how a verifier
draws a constitutional verdict from a constitution, an NAct, and the observations
admitted by a LegitimacyContext). It deliberately does **not** fix the
constitution's **concrete syntax** — the surface grammar in which individual
rules are written — because choosing that grammar is a distinct design decision;
inventing one here would be fabrication. The concrete syntax is
[OQ-1](#9-open-questions).

## Abstract

A Constitution is the normative framework an NAct demands authority under
(RFC-0001 D-5) and that a LegitimacyContext supplies to a verifier as an opaque,
content-addressed artifact (RFC-0002 §4.2.4, OQ-9). This document opens that
artifact. It defines what a Constitution is, its components (constraints,
boundaries, and evidence/testimony requirements over a shared identifier
vocabulary), the closed-world three-valued semantics by which those components are
evaluated into a *granted* / *not-granted* / *indeterminate* verdict on an NAct's
`authority_demand`, its version semantics, and the invariants it MUST uphold. It
does **not** define the verifier's determinations or scores (`μ`, `ξ`) — those
belong to the Verifier / VerificationResult RFC.

---

## 1. Introduction

### 1.1 Purpose

RFC-0001 established that an NAct demands authority under a specific, version-
pinned constitution (D-5) and expresses that demand as referenced constraint and
boundary identifiers (D-7), possibly gated by required testimony and evidence
(D-6). RFC-0002 established that the constitution is supplied to the verifier as
an opaque content-addressed artifact and that the verifier evaluates only facts
admitted into the LegitimacyContext, never facts it discovers itself (RFC-0002
INV-9). Neither document defined what is *inside* a constitution or *how* it is
evaluated. This document does.

### 1.2 Scope

This document specifies:

- the definition and role of a Constitution;
- its **components** — constraints, boundaries, evidence/testimony requirements —
  and the identifier vocabulary they share with an NAct's `authority_demand`;
- the **evaluation semantics**: the closed-world evaluation input, the
  three-valued outcome of each component, the properties every rule MUST satisfy,
  and the composition that yields a constitutional verdict on a demand;
- **version semantics**, including the rule that a verifier evaluates the exact
  referenced version and never silently substitutes a newer one; and
- the invariants and boundaries a Constitution MUST uphold.

This document does **not** specify:

- the concrete surface grammar for writing rules ([OQ-1](#9-open-questions));
- the verifier's determinations, precedence, or the scores `μ` and `ξ` — those
  belong to the Verifier / VerificationResult RFC (a constitution supplies the
  verdict inputs, not the scoring);
- how a constitution is authored, distributed, or governed.

### 1.3 Relationship to RFC-0001, RFC-0002, and the Runtime

An NAct's `authority_demand` references constraint and boundary **identifiers**
(RFC-0001 D-7). The existing descriptive Runtime types `ConstitutionalConstraint`
and `ConstitutionalBoundary` (object model) carry those identifiers but no
evaluation meaning. A Constitution **binds evaluation meaning to those
identifiers**: the identifier vocabulary is shared, and the constitution supplies
the rule behind each identifier. Whether a constitution reuses those descriptive
types directly or defines richer ones is [OQ-4](#9-open-questions).

A verifier reaches a constitutional verdict as a pure function of the NAct and the
LegitimacyContext's admitted observations (RFC-0002 INV-3, INV-9). A Constitution
is therefore evaluated over a **closed world**: it observes nothing on its own.

### 1.4 Requirements Language

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**,
**SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **MAY**, and **OPTIONAL** are to be
interpreted as described in RFC 2119.

### 1.5 Terminology

- **Constitution** — the object specified by this document; a versioned normative
  framework of constraints, boundaries, and requirements.
- **Constraint** — a named, evaluable **positive requirement** a demand must
  satisfy ("this must hold").
- **Boundary** — a named **limit** on the scope of authority a demand may claim
  ("authority may not exceed this").
- **Requirement** — a declared obligation that specific testimony or evidence
  (by type) be present and integral for a demand to be granted (RFC-0001 D-6).
- **Rule** — the evaluable predicate underlying a constraint or boundary.
- **Evaluation input** — the closed set of facts presented to a rule: fields of
  the NAct under adjudication together with the observations admitted by the
  LegitimacyContext ([Section 4.1](#41-the-evaluation-input)).
- **Constitutional verdict** — the constitution's three-valued adjudication of an
  NAct's `authority_demand`: *granted*, *not-granted*, or *indeterminate*.
- **Constitutional language** — the language in which a constitution is expressed;
  this document fixes its abstract syntax and semantics, not its concrete syntax.

---

## 2. What a Constitution Is

### 2.1 Definition

A **Constitution** is an immutable, versioned, self-contained normative framework
that defines — as a set of constraints, boundaries, and requirements over a named
identifier vocabulary — the conditions under which a demand for authority is
legitimate, and the deterministic, closed-world semantics by which those
conditions are evaluated.

### 2.2 Why a Constitution Exists

A Constitution exists to make legitimacy **explicit, evaluable, and
reproducible**:

1. **Explicit.** The conditions of legitimate authority are written down as named
   constraints and boundaries, not implied by code paths.
2. **Evaluable.** Each condition has a defined evaluation contract, so a verifier
   can mechanically and deterministically adjudicate a demand against it.
3. **Reproducible.** Because a constitution is immutable and content-addressed and
   its evaluation is a pure function of the closed evaluation input, the same
   demand under the same constitution and observations always yields the same
   verdict.

### 2.3 The Constitution as Language

A Constitution is written in a **constitutional language**. Following standard
practice, this document separates that language's:

- **abstract syntax** — its components and their structure ([Section 3](#3-structure-of-a-constitution)); and
- **semantics** — how those components evaluate ([Section 4](#4-evaluation-semantics));

from its **concrete syntax** — the surface grammar in which an author writes a
rule. This document fixes the first two and defers the third
([OQ-1](#9-open-questions)). This split lets the constitutional *meaning* be
standardized and stable even as a concrete syntax is chosen, refined, or offered
in more than one form.

### 2.4 What a Constitution Does NOT Represent

A Constitution is **not**:

- the verifier — it supplies rules; the verifier applies them;
- the NAct or the LegitimacyContext — it is evaluated *against* the first *using*
  the second;
- an executable program or implementation — it is a normative document with a
  defined evaluation semantics;
- a source of facts — it discovers nothing; it evaluates only admitted
  observations (RFC-0002 INV-9);
- a verdict or a score — it defines the conditions; the verifier renders the
  determination and any `μ`/`ξ`.

See [Section 7, Boundaries](#7-boundaries).

---

## 3. Structure of a Constitution

A Constitution is an artifact with the components below. Concrete field encodings
follow RFC-0001 D-2 (JCS JSON; content addresses as multibase base32 SHA-256).
The artifact is opaque to RFC-0002 and content-addressed there; this section
defines its interior.

### 3.1 Identity and Version

- **`identifier`** (REQUIRED) — the constitution's stable name.
- **`version`** (REQUIRED) — its version, drawn from a totally ordered version
  space ([Section 5](#5-version-semantics)). The pair *(identifier, version)*
  names a specific constitution; its **content address** is what an NAct's
  `constitution_reference.hash` pins (RFC-0001 D-5).

### 3.2 Constraints

A constitution declares a set of **constraints**, each with:

- a unique **identifier** (the token referenced by an NAct's
  `authority_demand.constraint_identifiers`, RFC-0001 D-7);
- a human-readable **description**; and
- a **rule** — the evaluable predicate ([Section 4.2](#42-the-rule-contract)),
  expressed in the constitutional language's concrete syntax
  ([OQ-1](#9-open-questions)).

A constraint is a **positive** requirement: it evaluates to *satisfied*,
*violated*, or *indeterminate* over the evaluation input.

### 3.3 Boundaries

A constitution declares a set of **boundaries**, each with:

- a unique **identifier** (referenced by an NAct's
  `authority_demand.boundary_identifiers`);
- a human-readable **description**; and
- a **rule** ([Section 4.2](#42-the-rule-contract)).

A boundary is a **limiting** condition on the scope of authority: it evaluates to
*within*, *exceeded*, or *indeterminate*. Boundaries and constraints are
deliberately distinct: a constraint asserts something that must be true; a
boundary caps what may be granted. Whether they ultimately share one rule model
is [OQ-8](#9-open-questions).

### 3.4 Requirements

A constitution declares zero or more **requirements**, each naming a testimony or
evidence **type** that MUST be present and integrity-valid (as an observation from
the LegitimacyContext, RFC-0002 §4.2.5–4.2.6) for a demand to be granted
(RFC-0001 D-6). The type taxonomy — how types are named, namespaced, and matched —
is [OQ-3](#9-open-questions).

### 3.5 Metadata

A constitution MAY carry non-normative **metadata** (authorship, provenance,
descriptive annotations). Metadata MUST NOT affect a constitutional verdict.

---

## 4. Evaluation Semantics

This section defines how a verifier draws a **constitutional verdict** on an
NAct's `authority_demand`. It defines the inputs, the contract each rule must
satisfy, and the composition of component outcomes. It does **not** define the
concrete rule grammar ([OQ-1](#9-open-questions)).

### 4.1 The Evaluation Input

A constitution is evaluated over a **closed evaluation input**: the total set of
facts a rule may consider. It comprises exactly:

- fields of the **NAct** under adjudication (e.g., `action_specification`,
  `authority_demand`, `issuer`, `creation_time`, `expiration_time`); and
- the **observations** admitted by the LegitimacyContext (the trusted
  constitution itself, resolved testimony and evidence, the verification time,
  and issuer/revocation/nonce facts, per RFC-0002 §5).

Nothing else is in scope. A rule MUST NOT depend on any fact outside the
evaluation input (RFC-0002 OM-2, INV-9). The precise, normative schema of the
evaluation input — its namespaces, field paths, value types, and resolution
semantics — is defined by **RFC-0006** (resolving former OQ-2).

### 4.2 The Rule Contract

Every constraint rule is a function

```
eval_constraint : EvaluationInput → { SATISFIED, VIOLATED, INDETERMINATE }
```

and every boundary rule is a function

```
eval_boundary : EvaluationInput → { WITHIN, EXCEEDED, INDETERMINATE }
```

(The notation states the contract; it prescribes no implementation.) Every
conforming rule MUST have these four properties:

- **RC-1 — Totality.** It is defined for every well-formed evaluation input.
- **RC-2 — Determinism.** It returns the same outcome for the same input.
- **RC-3 — Purity.** It has no side effects and performs no I/O, no clock read,
  and no external lookup (RFC-0002 OM-2). It is a pure function of the evaluation
  input.
- **RC-4 — Monotonicity in observability.** If an input on which the rule depends
  is **unobservable** (absent from the LegitimacyContext), the rule MUST return
  *indeterminate*. Making that input observable MAY change the outcome from
  *indeterminate* to a determinate outcome, but MUST NOT flip one determinate
  outcome into the other (SATISFIED↔VIOLATED, or WITHIN↔EXCEEDED).

RC-4 is the formal guarantee of honest incompleteness (RFC-0002 OM-4): the sole
effect of missing information is *indeterminacy*, never a wrong verdict. It is
what makes "unverifiable, never guessed" a provable property rather than a hope.

### 4.3 Requirement Evaluation

A requirement for a testimony/evidence type *T* evaluates to:

- **met** — an observation of type *T* is present in the LegitimacyContext and
  passes its content-integrity check (RFC-0002 OM-5);
- **unmet** — the context is authoritative and no such integral observation is
  present; or
- **indeterminate** — the context does not carry enough to decide (e.g., the
  relevant resolution is unobservable).

### 4.4 Composition into a Constitutional Verdict

Given an NAct's `authority_demand` referencing a set of constraint identifiers and
boundary identifiers, together with the constitution's requirements, the
constitution's verdict is composed as follows. Let the **referenced components**
be those constraints and boundaries named by the demand, plus all of the
constitution's requirements.

1. If **any** referenced component is *indeterminate*, the constitutional verdict
   is **indeterminate**.
2. Otherwise, if **any** referenced constraint is *violated*, **any** referenced
   boundary is *exceeded*, or **any** requirement is *unmet*, the verdict is
   **not-granted**.
3. Otherwise (every referenced constraint *satisfied*, every referenced boundary
   *within*, every requirement *met*), the verdict is **granted**.

The precedence **indeterminate ► not-granted ► granted** is normative:
indeterminacy dominates, so an unobservable fact can never be silently resolved in
favour of a grant. Every non-granted verdict MUST be accompanied by the
identifiers of the components responsible, so the verifier can report reasons.

### 4.5 Handoff to the Verifier

The constitution's verdict maps to the verifier's determination (defined by
RFC-0001 §5 and the forthcoming Verifier RFC), for orientation only:

- *indeterminate* → contributes to **unverifiable** (RFC-0001 §5.6);
- *not-granted* → contributes to **invalid** (RFC-0001 §5.2);
- *granted* → the authority-demand condition of **valid** is met (RFC-0001 §5.1,
  item 8).

The constitution supplies the verdict on the demand; the verifier combines it with
the integrity, temporal, revocation, and nonce conditions and renders the final
determination and any scores. A Constitution never renders a determination itself.

---

## 5. Version Semantics

- **VS-1 — Version identity.** A specific constitution is named by
  *(identifier, version)* and pinned by content address. Two artifacts with
  different content are different constitutions, even under the same
  *(identifier, version)* label; the content address is authoritative.
- **VS-2 — Total order.** The version space MUST be totally ordered so "newer" is
  well-defined. The concrete version scheme (monotonic counter, semver, or
  content-derived) is [OQ-5](#9-open-questions).
- **VS-3 — No silent substitution.** A verifier MUST evaluate the **exact**
  constitution version referenced by the NAct (RFC-0001 D-5). If a newer version
  exists in the LegitimacyContext at verification time, the verifier MUST NOT
  substitute it. This realizes RFC-0002 **OQ-10** and is an **architectural
  decision requiring confirmation, not permanently settled**: any future,
  explicit, non-silent upgrade or supersession mechanism MUST be specified before
  it may alter this rule.
- **VS-4 — Availability.** If the referenced version is not observable in the
  context, the constitution is unobservable and the verifier returns *unverifiable*
  (RFC-0002 §5, "resolve constitution"). A verifier MUST NOT fall back to a
  different version.

---

## 6. Invariants

The following MUST hold for every Constitution in every conforming implementation.

- **INV-1 — Immutability.** A Constitution MUST NOT change after it is published;
  any change yields a different content address and a different constitution.
- **INV-2 — Determinism.** Evaluating a constitution over a given evaluation input
  MUST yield the same verdict every time (from RC-2).
- **INV-3 — Closed-world evaluation.** A constitution MUST be evaluable using only
  the evaluation input ([Section 4.1](#41-the-evaluation-input)); it MUST NOT
  depend on any external fact (from RC-3; RFC-0002 INV-9).
- **INV-4 — Honest indeterminacy.** Missing observations MUST yield
  *indeterminate*, never a fabricated determinate outcome (from RC-4). Indeterminacy
  dominates composition ([Section 4.4](#44-composition-into-a-constitutional-verdict)).
- **INV-5 — Self-containment.** A constitution MUST contain every constraint,
  boundary, and requirement needed to evaluate the demands it governs; it
  references external artifacts only as *types/identifiers* resolved through the
  evaluation input, never by reaching outside it. Whether a constitution may
  import or compose another is [OQ-6](#9-open-questions).
- **INV-6 — Identifier integrity.** Constraint and boundary identifiers MUST be
  unique within a constitution, and every identifier an `authority_demand` may
  reference MUST resolve within the referenced constitution
  (RFC-0001 §4.2.7 validation).
- **INV-7 — Verdict, not determination.** A constitution MUST produce only a
  three-valued verdict on a demand; it MUST NOT produce a verifier determination,
  a score, or any side effect.

---

## 7. Boundaries

A Constitution is a normative, declarative, immutable artifact. It MUST NOT
contain, and MUST NOT be interpreted as containing, any of the following.

- **No implementation.** No executable code, no program logic beyond the declared
  rules' evaluation semantics. A conforming implementation *evaluates* a
  constitution; the constitution is not itself that implementation.
- **No I/O, clock, or network.** Rules are pure over the closed evaluation input
  (RC-3).
- **No probabilistic or learned reasoning.** Rules MUST be deterministic
  (RC-2); a Constitution MUST NOT embed AI/ML inference, sampling, or any
  non-deterministic judgement. Legitimacy is evaluated, not predicted.
- **No mutable state.** A Constitution holds no state and accumulates nothing
  across evaluations.
- **No self-executed enforcement.** A Constitution does not sign, revoke, track
  nonces, or execute actions; it MAY *require* such facts (as observations) but
  performs none of them.
- **No determination or score.** It yields a verdict input, not a verifier verdict
  and not `μ`/`ξ`.
- **No governance semantics.** How a constitution is proposed, ratified, amended,
  or retired is outside this document.

---

## 8. Security Considerations

- **The constitution is the definition of legitimacy.** Whoever authors the
  referenced constitution defines what "legitimate" means for every NAct that
  pins it. Because NActs pin a constitution by content address (RFC-0001 D-5) and
  contexts admit constitutions by explicit trust (RFC-0002 OM-3), an attacker
  cannot substitute a constitution undetectably — but a deployment that trusts a
  permissive or malformed constitution inherits its weaknesses. Constitution
  authorship and trust admission are security-critical.
- **No silent version drift.** VS-3 prevents a newer constitution from silently
  changing the rules an already-issued NAct is judged under. This bounds the blast
  radius of a constitutional amendment to NActs that explicitly reference the new
  version.
- **Determinism is a security property.** RC-2/RC-4 ensure that legitimacy cannot
  depend on hidden inputs or nondeterministic reasoning; an evaluation cannot be
  nudged by unobservable state, and missing facts fail to *unverifiable*, not to a
  grant.
- **Rule-language expressivity vs. safety.** The concrete rule language
  ([OQ-1](#9-open-questions)) MUST NOT reintroduce I/O, nondeterminism, or
  unbounded computation; its selection SHOULD include a safety review, since an
  over-powerful rule language could violate RC-1…RC-4 in practice.

---

## 9. Open Questions

The following MUST be resolved (here or in a companion RFC) before a conforming
implementation is built. This document does not guess.

- **OQ-1 — Concrete rule language.** In what surface grammar is a constraint or
  boundary rule written (a declarative predicate language, a restricted
  decision-table format, a Datalog-style ruleset, or another form)? The chosen
  language MUST preserve RC-1…RC-4 and the Section 7 boundaries. This is the
  single largest deferred decision and may warrant its own RFC (a "Constitutional
  Rule Language" RFC).
- **OQ-2 — Evaluation-input schema.** **Resolved (RFC-0006).** The precise,
  normative shape of the evaluation input ([Section 4.1](#41-the-evaluation-input))
  — its `nact` and `context` namespaces, field paths, value types, exclusions, and
  resolution semantics — is defined by RFC-0006.
- **OQ-3 — Testimony/evidence type taxonomy.** How requirement types
  ([Section 3.4](#34-requirements)) are named, namespaced, versioned, and matched
  against observations (RFC-0001 D-6).
- **OQ-4 — Relationship to descriptive types.** Does a constitution reuse the
  existing `ConstitutionalConstraint` / `ConstitutionalBoundary` object-model
  types directly (sharing identifiers) or define richer evaluable types that carry
  the identifier vocabulary?
- **OQ-5 — Version scheme.** The concrete version space and ordering
  (monotonic counter, semver, content-derived) that satisfies VS-2, and the
  explicit, non-silent upgrade/supersession mechanism contemplated by VS-3 /
  RFC-0002 OQ-10.
- **OQ-6 — Composition/modularity.** May a constitution import or compose another
  (for shared constraint libraries), or must each be a self-contained monolith
  (INV-5)? If composition is allowed, how is it content-addressed and evaluated
  without violating closed-world evaluation?
- **OQ-7 — Canonical serialization of a constitution.** Confirm the canonical form
  (presumably JCS per RFC-0001 D-2) used to compute a constitution's content
  address, so `constitution_reference.hash` is stable and reproducible.
- **OQ-8 — Unified vs. distinct rule model.** Do constraints and boundaries share
  a single underlying rule model (differing only in outcome interpretation), or
  are they genuinely distinct constructs?
- **OQ-9 — Scoring inputs.** **Resolved (RFC-0004 v1.1 §6.4).** A constitution
  MAY declare optional non-negative **weights** on its constraints, boundaries, and
  requirements; absent a declared weight, each has weight `1`. These weights are
  used **only** by the verifier's `μ`/`ξ` scoring and MUST NOT affect the
  three-valued constitutional verdict of [Section 4.4](#44-composition-into-a-constitutional-verdict),
  which is unweighted. The scores themselves are computed by the verifier over this
  constitution's three-valued outcomes (RFC-0004 §6.4).
- **OQ-10 — Constraint catalogue.** Is there a fixed catalogue of constraint/
  boundary *kinds*, or an open registry of kinds a constitution may draw on, and
  how is a kind's evaluation meaning itself specified and trusted?

---

## 10. Relationship to Companion Specifications

- **RFC-0001 (Accepted, v1.0)** — the NAct, whose `authority_demand`,
  `constitution_reference`, and evidence/testimony references this document
  evaluates.
- **RFC-0002 (Accepted, v1.0)** — the LegitimacyContext, which supplies the
  constitution and the observations over which it is evaluated, and whose INV-9
  (facts are admitted, not discovered) this document's closed-world semantics
  enforces.
- **Constitutional Rule Language RFC (anticipated)** — may be spun out to resolve
  OQ-1 and OQ-2.
- **Verifier / VerificationResult RFC (pending)** — consumes the constitutional
  verdict defined here, combines it with the integrity/temporal/revocation/nonce
  conditions, and renders the determination and scores `μ`, `ξ`.

The **Local Verifier remains suspended** (per repository doctrine) until the
Verifier / VerificationResult RFC — and any Rule Language RFC required to make
constitutions concretely writable — is accepted. With RFC-0001, RFC-0002, and
RFC-0003, the verifier's two inputs and the semantics of the constitutional
verdict are specified; the verifier's determinations and scores are not.

---

## 11. References

### 11.1 Normative

- **RFC-0001** — *NAct Constitutional Specification* (Accepted, v1.0).
- **RFC-0002** — *LegitimacyContext Specification* (Accepted, v1.0).
- **RFC 2119** — *Key words for use in RFCs to Indicate Requirement Levels.*
- **RFC 8785** — *JSON Canonicalization Scheme (JCS).*

### 11.2 Informative

- Prior Intentics Runtime design notes: `docs/object-model.md`
  (`ConstitutionalConstraint`, `ConstitutionalBoundary`), `docs/architecture.md`.

---

## Appendix A. Component Summary

| Component | Role | Referenced by | Outcome |
|---|---|---|---|
| Constraint | Positive requirement ("must hold") | `authority_demand.constraint_identifiers` | satisfied / violated / indeterminate |
| Boundary | Limit on scope of authority | `authority_demand.boundary_identifiers` | within / exceeded / indeterminate |
| Requirement | Required testimony/evidence type | the constitution (gates the demand) | met / unmet / indeterminate |
| Identity | `(identifier, version)`, content-addressed | `constitution_reference` | — |

## Appendix B. Constitutional Verdict Composition

| Any referenced component *indeterminate*? | Any *violated* / *exceeded* / *unmet*? | Verdict | Verifier contribution |
|---|---|---|---|
| Yes | — | **indeterminate** | unverifiable |
| No | Yes | **not-granted** | invalid |
| No | No | **granted** | authority-demand condition of valid |

---

*End of RFC-0003 v1.2 (Accepted).*
