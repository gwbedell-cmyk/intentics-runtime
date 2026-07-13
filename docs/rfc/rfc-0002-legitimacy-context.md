# RFC-0002: LegitimacyContext Specification

| | |
|---|---|
| **RFC** | 0002 |
| **Title** | LegitimacyContext Specification |
| **Category** | Standards Track (Normative) |
| **Status** | Accepted |
| **Version** | 1.0 |
| **Date** | 2026-07-05 |
| **Editor** | Intentics Runtime — Specification Editor |
| **Applies to** | Intentics Runtime; verification of NAct format version `1` |
| **Depends on** | RFC-0001 (Accepted, v1.0) |

## Status of This Memo

This document is a **normative specification**. It defines the
**LegitimacyContext**: the complete observable constitutional reality supplied to
a verifier at a single instant in time. It is authoritative: every conforming
implementation of the Intentics Runtime MUST follow it.

This is a **design specification only**. It contains no implementation and no
pseudocode.

**Status:** this specification is **Accepted** as version **1.0**. Acceptance
fixes the structure, observation model, and invariants of a LegitimacyContext;
conforming implementations MUST follow this document. Its remaining Open Questions
([Section 9](#9-open-questions)) are deferred to companion RFCs and do not block
acceptance. It builds directly on **RFC-0001 (Accepted, v1.0)** and uses that
document's Decisions (D-1 … D-14) as settled premises.

## Abstract

A verifier adjudicates an NAct as a pure function of two inputs: the NAct
(RFC-0001) and a **LegitimacyContext**. This document specifies the second input.
A LegitimacyContext is an immutable snapshot of exactly the constitutional reality
a verifier is *permitted* to observe at one instant: the verification time, the
trusted constitutions, the resolved testimony and evidence, the issuer trust
keyring, and the revocation and nonce facts. It specifies what a LegitimacyContext
is, the observation model that governs it, its fields, how a verifier draws
observations from it, and the invariants it MUST uphold. It does **not** define
the verifier's judgement or its scores (`μ`, `ξ`) — those belong to a companion
RFC.

---

## 1. Introduction

### 1.1 Purpose

RFC-0001 established that verification MUST be a **pure function of
`(NAct, LegitimacyContext)`** (RFC-0001, INV-6), and that all external state a
verifier needs — the verification time, the trusted constitution, resolved
testimony and evidence, the issuer keyring, and revocation and nonce facts — is
supplied through the LegitimacyContext (RFC-0001, D-4, D-5, D-6, D-9, D-10, D-12).
RFC-0001 named this object but deferred its structure. This document supplies it.

The framing is deliberate: a LegitimacyContext is not arbitrary data handed to a
verifier. It is **the constitutional universe the verifier is permitted to
observe**. What is present in the context is observable; what is absent is, for
that verification, unobservable — and unobservable facts are surfaced honestly,
never assumed. This is what makes a verifier's honesty structural rather than
aspirational.

### 1.2 Scope

This document specifies:

- the definition and rationale of a LegitimacyContext;
- the **observation model** — the normative principles governing what a verifier
  may and may not observe;
- the fields of a LegitimacyContext, with their types, obligations, semantics,
  immutability, and validation rules;
- the **resolution semantics** by which a verifier draws observations from a
  context; and
- the invariants and boundaries a LegitimacyContext MUST uphold.

This document does **not** specify:

- the verifier's adjudication procedure, its determinations, or its scores
  (`μ`, `ξ`) — those belong to the Verifier / VerificationResult RFC;
- the internal structure of a **constitution** artifact — that belongs to the
  Constitution RFC; a LegitimacyContext treats constitutions as opaque,
  content-addressed artifacts;
- how a LegitimacyContext is assembled, transported, or attested (see
  [Section 9](#9-open-questions)).

### 1.3 Relationship to RFC-0001 and the Runtime

A LegitimacyContext exists to satisfy inputs that RFC-0001 declared necessary.
Each field traces to a settled RFC-0001 Decision; the mapping is given in
[Appendix B](#appendix-b-rfc-0001-decision-coverage). This document introduces no
verification machinery beyond giving shape to those inputs.

The LegitimacyContext is the **environment**, not the instrument. The NAct under
verification is the *other* input to the verifier and is **not** contained in the
context (RFC-0001's `verify(NAct, LegitimacyContext)` signature keeps the two
separate). A context describes the reality against which *any* eligible NAct would
be adjudicated at the given instant.

### 1.4 Requirements Language

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**,
**SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **MAY**, and **OPTIONAL** are to be
interpreted as described in RFC 2119.

### 1.5 Terminology

- **LegitimacyContext** — the object specified by this document; an immutable
  snapshot of the observable constitutional reality at one instant.
- **Observation** — a fact a verifier draws from a context (e.g., "this
  constitution is trusted and resolves," "this issuer is authorized," "this nonce
  is consumed"). A verifier reaches determinations only from observations.
- **Observable / unobservable** — a fact is *observable* if it is present and
  integrity-valid in the context; otherwise it is *unobservable* for that
  verification.
- **Assembler** — the party that *constructs* a LegitimacyContext, deciding which
  facts are admitted (see [Section 2.5](#25-two-responsibilities-assembly-and-attestation)).
- **Attestor** — the party that *asserts* that an assembled LegitimacyContext
  faithfully represents the observable constitutional reality at its
  `verification_time` (see [Section 2.5](#25-two-responsibilities-assembly-and-attestation)).
- **Content address** — a `multibase base32` encoding of a SHA-256 digest, as in
  RFC-0001 D-2/D-3/D-5/D-6, used to key and integrity-check resolved artifacts.
- **As-of instant** — the single `verification_time` at which every fact in a
  context is asserted to hold.

---

## 2. What a LegitimacyContext Is

### 2.1 Definition

A **LegitimacyContext** is an immutable value that captures the complete
constitutional reality a verifier is permitted to observe at a single instant:
the verification time, the constitutions it may trust, the testimony and evidence
it may resolve, the issuers it may recognize, and the revocation and nonce facts
it may consult. It is the sole environment against which a verifier adjudicates an
NAct.

### 2.2 Why a LegitimacyContext Exists

A LegitimacyContext exists to make verification **pure, honest, and reproducible**:

1. **Purity.** By supplying every external fact as an explicit input, it lets the
   verifier be a pure function (RFC-0001, INV-6) — no clock, no network, no
   ambient state.
2. **Honesty.** By being exactly the *permitted* observable reality, it makes the
   boundary of the verifier's knowledge explicit. Missing facts are visibly
   missing, so the verifier can return *unverifiable* rather than guess
   (RFC-0001, §5.6).
3. **Reproducibility.** Because it is an immutable snapshot, the same NAct and the
   same context always yield the same determination, and a `VerificationResult`
   can cite exactly which reality was observed.

### 2.3 The Permitted Observable Reality

The defining property of a LegitimacyContext is that it **bounds** what the
verifier may observe. The verifier does not reach out into the world; it reads a
context. Therefore:

- Whatever the assembler places in the context is what the verifier is *permitted*
  to treat as real and trusted.
- Whatever the assembler omits is, for that verification, unobservable — and the
  verifier MUST NOT synthesize, infer, or fetch it.

This turns policy ("what may this verifier know and trust?") into data (the
context), and keeps judgement ("given what is observable, is this NAct
legitimate?") in the verifier.

### 2.4 What a LegitimacyContext Does NOT Represent

A LegitimacyContext is **not**:

- the NAct under verification (that is the other input);
- a database, query interface, or live connection — it is a static snapshot, not
  a source of fresh reads;
- a verdict, determination, or score — it holds facts, not judgements;
- the rules of a constitution — it *carries* constitutions as opaque artifacts
  but does not define or evaluate their rules;
- a claim of global completeness — it is the *permitted* slice of reality, and
  makes no assertion about anything outside itself.

See [Section 7, Boundaries](#7-boundaries).

### 2.5 Two Responsibilities: Assembly and Attestation

Producing a LegitimacyContext involves two **distinct responsibilities**, which
MUST remain distinct throughout the Runtime:

- **Assembly.** The *assembler* constructs the context — it decides which facts
  are admitted into the permitted observable reality (which constitutions are
  trusted, which issuers are recognized, which revocation and nonce facts are
  supplied, what the `verification_time` is). Assembly is an act of *selection*.
- **Attestation.** The *attestor* asserts that the assembled context **faithfully
  represents** the observable constitutional reality at its `verification_time`.
  Attestation is an act of *warranty*: it is the basis on which a verifier — and
  later an auditor reading a `VerificationResult` — may trust the context's
  provenance and integrity.

These are different claims. Assembly answers "what is admitted?"; attestation
answers "is this admitted reality a faithful and authorized snapshot?" A single
principal MAY perform both, but the responsibilities MUST NOT be conflated in the
Runtime's design: a context may be well-formed (validly assembled) yet
unattested, and a verifier's trust in a context derives from attestation, not
from assembly alone. The attestation *mechanism* (whether the attestor signs the
context, and how) is unresolved; see [OQ-2](#9-open-questions).

---

## 3. The Observation Model

### 3.0 Foundational Principle

> Every fact required to determine legitimacy MUST be present in the
> LegitimacyContext, or the result MUST be *unverifiable* — never guessed. A
> verifier MUST NOT depend on hidden state, databases, clocks, networks, or
> implicit lookups.

This is the governing principle of the entire document. A LegitimacyContext is
not a parameter object, a DTO, or a container of convenience data; it is the
complete observable constitutional reality available to a verifier at a single
instant. The principles OM-1 … OM-6 below are its normative elaboration, and
every field ([Section 4](#4-structure-and-fields)) and observation
([Section 5](#5-resolution-semantics)) exists to serve it.

Its sharpest corollary is a **core invariant of Constitutional Computation**,
stated here and registered as [INV-9](#6-invariants):

> **The verifier never discovers facts. It only evaluates facts admitted into the
> LegitimacyContext.**

Discovery is the assembler's act; evaluation is the verifier's. A verifier that
reaches beyond the context to find a fact has violated the model, regardless of
whether the fact it finds is true.

### 3.1 Principles

The following principles are normative and govern every conforming
LegitimacyContext and every verifier that consumes one.

- **OM-1 — Single instant.** A context is a snapshot as of exactly one
  `verification_time`. Every fact it carries is asserted to hold at that instant.
  A context has no notion of "earlier" or "later" within itself; temporal
  questions are answered only by comparing the NAct's timestamps to
  `verification_time` (± any `skew_tolerance`).
- **OM-2 — Closure.** The verifier's observable reality is **exactly** the
  context — no more, no less. A verifier MUST NOT observe anything not in the
  context: it MUST NOT read a clock, open a connection, consult ambient state, or
  otherwise perform I/O. Verification is a pure function of
  `(NAct, LegitimacyContext)`.
- **OM-3 — Explicit trust.** Nothing is trusted implicitly. A constitution is
  trusted only by membership in `trusted_constitutions`; an issuer only by a
  trusted `issuer_keyring` record; a revocation only by a trusted revocation
  authority. Absence of trust is not trust.
- **OM-4 — Honest incompleteness.** A context does not claim to be globally
  complete. Where an observation required to decide is unobservable, the verifier
  MUST surface it — as *unverifiable* (RFC-0001, §5.6), or via an RFC-0001 default
  where one is defined (e.g., absence of revocation facts means "not revoked",
  RFC-0001 D-10). The context MUST NOT fabricate a fact to fill a gap, and the
  verifier MUST NOT assume one.
- **OM-5 — Content integrity.** Every artifact resolved by reference
  (constitution, testimony, evidence) is content-addressed. The verifier MUST
  confirm that resolved content hashes to the requested address; content that
  fails this check MUST be treated as unobservable, never silently accepted.
- **OM-6 — Determinism and immutability.** A context is an immutable value.
  Observing it has no side effects, and the same observation MUST yield the same
  answer every time.

---

## 4. Structure and Fields

### 4.1 Field Definition Conventions

Each field is specified by **Name**, **Type** (abstract; concrete encoding per
RFC-0001 D-2 — JCS JSON, RFC 3339 UTC timestamps, base64url binaries, multibase
base32 content addresses), **Obligation** (REQUIRED/OPTIONAL), **Semantics**,
**Immutability**, and **Validation**. Every field of a LegitimacyContext is
immutable (OM-6).

### 4.2 Field Catalog

#### 4.2.1 `identifier`

- **Type:** string.
- **Obligation:** REQUIRED.
- **Semantics:** the stable identity of this observation, so a
  `VerificationResult` can cite exactly which context produced a determination
  (supports reproducibility, RFC-0001 INV-6).
- **Immutability:** immutable.
- **Validation:** MUST be present and non-empty. A content-addressed generation
  scheme is possible but not required here; see [OQ-1](#9-open-questions).

#### 4.2.2 `verification_time`

- **Type:** RFC 3339 timestamp, UTC, `Z`-suffixed.
- **Obligation:** REQUIRED.
- **Semantics:** the single instant at which the context's reality is asserted
  (OM-1). The verifier uses this — never a local clock — to evaluate the NAct's
  temporal window (RFC-0001 D-12).
- **Immutability:** immutable.
- **Validation:** MUST be a valid RFC 3339 UTC timestamp.

#### 4.2.3 `skew_tolerance`

- **Type:** non-negative duration (seconds).
- **Obligation:** OPTIONAL; default `0`.
- **Semantics:** a tolerance the assembler permits when comparing
  `verification_time` to the NAct's `creation_time` / `expiration_time`
  (RFC-0001 D-12). The verifier defines no skew of its own.
- **Immutability:** immutable.
- **Validation:** MUST be greater than or equal to `0`. Whether the tolerance
  applies symmetrically to both bounds is unresolved; see
  [OQ-6](#9-open-questions).

#### 4.2.4 `trusted_constitutions`

- **Type:** collection of constitution artifacts keyed by content address
  (`address → artifact`).
- **Obligation:** REQUIRED (MAY be empty).
- **Semantics:** the constitutions the verifier is permitted to treat as
  authentic and trusted (RFC-0001 D-5). An NAct's `constitution_reference`
  resolves if and only if its `hash` is a key here. Artifacts are **opaque** to
  this RFC; their internal structure is defined by the Constitution RFC.
- **Immutability:** immutable.
- **Validation:** each artifact's content MUST hash to its key (OM-5); keys MUST
  be unique. An empty collection is valid but means no NAct can be adjudicated
  *valid* in this context.

#### 4.2.5 `resolved_testimony`

- **Type:** collection of testimony artifacts keyed by **epistemic artifact
  content address** (`ea1:…`, RFC-0012).
- **Obligation:** OPTIONAL; default empty.
- **Semantics:** the testimony the verifier is permitted to resolve and
  integrity-check when an NAct's `testimony_reference` (RFC-0001 D-6) or its
  constitution requires it.
- **Immutability:** immutable.
- **Validation:** keys MUST be RFC-0012 `ea1:` epistemic artifact addresses —
  **not** the constitution `b…` multibase/multihash content address (§4.2.4),
  which is a distinct, domain-separated family and is structurally invalid here.
  Each artifact's content MUST hash to its key (OM-5); keys MUST be unique.
  Artifacts are opaque to this RFC.

#### 4.2.6 `resolved_evidence`

- **Type:** collection of evidence artifacts keyed by **epistemic artifact
  content address** (`ea1:…`, RFC-0012).
- **Obligation:** OPTIONAL; default empty.
- **Semantics:** as for `resolved_testimony`, for evidence references
  (RFC-0001 D-6).
- **Immutability:** immutable.
- **Validation:** keys MUST be RFC-0012 `ea1:` epistemic artifact addresses (as
  for `resolved_testimony`); the constitution `b…` grammar is invalid here. Each
  artifact's content MUST hash to its key; keys MUST be unique. Artifacts are
  opaque to this RFC.

#### 4.2.7 `issuer_keyring`

- **Type:** collection of issuer trust records keyed by issuer identifier
  (`ik1:…`), each record carrying the authorized public key(s), a trust status,
  and an optional validity window.
- **Obligation:** REQUIRED (MAY be empty).
- **Semantics:** encodes the authority-over-issuer decision that RFC-0001 D-4
  left to deployment policy. An NAct's issuer is recognized only if a record
  exists, its status is *trusted*, the NAct's signing key matches an authorized
  key in the record, and (if a validity window is present) `verification_time`
  falls within it.
- **Immutability:** immutable.
- **Validation:** keys MUST be well-formed `ik1:` issuer identifiers; each
  authorized public key MUST be well-formed for its algorithm (RFC-0001 D-1);
  trust status MUST be drawn from a fixed set (e.g., `trusted`, `untrusted`,
  `revoked`). The precise record shape and key-rotation model are partly
  unresolved; see [OQ-3](#9-open-questions).

#### 4.2.8 `revocation_facts`

- **Type:** object carrying the set of revoked NAct identifiers as-of
  `verification_time`, together with the attesting revocation authority.
- **Obligation:** OPTIONAL.
- **Semantics:** RFC-0001 D-10. When present and attested by a trusted authority,
  an NAct whose `id` is in the set is *revoked*. When **absent**, the context
  asserts no revocation, which per RFC-0001 D-10 means "not revoked" (revocation
  is an affirmative assertion).
- **Immutability:** immutable.
- **Validation:** revoked identifiers MUST be well-formed NAct `id`s; the
  attesting authority MUST be identifiable and its trust establishable within the
  context. How the authority's attestation is trusted (e.g., via a keyring entry)
  is unresolved; see [OQ-4](#9-open-questions).

#### 4.2.9 `nonce_ledger`

- **Type:** object asserting authority over nonce uniqueness within a declared
  scope as-of `verification_time`, carrying the set of consumed nonces.
- **Obligation:** OPTIONAL.
- **Semantics:** RFC-0001 D-9. Its **presence** asserts that the context is
  authoritative for replay within its declared scope. When present, an NAct whose
  `nonce` is in the consumed set is a replay (→ *invalid*), and a nonce not in the
  set is fresh. When **absent**, replay is **unobservable**, so the replay
  condition is *unverifiable* (RFC-0001, §5.6). This asymmetry with
  `revocation_facts` is deliberate: freshness is a positive claim that requires
  authority; non-revocation is a default.
- **Immutability:** immutable.
- **Validation:** consumed nonces MUST be well-formed (base64url of 16 bytes,
  RFC-0001 D-9); the uniqueness scope MUST be declared. The scope's meaning
  (global, per-issuer, per-constitution) is unresolved; see
  [OQ-5](#9-open-questions).

#### 4.2.10 `metadata`

- **Type:** mapping of string to string.
- **Obligation:** OPTIONAL; default empty.
- **Semantics:** non-constitutional provenance and audit annotations (e.g., the
  assembler's identity or build tag). It MUST NOT carry facts the verifier relies
  on to reach a determination.
- **Immutability:** immutable.
- **Validation:** keys and values MUST be strings.

---

## 5. Resolution Semantics

A verifier reaches a determination only by drawing **observations** from the
context. This section specifies how each observation is answered. It does **not**
specify how observations combine into a verdict — that is RFC-0001, §5, and the
Verifier RFC. Each observation below states only what the context yields; the
parenthetical determination is the RFC-0001 mapping, included for orientation.

- **Resolve constitution.** Given the NAct's `constitution_reference`
  `{hash, version}`: if `hash` is not a key in `trusted_constitutions`, the
  constitution is **unobservable** (→ *unverifiable*). If present, the verifier
  MUST confirm the artifact hashes to `hash` (OM-5) and honor the version pin;
  the artifact is then the trusted constitution.
- **Resolve testimony / evidence.** Given a reference `{hash, type}`: look it up
  in `resolved_testimony` / `resolved_evidence`; confirm the content hashes to
  `hash`. Absent or mismatched content is **unobservable** — and if the
  constitution requires that item, the NAct MUST NOT be adjudicated *valid*
  (RFC-0001 D-6).
- **Evaluate temporal position.** Compare `verification_time`, widened by
  `skew_tolerance`, to the NAct's `[creation_time, expiration_time)`. Outside the
  window (→ *expired*); inside, the temporal condition holds. No clock is read
  (OM-2).
- **Recognize issuer.** Given the NAct's `issuer` and the signing key in its
  `signature`: find the `issuer_keyring` record for `issuer`; require status
  *trusted*, a matching authorized key, and (if present) `verification_time`
  within the key's validity window. A missing or untrusted record makes the
  issuer **unobservable as authorized** (→ *unverifiable* for authorization,
  distinct from a cryptographic failure which is *tampered*).
- **Check revocation.** If `revocation_facts` is present and its authority is
  trusted, then `id ∈ revoked` (→ *revoked*), else not revoked. If absent, not
  revoked (RFC-0001 D-10).
- **Check nonce.** If `nonce_ledger` is present and its scope applies, then
  `nonce ∈ consumed` (→ *invalid*, replay) else fresh. If absent, the replay
  condition is **unobservable** (→ *unverifiable*) (RFC-0001 D-9).

In every case, an unobservable fact is surfaced per OM-4; it is never assumed.

---

## 6. Invariants

The following MUST hold for every LegitimacyContext in every conforming
implementation.

- **INV-1 — Immutability.** A LegitimacyContext MUST NOT be mutated after
  construction. It is a snapshot, not a mutable store.
- **INV-2 — Single instant.** A context MUST have exactly one `verification_time`,
  and every fact it carries is asserted to hold at that instant (OM-1).
- **INV-3 — Closure.** A verifier MUST derive every observation solely from the
  context; it MUST NOT perform I/O or read ambient state (OM-2). The context is
  the entirety of the verifier's observable reality.
- **INV-4 — Explicit trust.** Trust MUST be represented as data within the
  context (`trusted_constitutions`, `issuer_keyring`, a trusted revocation
  authority). Nothing is trusted by default (OM-3).
- **INV-5 — Content integrity.** Every resolved artifact MUST be verifiable
  against its content address; artifacts that fail MUST be treated as absent
  (OM-5).
- **INV-6 — Honest incompleteness.** A context MUST NOT fabricate facts to appear
  complete. Absent observations MUST be resolvable to *unverifiable* or to a
  defined RFC-0001 default, never to a silent *valid* (OM-4).
- **INV-7 — Determinism.** Observing a context MUST be free of side effects and
  MUST yield identical answers for identical queries (OM-6), so that
  `(NAct, context)` determines the verification result (RFC-0001 INV-6).
- **INV-8 — Environment, not instrument.** A context MUST NOT contain the NAct
  under verification; the two are distinct inputs to the verifier.
- **INV-9 — Facts are admitted, not discovered.** *The verifier never discovers
  facts; it only evaluates facts admitted into the LegitimacyContext.* Discovery
  (selecting which facts are real and trusted) is the assembler's responsibility
  ([Section 2.5](#25-two-responsibilities-assembly-and-attestation)); evaluation
  is the verifier's. This is a core invariant of Constitutional Computation
  (see [Section 3.0](#30-foundational-principle)).

---

## 7. Boundaries

A LegitimacyContext is a static, immutable snapshot of facts. It MUST NOT contain,
and MUST NOT be interpreted as containing, any of the following.

- **No live access.** No database handle, connection, callback, or query
  interface. A context is read, not queried against the world.
- **No mutation or refresh.** No field that updates over time; a new instant
  requires a new context.
- **No clock or I/O.** The time is the `verification_time` field, not a reading;
  a context performs no I/O.
- **No verdict or score.** No determination, `μ`, `ξ`, or judgement; a context is
  input only.
- **No constitutional rule logic.** A context carries constitutions as opaque
  artifacts; it does not define or evaluate their rules.
- **No implicit trust policy.** A context does not compute trust dynamically;
  trust is fixed as data by the assembler.
- **No claim of global truth.** A context represents the *permitted* observable
  slice and asserts nothing about reality outside itself.

---

## 8. Security Considerations

- **The assembler is trusted-to-scope; the attestor warrants faithfulness.**
  Because the context *is* the verifier's observable reality
  ([Section 2.5](#25-two-responsibilities-assembly-and-attestation)), the
  *assembler* decides what the verifier may know and trust: a malicious or
  careless assembler can withhold a constitution (forcing *unverifiable*) or omit
  revocation facts (yielding "not revoked"). Separately, the *attestor* warrants
  that the assembled context faithfully represents reality at its
  `verification_time`; a verifier's and an auditor's trust in the context derives
  from that attestation, not from assembly alone. Deployments MUST treat both
  responsibilities as security-relevant and constrain who may perform each. The
  attestation *mechanism* is unresolved; see [OQ-2](#9-open-questions).
- **Integrity over trust.** Content addressing (OM-5, INV-5) means a compromised
  *resolver* cannot substitute artifacts undetectably; it can at most make an
  artifact unobservable. This bounds resolver compromise to denial, not forgery.
- **Time provenance.** `verification_time` is asserted by the assembler. A false
  time can make an expired NAct appear live or vice versa. Trusting the time
  source is a deployment concern; see [OQ-7](#9-open-questions).
- **Revocation availability is a policy obligation.** Because absent revocation
  facts mean "not revoked" (RFC-0001 D-10), deployments needing hard revocation
  guarantees MUST populate `revocation_facts`; omission fails open for revocation
  by design, and this MUST be understood.
- **Replay authority is scoped.** The `nonce_ledger`'s guarantee is only as strong
  as its declared scope and the completeness of its consumed set; a ledger that
  under-claims scope can let a replay across scopes appear fresh
  ([OQ-5](#9-open-questions)).

---

## 9. Open Questions

The following MUST be resolved (here or in a companion RFC) before a conforming
implementation is built. This document does not guess.

- **OQ-1 — Context identity scheme.** Is `identifier` assigned or content-addressed
  over the context's facts? Content addressing would make two contexts with
  identical observable reality share an identity, aiding reproducibility.
- **OQ-2 — Context attestation mechanism.** By what scheme does an *attestor*
  ([Section 2.5](#25-two-responsibilities-assembly-and-attestation)) assert that a
  LegitimacyContext faithfully represents reality at its `verification_time` — a
  signature over the context, a separate attestation artifact, or otherwise (cf.
  RFC-0001 D-1) — so a `VerificationResult` can prove which reality was observed
  and on whose warranty? The *existence* of the attestor role is settled
  (Decision, this revision); only the mechanism is open.
- **OQ-3 — Keyring record shape and key rotation.** The exact structure of an
  issuer trust record, the semantics of validity windows, and the relationship
  between key revocation and NAct revocation (RFC-0001 D-4, D-10).
- **OQ-4 — Revocation authority trust.** How is the revocation authority's
  attestation verified within the context — via an `issuer_keyring` entry, a
  dedicated trust anchor, or otherwise?
- **OQ-5 — Nonce uniqueness scope.** What scopes are meaningful (global,
  per-issuer, per-constitution, per-action), how is a scope declared, and how does
  a verifier confirm a ledger's scope covers the NAct at hand?
- **OQ-6 — Skew semantics.** Does `skew_tolerance` apply symmetrically to both
  temporal bounds, and does it affect the as-of instant used for revocation and
  nonce facts?
- **OQ-7 — Time provenance.** Is `verification_time` required to be attested by a
  trusted time source, and if so, how is that attestation represented?
- **OQ-8 — Artifact resolution completeness.** May a context declare, per
  dimension, that it is *authoritative and complete* (an explicit authority
  manifest), to distinguish "no such fact exists" from "this context does not
  carry that fact"? The `nonce_ledger`-present/absent mechanism handles one case;
  a general manifest may be warranted.
- **OQ-9 — Constitution artifact opacity.** This RFC treats constitutions as
  opaque content-addressed artifacts. The Constitution RFC must define their
  structure, including how required testimony/evidence types (RFC-0001 D-6) and
  authority-demand identifiers (RFC-0001 D-7) are declared, before the verifier
  can evaluate rules.
- **OQ-10 — Constitution version semantics.** If an NAct references constitution
  version *X* and a newer version exists in the context at `verification_time`,
  which constitution is evaluated? **Architectural direction (requires
  confirmation, not permanently settled):** verification evaluates the
  constitution *explicitly referenced* by the NAct; a verifier MUST NEVER silently
  substitute newer constitutional rules. Consistent with the version pin honored
  in [Section 5](#5-resolution-semantics) and `constitution_reference.version`
  ([Section 4.2.4](#424-trusted_constitutions)). The Constitution RFC SHOULD
  confirm this and define version identity, ordering, and any explicit,
  non-silent upgrade path.

---

## 10. Relationship to Companion Specifications

- **RFC-0001 (Accepted, v1.0)** — the NAct. This document supplies the second
  input its verification requires.
- **Constitution RFC (pending)** — defines the internal structure of the
  artifacts held in `trusted_constitutions`, including rule declaration and
  required-testimony/evidence types. Blocks OQ-9.
- **Verifier / VerificationResult RFC (pending)** — defines how observations from
  a LegitimacyContext combine into a determination and the scores `μ`
  (legitimacy) and `ξ` (coherence). This document deliberately stops at supplying
  observations.

The **Local Verifier remains suspended** until the Constitution and
Verifier/VerificationResult RFCs are accepted. With RFC-0002, the verifier's
**inputs** are fully specified; its **judgement** is not.

---

## 11. References

### 11.1 Normative

- **RFC-0001** — *NAct Constitutional Specification* (Accepted, v1.0).
- **RFC 2119** — *Key words for use in RFCs to Indicate Requirement Levels.*
- **RFC 3339** — *Date and Time on the Internet: Timestamps.*
- **RFC 8785** — *JSON Canonicalization Scheme (JCS).*

### 11.2 Informative

- Prior Intentics Runtime design notes: `docs/architecture.md`,
  `docs/object-model.md`, `docs/evaluation-plan.md`.

---

## Appendix A. Field Summary

| Field | Type (encoding) | Obligation |
|---|---|---|
| `identifier` | string | REQUIRED |
| `verification_time` | RFC 3339 UTC | REQUIRED |
| `skew_tolerance` | non-negative seconds (default 0) | OPTIONAL |
| `trusted_constitutions` | address → constitution artifact | REQUIRED (MAY be empty) |
| `resolved_testimony` | address → testimony artifact | OPTIONAL |
| `resolved_evidence` | address → evidence artifact | OPTIONAL |
| `issuer_keyring` | `ik1:` id → trust record | REQUIRED (MAY be empty) |
| `revocation_facts` | `{revoked[], authority}` | OPTIONAL |
| `nonce_ledger` | `{scope, consumed[]}` | OPTIONAL |
| `metadata` | string → string | OPTIONAL |

## Appendix B. RFC-0001 Decision Coverage

| RFC-0001 Decision | Satisfied by |
|---|---|
| D-4 — issuer↔key trust | `issuer_keyring` (§4.2.7) |
| D-5 — constitution resolution & trust | `trusted_constitutions` (§4.2.4) |
| D-6 — testimony/evidence resolution | `resolved_testimony`, `resolved_evidence` (§4.2.5–4.2.6) |
| D-9 — nonce/replay facts | `nonce_ledger` (§4.2.9) |
| D-10 — revocation facts | `revocation_facts` (§4.2.8) |
| D-12 — verification time & skew | `verification_time`, `skew_tolerance` (§4.2.2–4.2.3) |

---

*End of RFC-0002 v1.0 (Accepted).*
