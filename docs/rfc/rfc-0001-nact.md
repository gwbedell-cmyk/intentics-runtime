# RFC-0001: NAct Constitutional Specification

| | |
|---|---|
| **RFC** | 0001 |
| **Title** | NAct Constitutional Specification |
| **Category** | Standards Track (Normative) |
| **Status** | Accepted |
| **Version** | 1.0 |
| **Date** | 2026-07-05 |
| **Editor** | Intentics Runtime — Specification Editor |
| **Applies to** | Intentics Runtime, NAct format version `1` |

## Status of This Memo

This document is a **normative specification**. It defines the constitutional
meaning, structure, lifecycle, and invariants of an **NAct** ("n[act]"). It is
authoritative: every conforming implementation of the Intentics Runtime MUST
follow it.

This is a **design specification only**. It contains no implementation and no
pseudocode.

**Status:** this specification is **Accepted** as version **1.0**. The fourteen
Open Questions of the draft were resolved as normative **Decisions (D-1 … D-14)**
in [Section 9, Resolved Decisions](#9-resolved-decisions), and are reflected
throughout the field catalog and verification semantics. Acceptance fixes the
constitutional meaning, structure, and invariants of an NAct; conforming
implementations MUST follow this document.

Two decisions carry a standing, **non-blocking** obligation that acceptance does
not discharge: the cryptographic suite (D-1) and the canonical serialization
(D-2) SHOULD receive an independent security review before a production
deployment relies on them. These are conservative, standards-aligned defaults,
not the only admissible answers; a future minor revision MAY refine them without
altering the NAct's constitutional semantics.

## Abstract

An NAct is a signed, immutable, self-contained constitutional instrument that
**demands** authority to perform one specific action, under one specific
constitution, justified by referenced testimony and evidence, and bounded in
time. An NAct is the unit that a verifier independently adjudicates for
constitutional legitimacy. This document specifies what an NAct is, why it
exists, the authority it represents, its lifecycle, its required fields, the
semantics of its verification states, and the invariants every NAct MUST uphold.

---

## 1. Introduction

### 1.1 Purpose

The Intentics Runtime makes constitutional authority **explicit, portable,
verifiable, and non-repudiable**. Rather than allowing authority to remain
implicit in code paths, the Runtime represents a single demand for authority as
a discrete object that any party can independently verify without trusting the
issuer and without contacting a central authority. That object is the NAct.

This RFC is the constitutional definition of that object.

### 1.2 Scope

This document specifies:

- the definition, rationale, and constitutional meaning of an NAct;
- the NAct lifecycle;
- the fields of an NAct, with their types, obligations, semantics, immutability,
  and validation rules;
- the semantics of the verification determinations an NAct may receive; and
- the invariants and boundaries every NAct MUST uphold.

This document does **not** specify:

- the verification procedure or its scoring outputs (legitimacy `μ`, coherence
  `ξ`) — those belong to a companion RFC on the verifier and its
  `VerificationResult` (D-11);
- the full `LegitimacyContext` structure — the inputs a verifier is supplied —
  beyond the requirement that it exists and carries all external state (see
  [Section 5](#5-verification-semantics) and D-9, D-10, D-12);
- transport, storage, or persistence of NActs.

The cryptographic suite, canonical serialization, key model, and revocation
mechanism — Open in v0.1 — are **resolved** here (D-1 … D-6, D-9, D-10).

### 1.3 Relationship to the Intentics Runtime

The Intentics Runtime already defines a descriptive constitutional object model
(actors, actions, contexts, constraints, boundaries, requests), a result
envelope, a constraint registry, a request builder, an intake validator, and an
evaluation plan. None of these decide anything; they are descriptive
infrastructure.

The NAct sits **above** that descriptive layer: it is the *instrument* whose
legitimacy the Runtime will adjudicate. Per **D-8**, an NAct's
`action_specification` **embeds a canonical `ConstitutionalRequest`**, and per
**D-7** its `authority_demand` references the existing constraint/boundary
vocabulary by identifier. The NAct therefore wraps — and does not redefine — the
Sprint 3–8 model.

### 1.4 Requirements Language

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**,
**SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **MAY**, and **OPTIONAL** in this
document are to be interpreted as described in RFC 2119.

### 1.5 Terminology

- **NAct** — a normative act; the instrument specified by this document.
- **Issuer** — the principal that asserts an NAct and is bound to it by
  signature. Identified by a key-derived identifier (D-4).
- **Constitution** — the versioned normative framework against which an NAct's
  legitimacy is adjudicated. Referenced by an NAct; never contained in it.
- **Verifier** — a party that adjudicates an NAct's legitimacy against a
  constitution, given a `LegitimacyContext`. A verifier is a pure function of its
  inputs. Specified in a companion RFC.
- **LegitimacyContext** — the complete set of external inputs a verifier requires
  to reach a deterministic determination: the verification time, the resolved and
  trusted constitution, resolved testimony/evidence, an issuer keyring/trust
  policy, revocation facts, and nonce/replay facts (D-9, D-10, D-12). Its full
  schema is specified in a companion RFC.
- **Canonical serialization** — the single, deterministic byte representation of
  an NAct over which its signature is computed: RFC 8785 JCS (D-2, and see
  [Section 4.3](#43-canonical-serialization)).
- **Determination** — the outcome a verifier assigns to an NAct: one of *valid*,
  *invalid*, *expired*, *revoked*, *tampered*, or *unverifiable*.

---

## 2. What an NAct Is

### 2.1 Definition

An **NAct** is a signed, immutable, self-contained constitutional instrument
that demands the authority to perform exactly one specified action, under exactly
one specified constitution, within a bounded validity window, and that carries or
references all justification (testimony, evidence) required for its legitimacy to
be independently adjudicated.

An NAct is comparable in role to a signed writ, a warrant, or a capability
token: a portable, verifiable, non-repudiable instrument that *authorizes by
being verified*, and that performs nothing by itself.

### 2.2 Why an NAct Exists

An NAct exists to satisfy four properties that implicit authority cannot:

1. **Explicitness.** The complete claim of authority — who, what, under which
   constitution, justified how, valid until when — is captured in one object.
2. **Portability.** The instrument can be transmitted, stored, and presented
   independently of the system that issued it.
3. **Independent verifiability.** Any party can verify an NAct locally, from the
   NAct and a `LegitimacyContext` alone, without trusting the issuer and without
   contacting a central service.
4. **Non-repudiation.** The issuer's signature binds them irrevocably to the
   exact content of the demand.

### 2.3 Constitutional Authority Represented

An NAct represents a **demand for authority**, not a grant of authority.

An NAct asserts: *"I, the issuer, demand the authority to perform this action,
and I claim that authority is legitimate under this constitution, as justified by
this testimony and evidence, until this expiration."*

Authority is **conferred only** when a verifier adjudicates the NAct *valid*
against the referenced constitution within a `LegitimacyContext`. The NAct itself
confers nothing; it carries the claim and the justification for adjudication. An
NAct that has never been verified, or that is verified *invalid*, represents a
demand only — never authority.

### 2.4 What an NAct Does NOT Represent

An NAct is **not**:

- an execution, a side effect, or a result of the action it specifies;
- a decision, verdict, or legitimacy score (those are the verifier's output);
- a persistent permission, role, grant, or session — an NAct is single-use and
  time-bounded;
- the constitution, the testimony, or the evidence themselves (it references
  them);
- mutable state, a workflow, or a container of control flow.

See [Section 7, Boundaries](#7-boundaries), for the normative statement of
non-goals.

---

## 3. Lifecycle

An NAct progresses through the states below. A conforming implementation MUST
represent these states unambiguously. The states *expired* and *revoked* are
**adjudication outcomes** relative to a time and context, not intrinsic stored
states of the object; they are listed here because the lifecycle model refers to
them. The distinction is normative and is elaborated in
[Section 5](#5-verification-semantics).

### 3.1 States

1. **Proposed.** A draft NAct exists in intent. Fields MAY be incomplete. It is
   not yet canonicalized and carries no signature. A proposed NAct is not yet a
   complete NAct.
2. **Compiled.** The NAct has been canonicalized by a compiler into its
   deterministic serialization; `compiler_version`, `nonce`, `creation_time`,
   `expiration_time`, and `id` are fixed. All fields except `signature` are
   present and final. The NAct is ready to be signed but is not yet binding.
3. **Signed.** The issuer has produced `signature` over the canonical
   serialization of all other fields. **The NAct is now complete and immutable.**
   This is the first state in which the object is an NAct in the full normative
   sense.
4. **Verified.** A verifier has adjudicated the signed NAct against a constitution
   within a `LegitimacyContext` and produced a determination. Per **D-11**,
   *verified* is **relative to that verifier, context, and time** and is not
   recorded in the NAct; each verification yields a separate `VerificationResult`.
5. **Executed.** The action specified by a *valid* NAct has been carried out by
   some executor. Execution is **out of scope** for the NAct and for this RFC.
   This state exists only to mark that an NAct's demand has been acted upon
   exactly once.
6. **Expired.** The current time is at or beyond `expiration_time`. An expired
   NAct MUST NOT be adjudicated *valid*.
7. **Revoked.** An authority external to the NAct has asserted that the NAct is no
   longer legitimate, independent of its content or expiration (D-10).
8. **Archived.** The NAct is retained for audit but is terminal: it MUST NOT
   transition to any other state and MUST NOT be adjudicated *valid*.

### 3.2 Transitions

- `Proposed → Compiled → Signed` is the only path by which a complete NAct comes
  into being. `Compiled → Signed` MUST NOT alter any field.
- From **Signed**, an NAct MAY be **Verified** any number of times, by any number
  of verifiers, each producing an independent determination.
- **Expired** and **Revoked** are reachable from **Signed** (and from
  **Verified**) whenever the temporal or revocation conditions hold; they are
  determinations, not mutations of the object.
- **Executed** is reachable only from a *valid* determination and MUST occur at
  most once per NAct (enforced outside the NAct; see D-9).
- **Archived** is terminal and reachable from any state once the NAct is retired.

### 3.3 Statelessness Note

Because an NAct is immutable after signing, none of the states from *Verified*
onward modify the NAct. They describe the NAct's *relationship* to a time, a
context, and external facts. This separation is what allows verification to be
stateless, deterministic, and side-effect-free.

---

## 4. Structure and Fields

### 4.1 Field Definition Conventions

Each field is specified by **Name**, **Type** (an abstract type with the concrete
encoding fixed by [Section 4.3](#43-canonical-serialization)), **Obligation**
(REQUIRED/OPTIONAL for a *signed* NAct; drafts MAY omit not-yet-determined
fields), **Semantics**, **Immutability**, and **Validation**.

Unless stated otherwise, **every field of a signed NAct is immutable**: it MUST
NOT change after signing, and any change MUST cause the NAct to be adjudicated
*tampered* ([Section 5.5](#55-tampered)).

Binary values (`signature.value`, `signature.public_key`, `nonce`, all hashes)
are encoded as **base64url without padding**, except `id`, `issuer`, and
reference hashes, which use the multibase-style prefixes defined below.

### 4.2 Field Catalog

#### 4.2.1 `id`

- **Type:** content address string, form `na1:<base32(sha-256)>` (D-3).
- **Obligation:** REQUIRED (fixed at *compiled*).
- **Semantics:** the single, unique identity of the NAct, derived from its
  content.
- **Immutability:** immutable.
- **Validation:** MUST equal `na1:` + base32(SHA-256(JCS(all fields **except**
  `id` and `signature`))). Because it is content-derived, uniqueness follows from
  collision resistance ([INV-2](#6-constitutional-invariants), D-3).

#### 4.2.2 `version`

- **Type:** version token (string; this RFC defines `"1"`).
- **Obligation:** REQUIRED.
- **Semantics:** the NAct **format** version. Distinct from `compiler_version`.
- **Immutability:** immutable.
- **Validation:** MUST identify a recognized format version; an unrecognized
  version MUST yield *unverifiable* ([Section 5.6](#56-unverifiable)).

#### 4.2.3 `issuer`

- **Type:** key-derived principal identifier, form `ik1:<base32(sha-256(pubkey))>`
  (D-4).
- **Obligation:** REQUIRED.
- **Semantics:** the principal demanding the authority; the party bound by
  `signature`.
- **Immutability:** immutable.
- **Validation:** MUST equal `ik1:` + base32(SHA-256(`signature.public_key`)),
  binding the identifier to the signing key; the key MUST additionally be trusted
  per the context keyring (D-4).

#### 4.2.4 `constitution_reference`

- **Type:** object `{ "hash": <multibase base32 SHA-256>, "version": <string> }`
  (D-5).
- **Obligation:** REQUIRED.
- **Semantics:** identifies the exact constitution (and version) under which
  authority is demanded and against which legitimacy is adjudicated.
- **Immutability:** immutable.
- **Validation:** MUST be present and version-pinned; the constitution supplied
  by the context MUST hash to `constitution_reference.hash` and MUST be in the
  context's trusted-constitution set. An unresolvable or untrusted reference MUST
  yield *unverifiable* ([INV-9](#6-constitutional-invariants), D-5).

#### 4.2.5 `testimony_reference`

- **Type:** array of objects `{ "hash": <multibase base32 SHA-256>,
  "type": <string> }` (D-6).
- **Obligation:** OPTIONAL at the schema level; individual items MAY be REQUIRED
  by the referenced constitution.
- **Semantics:** content-addressed references to the testimony offered in
  justification.
- **Immutability:** immutable.
- **Validation:** each present item MUST resolve via the context to content that
  hashes to its `hash`; if the constitution requires testimony that is absent or
  fails integrity, the NAct MUST NOT be adjudicated *valid* (D-6).

#### 4.2.6 `evidence_reference`

- **Type:** array of objects `{ "hash": <multibase base32 SHA-256>,
  "type": <string> }` (D-6).
- **Obligation:** OPTIONAL at the schema level; individual items MAY be REQUIRED
  by the referenced constitution.
- **Semantics:** content-addressed references to the evidence offered in
  justification.
- **Immutability:** immutable.
- **Validation:** as for `testimony_reference`
  ([Section 4.2.5](#425-testimony_reference)). "Required evidence" is declared by
  the constitution (D-6).

#### 4.2.7 `authority_demand`

- **Type:** object `{ "constraint_identifiers": [<string>],
  "boundary_identifiers": [<string>] }` (D-7).
- **Obligation:** REQUIRED.
- **Semantics:** the precise statement of the constitutional authority claimed
  necessary, expressed as the constraint and boundary identifiers (from the
  existing vocabulary) the action is asserted to require and satisfy.
- **Immutability:** immutable.
- **Validation:** MUST be present and well-formed; every referenced identifier
  MUST be resolvable within the referenced constitution; the demand MUST be
  commensurate with `action_specification` — it MUST NOT claim less authority
  than the action requires, and MUST NOT be adjudicated *valid* for authority the
  constitution does not grant (D-7).

#### 4.2.8 `action_specification`

- **Type:** the canonical dictionary form of a `ConstitutionalRequest`, i.e. the
  object produced by `ConstitutionalRequest.to_dict()` (D-8).
- **Obligation:** REQUIRED.
- **Semantics:** the precise, descriptive specification of the single action that
  would be performed if the NAct were executed.
- **Immutability:** immutable.
- **Validation:** MUST be a structurally valid `ConstitutionalRequest`
  serialization (it MUST round-trip through `ConstitutionalRequest.from_dict`);
  MUST describe exactly one action; MUST NOT contain execution logic
  ([Section 7](#7-boundaries), D-8).

#### 4.2.9 `nonce`

- **Type:** base64url encoding of a 16-byte (128-bit) random value (D-9).
- **Obligation:** REQUIRED (fixed at *compiled*).
- **Semantics:** ensures the NAct is unique and non-replayable.
- **Immutability:** immutable.
- **Validation:** MUST decode to exactly 16 bytes. **A stateless local verifier
  cannot detect replay**; it validates only structural well-formedness and then
  consults the context's nonce facts: if the context reports the nonce consumed,
  the determination is *invalid*; if the context supplies no nonce facts, the
  replay condition is *unverifiable*; enforcement of uniqueness is the
  responsibility of the party that populates the context (D-9).

#### 4.2.10 `creation_time`

- **Type:** RFC 3339 timestamp, UTC, `Z`-suffixed (D-2).
- **Obligation:** REQUIRED (fixed at *compiled*).
- **Semantics:** the instant the NAct was created.
- **Immutability:** immutable.
- **Validation:** MUST be a valid RFC 3339 UTC timestamp; MUST be strictly less
  than `expiration_time`. The verifier compares against the context-supplied
  verification time only (D-12); it MUST NOT read a local clock.

#### 4.2.11 `expiration_time`

- **Type:** RFC 3339 timestamp, UTC, `Z`-suffixed (D-2).
- **Obligation:** REQUIRED — non-expiring NActs are not permitted (D-13).
- **Semantics:** the instant at and after which the NAct is *expired* and MUST
  NOT be adjudicated *valid*.
- **Immutability:** immutable.
- **Validation:** MUST be a valid RFC 3339 UTC timestamp strictly greater than
  `creation_time`.

#### 4.2.12 `signature`

- **Type:** object `{ "alg": "Ed25519", "public_key": <base64url>,
  "value": <base64url> }` (D-1).
- **Obligation:** REQUIRED for a signed NAct; absent in *proposed* and *compiled*
  states.
- **Semantics:** binds the issuer to the exact canonical content of all other
  fields, providing integrity, authenticity, and non-repudiation.
- **Immutability:** immutable; an NAct carries **exactly one** signature
  ([INV-3](#6-constitutional-invariants), D-14).
- **Validation:** `value` MUST verify, under `alg`, against `public_key` over the
  canonical serialization ([Section 4.3](#43-canonical-serialization)) of all
  other fields; and `issuer` MUST equal `ik1:` + base32(SHA-256(`public_key`)). A
  signature that does not verify MUST cause *tampered*
  ([Section 5.5](#55-tampered)); an unknown `alg` or an untrusted key MUST cause
  *unverifiable* ([Section 5.6](#56-unverifiable)) (D-1, D-4).

#### 4.2.13 `compiler_version`

- **Type:** version token (string).
- **Obligation:** REQUIRED (fixed at *compiled*).
- **Semantics:** the version of the compiler that produced the canonical
  serialization, recorded for provenance and reproducibility.
- **Immutability:** immutable.
- **Validation:** MUST be present; an unrecognized `compiler_version` that
  prevents reproducible canonicalization MUST yield *unverifiable*.

### 4.3 Canonical Serialization

Signing and verification are meaningful only over a single, deterministic byte
representation of an NAct. Therefore (D-2):

- An NAct's canonical serialization is a JSON object of its fields, serialized
  per **RFC 8785, JSON Canonicalization Scheme (JCS)**. This yields a
  deterministic, reproducible byte sequence
  ([INV-5](#6-constitutional-invariants)).
- The `signature.value` MUST be computed over the JCS serialization of **all
  fields except `signature`** (which includes `id`).
- The `id` MUST be computed over the JCS serialization of **all fields except
  `id` and `signature`** (D-3).
- Verification MUST re-derive both serializations and check the signature and the
  `id` over them; this MUST be reproducible
  ([INV-6](#6-constitutional-invariants)).

The choice of JSON+JCS aligns with the existing `to_dict()`/`from_dict()`
serialization used throughout the Runtime, keeps NActs human-inspectable, and is
language-agnostic. See D-2 for rationale and the residual security-review note.

---

## 5. Verification Semantics

A verifier adjudicates an NAct and assigns exactly one **determination**. A
determination is always **relative to** a verifier, a `LegitimacyContext`, and a
verification time; an NAct is never "valid" in the abstract.

The `LegitimacyContext` MUST supply every external input the verifier needs — the
verification time (D-12), the resolved and trusted constitution (D-5), resolved
testimony/evidence (D-6), the issuer keyring/trust policy (D-4), revocation facts
(D-10), and nonce/replay facts (D-9). This is what allows the verifier to be a
**pure function** of `(NAct, LegitimacyContext)`: stateless, deterministic, and
side-effect-free. The full `LegitimacyContext` schema is specified in a companion
RFC.

### 5.1 Valid

An NAct is **valid** (relative to a context and time) if and only if **all** of
the following hold:

1. cryptographic integrity and `signature` verify over the canonical
   serialization, and `issuer` matches the signing key;
2. `version` and `compiler_version` are recognized and permit reproducible
   canonicalization, and `id` re-derives correctly;
3. `constitution_reference` resolves to a trusted, version-pinned constitution;
4. all testimony and evidence **required by that constitution** are present and
   pass integrity checks;
5. the verification time is within `[creation_time, expiration_time)` (subject to
   any context-supplied skew, D-12);
6. the NAct is not revoked according to the context (D-10);
7. the `nonce` is well-formed and, per the context, has not been consumed (D-9);
   and
8. the constitution's rules adjudicate the `authority_demand` (commensurate with
   `action_specification`) as granted.

The precise rule-evaluation procedure and any legitimacy/coherence scoring are
**out of scope** for this RFC and are defined by the verifier RFC (D-11).

### 5.2 Invalid

An NAct is **invalid** when its integrity and signature verify (it is authentic
and untampered) and it is verifiable, but it **fails a constitutional or temporal
condition** — for example, required testimony/evidence is absent, the
`authority_demand` is not granted, the nonce is reported consumed, the NAct is
expired, or it is revoked. *Expired* and *revoked* are distinguished subtypes
(Sections [5.3](#53-expired), [5.4](#54-revoked)). *Invalid* is a **negative
determination**: the verifier concluded the NAct does not confer authority.

### 5.3 Expired

An NAct is **expired** when the context-supplied verification time is at or beyond
`expiration_time` (or before `creation_time`). Expiry is purely temporal and
deterministic; it is evaluated without reference to constitutional rules and
without a local clock (D-12). An expired NAct MUST NOT be adjudicated *valid*.

### 5.4 Revoked

An NAct is **revoked** when the `LegitimacyContext` asserts, on the authority of a
trusted revocation mechanism, that the NAct's `id` is revoked (D-10). Because
revocation is an affirmative external assertion, the **absence** of revocation
facts means "not revoked," not "unverifiable"; deployments requiring guaranteed
revocation checking MUST supply revocation facts in the context. A revoked NAct
MUST NOT be adjudicated *valid*.

### 5.5 Tampered

An NAct is **tampered** when its content does not match its `signature`, or when
`id` does not re-derive from its content. Tampering is an
**integrity/authenticity failure**, categorically distinct from *invalid*: an
invalid NAct is authentic but not authorized; a tampered NAct is not authentic at
all, and its other fields MUST NOT be trusted. A tampered NAct MUST NOT be
adjudicated *valid* and MUST NOT be further evaluated for constitutional rules.

### 5.6 Unverifiable

An NAct is **unverifiable** when the verifier **cannot reach a determination** —
for example: an unrecognized `version` or `compiler_version`; an unknown
signature `alg` or an untrusted issuer key; a `constitution_reference`,
testimony, or evidence that cannot be resolved or trusted; a missing
verification time; or missing nonce facts where replay-freedom is required.

*Unverifiable* is the **absence of a verdict**, not a negative verdict. A verifier
MUST NOT report *valid* or *invalid* when it lacks the inputs to justify either;
it MUST report *unverifiable*. Missing information is never silently treated as
authorization or as denial.

### 5.7 Determination Precedence

To keep verification deterministic, a verifier MUST evaluate determinations in the
following precedence, returning the first that applies:

1. **unverifiable** — the verifier lacks inputs to decide;
2. **tampered** — integrity/signature/`id` fails;
3. **expired** — outside the temporal window;
4. **revoked** — revoked per context;
5. **invalid** — a constitutional or nonce condition is not met;
6. **valid** — all conditions in [Section 5.1](#51-valid) hold.

This ordering ensures integrity and verifiability are established before any
constitutional judgement, and that no determination other than *valid* can be
mistaken for authorization.

---

## 6. Constitutional Invariants

The following invariants MUST hold for every signed NAct in every conforming
implementation.

- **INV-1 — Immutability.** A signed NAct MUST NOT be mutated. Any change produces
  a different NAct and invalidates the prior `signature`.
- **INV-2 — One identity.** An NAct MUST have exactly one `id`, content-derived
  and globally unique (D-3).
- **INV-3 — One signature.** An NAct MUST carry exactly one `signature` from
  exactly one issuer (D-14).
- **INV-4 — No mutation after signing.** Signing freezes the NAct; no field MAY
  change thereafter without detection as *tampered*.
- **INV-5 — Deterministic serialization.** The canonical serialization (JCS, D-2)
  MUST be deterministic and reproducible byte-for-byte.
- **INV-6 — Reproducible verification.** Given the same NAct and the same
  `LegitimacyContext`, verification MUST yield the same determination. Verifiers
  MUST be pure functions of their inputs.
- **INV-7 — Self-containment.** An NAct MUST carry, or reference by
  integrity-verifiable reference, everything required to adjudicate it, except the
  `LegitimacyContext`.
- **INV-8 — Temporal boundedness.** Every NAct MUST define a finite validity
  window via `creation_time` and `expiration_time` (D-13).
- **INV-9 — Reference integrity.** Every reference
  (`constitution_reference`, `testimony_reference`, `evidence_reference`) MUST be
  content-addressed, so resolution cannot substitute different content than the
  issuer signed over (D-5, D-6).
- **INV-10 — Singular action.** An NAct MUST specify exactly one action and demand
  exactly one coherent authority for it.

---

## 7. Boundaries

An NAct is a static, descriptive, signed instrument. It MUST NOT contain, and MUST
NOT be interpreted as containing, any of the following.

- **No execution logic.** An NAct MUST NOT contain code, scripts, or behaviour.
- **No AI reasoning.** An NAct MUST NOT contain model weights, prompts, or
  reasoning procedures. Any reasoning that produced the demand is external and, if
  relevant, referenced as testimony or evidence.
- **No workflow.** An NAct MUST NOT contain orchestration, sequencing, or control
  flow.
- **No persistent permissions.** An NAct MUST NOT confer a standing role,
  capability, or session; it is single-use and time-bounded.
- **No mutable state.** An NAct MUST NOT contain fields intended to change over its
  lifetime.
- **No constitution, testimony, or evidence by value.** An NAct references these;
  it MUST NOT embed them as its own content.
- **No verdict or score.** An NAct MUST NOT contain a legitimacy determination,
  `μ`, `ξ`, or any verifier output.
- **No transport or storage semantics.**

---

## 8. Security Considerations

- **Authenticity and non-repudiation** derive entirely from `signature` (Ed25519,
  D-1) over the JCS canonical serialization (D-2). The security of the whole model
  rests on these two choices; both SHOULD receive an independent cryptographic
  review before production use.
- **Self-certifying identity.** Because `issuer` is the hash of the signing public
  key (D-4), a signature that verifies inherently matches its claimed issuer;
  *authority* over that issuer, however, is a separate trust decision the context
  keyring MUST make. Verifiers MUST NOT treat "signature verifies" as "issuer
  authorized."
- **Replay.** The `nonce` is necessary but not sufficient; a stateless verifier
  cannot detect reuse. Deployments MUST provide replay protection through the
  party that populates the `LegitimacyContext` (D-9). Absent nonce facts, the
  replay condition is *unverifiable*, never a silent *valid*.
- **Reference substitution.** Content-addressed references (D-5, D-6) prevent
  post-signing substitution of the constitution, testimony, or evidence (INV-9).
- **Downgrade / unknown versions.** Unrecognized `version`, `compiler_version`, or
  `alg` MUST yield *unverifiable*, never a silent *valid*.
- **Time.** Determinations depend on a verification time supplied by the context
  (D-12); a verifier MUST NOT read a local clock, which would make verification
  non-deterministic and stateful.
- **Revocation availability.** Because absence of revocation facts means "not
  revoked" (D-10), deployments that require hard revocation guarantees MUST supply
  revocation facts; this is a deployment-policy obligation, stated here so it is
  not overlooked.

---

## 9. Resolved Decisions

The Open Questions of v0.1 are resolved as follows. Each decision is normative.
Where a decision has security or deployment-policy implications, a **Residual**
note records what still requires specialist review or deployment-level choice.

- **D-1 — Signature suite.** Ed25519 (EdDSA over Curve25519, RFC 8032) is the
  mandatory-to-implement baseline, carried as `signature.alg = "Ed25519"` with the
  public key and signature value in-band. *Rationale:* deterministic signatures
  (no per-signature RNG risk), ~128-bit security, compact keys/signatures, no
  curve/parameter negotiation, ubiquitous library support. Algorithm agility is
  provided by `alg`; additional suites (including a post-quantum suite) MAY be
  registered by later revision. *Residual:* the suite choice SHOULD be confirmed
  by an independent cryptographic review before production.
- **D-2 — Canonical serialization.** RFC 8785 JSON Canonicalization Scheme (JCS)
  over a JSON object of the fields; timestamps in RFC 3339 UTC (`Z`); binary
  values in base64url without padding. *Rationale:* standardized, deterministic,
  human-inspectable, language-agnostic, and consistent with the Runtime's existing
  dict serialization. *Residual:* confirm JCS's number/whitespace handling meets
  security review; a deterministic-CBOR profile MAY be added later for compactness.
- **D-3 — `id` generation.** Content-addressed:
  `id = "na1:" + base32(SHA-256(JCS(fields \ {id, signature})))`. The signature
  then covers `fields \ {signature}` (i.e. including `id`). *Rationale:* resolves
  the circularity (id excludes id and signature; signature includes id), gives
  globally unique, verifiable identity, and binds identity to authored content.
- **D-4 — Issuer↔key binding and discovery.** `issuer = "ik1:" +
  base32(SHA-256(public_key))`; the public key travels in `signature.public_key`.
  A verifier confirms the key hashes to `issuer` and then consults a
  context-supplied **keyring/trust policy** for authority over that issuer.
  *Rationale:* self-certifying identifiers (cf. `did:key`) avoid a mandatory PKI
  while leaving trust to deployment policy. *Residual:* PKI/DID integration and
  key-rotation policy are deployment concerns, specified by the LegitimacyContext
  RFC and deployment configuration.
- **D-5 — `constitution_reference` scheme.** `{ hash: SHA-256 multihash, version }`;
  the context supplies the constitution content, which MUST hash to `hash` and be
  in the trusted set. *Rationale:* pins exact content and version, prevents
  substitution (INV-9), and keeps resolution/trust in the context.
- **D-6 — Testimony/evidence references and "required" declaration.** References
  are content-addressed `{ hash, type }`. The **constitution** declares required
  testimony/evidence (by `type` predicate); the verifier checks that each required
  type is present and integral. *Rationale:* the requirement belongs to the
  constitution, not the NAct; the NAct stays minimal.
- **D-7 — `authority_demand` schema.** `{ constraint_identifiers[],
  boundary_identifiers[] }`, referencing the existing `ConstitutionalConstraint`
  and `ConstitutionalBoundary` vocabulary by identifier. *Rationale:* reuses the
  Sprint 3/5 model; introduces no parallel concept.
- **D-8 — `action_specification` binding.** An NAct embeds the canonical
  `ConstitutionalRequest.to_dict()` object; it MUST round-trip through
  `ConstitutionalRequest.from_dict`. *Rationale:* reuses the Sprint 3/6 model
  exactly; the NAct wraps a descriptive request with authority, time bounds, and a
  signature rather than redefining actions.
- **D-9 — Nonce/replay under a stateless verifier.** `nonce` is 16 random bytes
  (base64url); the local verifier checks structure only and consults
  context-supplied nonce facts. Consumed → *invalid*; no facts → replay condition
  *unverifiable*; uniqueness is enforced by the stateful party populating the
  context (e.g., an execution gateway). *Rationale:* preserves statelessness and
  makes the trust boundary explicit.
- **D-10 — Revocation.** The context supplies trusted revocation facts (a set of
  revoked `id`s, attested by a revocation authority whose key is trusted).
  `id ∈ set` → *revoked*; absence of facts → not revoked. *Rationale:* revocation
  is inherently external; the NAct stays immutable and the verifier stateless.
  *Residual:* deployments needing hard revocation guarantees MUST supply revocation
  facts (see Section 8).
- **D-11 — Meaning of *verified*.** Verification is transient and NOT recorded in
  the NAct; each verification yields a separate `VerificationResult` artifact
  (companion RFC). *verified* denotes only "a VerificationResult exists in some
  context." *Rationale:* upholds immutability (INV-1) and context-relativity
  (INV-6).
- **D-12 — Time and skew.** The verification time is always supplied by the
  context; the verifier MUST NOT read a local clock. Default skew tolerance is 0; a
  context provider MAY widen the window with a non-negative tolerance. *Rationale:*
  determinism (INV-6) requires time to be an explicit input.
- **D-13 — Non-expiring NActs.** `expiration_time` is strictly REQUIRED;
  non-expiring NActs are not permitted (upholds INV-8). Renewal is performed by
  issuing a new NAct. *Rationale:* unbounded authority instruments are a standing
  security risk.
- **D-14 — Multi-party signing.** Out of scope for format version `1`: exactly one
  signature (INV-3). Co-signing/counter-signing, if ever required, will be
  introduced by a new format `version` and its own RFC. *Rationale:* keep v1
  minimal and unambiguous.

---

## 10. Relationship to Companion Specifications

With the NAct's Open Questions resolved, the **NAct data structure itself is
unblocked for implementation**. However, the **Local Verifier remains suspended**
until the following companion specifications are approved:

- a **Constitution** specification (how a constitution's rules and its required
  testimony/evidence types are declared and resolved — depends on D-5, D-6, D-7);
- a **LegitimacyContext** specification (the verifier's external inputs — depends
  on D-4, D-9, D-10, D-12); and
- a **Verifier / VerificationResult** specification (the adjudication procedure and
  its outputs, including legitimacy `μ` and coherence `ξ` — depends on D-11).

These are the natural next RFCs. This document does not define them.

---

## 11. References

### 11.1 Normative

- **RFC 2119** — *Key words for use in RFCs to Indicate Requirement Levels.*
- **RFC 8032** — *Edwards-Curve Digital Signature Algorithm (EdDSA)* (D-1).
- **RFC 8785** — *JSON Canonicalization Scheme (JCS)* (D-2).
- **RFC 3339** — *Date and Time on the Internet: Timestamps* (D-2).

### 11.2 Informative

- Prior Intentics Runtime design notes: `docs/architecture.md`,
  `docs/object-model.md`, `docs/result-envelope.md`,
  `docs/evaluation-plan.md`.

---

## Appendix A. Field Summary

| Field | Type (encoding) | Obligation | Present from state |
|---|---|---|---|
| `id` | `na1:<base32 sha-256>` | REQUIRED | Compiled |
| `version` | string (`"1"`) | REQUIRED | Proposed |
| `issuer` | `ik1:<base32 sha-256(pubkey)>` | REQUIRED | Proposed |
| `constitution_reference` | `{hash, version}` | REQUIRED | Proposed |
| `testimony_reference` | array of `{hash, type}` | OPTIONAL¹ | Proposed |
| `evidence_reference` | array of `{hash, type}` | OPTIONAL¹ | Proposed |
| `authority_demand` | `{constraint_identifiers[], boundary_identifiers[]}` | REQUIRED | Proposed |
| `action_specification` | `ConstitutionalRequest.to_dict()` | REQUIRED | Proposed |
| `nonce` | base64url(16 bytes) | REQUIRED | Compiled |
| `creation_time` | RFC 3339 UTC | REQUIRED | Compiled |
| `expiration_time` | RFC 3339 UTC | REQUIRED | Compiled |
| `signature` | `{alg, public_key, value}` | REQUIRED | Signed |
| `compiler_version` | string | REQUIRED | Compiled |

¹ OPTIONAL at the NAct schema level; individual items MAY be REQUIRED by the
referenced constitution.

---

*End of RFC-0001 v1.0 (Accepted).*
