# RFC-0004: Verifier and VerificationResult Specification

| | |
|---|---|
| **RFC** | 0004 |
| **Title** | Verifier and VerificationResult Specification |
| **Category** | Standards Track (Normative) |
| **Status** | Accepted |
| **Version** | 1.1 |
| **Date** | 2026-07-05 |
| **Editor** | Intentics Runtime — Specification Editor |
| **Applies to** | Intentics Runtime; verification of NAct format version `1` |
| **Depends on** | RFC-0001, RFC-0002, RFC-0003 (all Accepted, v1.0) |

## Status of This Memo

This document is a **normative specification**. It defines the **Verifier** — the
pure function that adjudicates an NAct against a LegitimacyContext — and the
**VerificationResult** it produces. It is authoritative: every conforming
implementation of the Intentics Runtime MUST follow it.

This is a **design specification only**. It contains no implementation. It uses
semantic notation and tables in Sections [4](#4-the-determination-procedure) and
[6](#6-legitimacy-and-coherence) only where necessary to state a contract
precisely; that notation is not pseudocode and prescribes no implementation.

**Status:** this specification is **Accepted** as version **1.1**. Version 1.0 was
accepted with the concrete `μ`/`ξ` computation deferred; **v1.1 resolves it**
([Section 6.4](#64-concrete-computation), [Section 6.5](#65-representation-of-scores)),
defining both scores as exact structural proportions and confirming their range and
threshold ([Section 10.1](#101-resolved-in-v11) records the resolved OQ-1, OQ-2,
OQ-3, OQ-8). The change is additive: it introduces no new determination and does
not alter v1.0 determination logic. Acceptance fixes the verifier's purity
obligations, determination procedure, VerificationResult structure, and the
scores. It builds on **RFC-0001**, **RFC-0002**, and **RFC-0003** (all Accepted,
v1.0) and treats their Decisions as settled premises.

**Scope discipline (as of v1.0, updated in v1.1).** This document fully specifies
the **determination procedure** and the **VerificationResult structure**, which
are grounded in the accepted RFCs. As of v1.1 it also fixes the **concrete
computation** of `μ` and `ξ` as structural proportions with no free parameters by
default. The historical note below records why v1.0 deferred them:
no accepted definition of those functions existed, they depended on RFC-0003 OQ-9
(whether and how a constitution parameterizes scoring, now resolved as optional
scoring-only weights, [Section 6.4](#64-concrete-computation)), and inventing a
formula prematurely would have been fabrication.

## Abstract

RFC-0001 defined the NAct and required verification to be a pure function of
`(NAct, LegitimacyContext)`. RFC-0002 defined the LegitimacyContext and the
invariant that a verifier never discovers facts. RFC-0003 defined the Constitution
and its three-valued verdict on an authority demand. This document composes them:
it defines the Verifier as a pure, stateless, side-effect-free function that
applies an ordered determination procedure to yield one of six determinations
(*valid*, *invalid*, *expired*, *revoked*, *tampered*, *unverifiable*, per
RFC-0001 §5), and packages that determination — with legitimacy and coherence
scores, reasons, warnings, and provenance — into an immutable VerificationResult.
It fixes what `μ` and `ξ` mean, when they are reported, and (since v1.1) how they
are computed: exact structural proportions of the satisfied constitutional
components.

---

## 1. Introduction

### 1.1 Purpose

RFC-0001 through RFC-0003 specified the verifier's two inputs and the semantics of
the constitutional verdict, but left the verifier itself — the object that
*renders a determination* — unspecified. RFC-0001 §5 defined the six
determinations and their precedence; RFC-0002 defined the observation model that
feeds them; RFC-0003 defined the constitutional verdict that one of them depends
on. This document assembles these into a single, deterministic verification
function and its result.

### 1.2 Scope

This document specifies:

- the **Verifier** as a pure function `verify(NAct, LegitimacyContext) →
  VerificationResult`, and its purity/statelessness obligations;
- the **determination procedure** — the ordered evaluation that yields exactly one
  of the six RFC-0001 determinations;
- the **VerificationResult** structure and every field, including the requirement
  that its timestamp is the context's verification time, not a clock read;
- the **semantics and contract** of the legitimacy score `μ` and the coherence
  score `ξ`, and the conditions under which each is reported or withheld; and
- the invariants and boundaries the Verifier and VerificationResult MUST uphold.

Since v1.1, this document also specifies the **concrete computation** of `μ` and
`ξ` ([Section 6.4](#64-concrete-computation)). It does **not** specify:

- the concrete rule language a constitution is written in (RFC-0003 OQ-1, resolved
  by RFC-0005);
- execution of the action an NAct specifies (out of scope, RFC-0001 §3.1);
- transport, storage, or attestation of a VerificationResult
  ([OQ-6](#10-open-questions)).

### 1.3 Requirements Language

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**,
**SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **MAY**, and **OPTIONAL** are to be
interpreted as described in RFC 2119.

### 1.4 Terminology

- **Verifier** — the function specified here; it adjudicates one NAct against one
  LegitimacyContext and returns one VerificationResult.
- **Determination** — one of *valid*, *invalid*, *expired*, *revoked*, *tampered*,
  *unverifiable* (RFC-0001 §5).
- **Condition** — a single checkable question in the determination procedure
  (authenticity, temporal position, revocation, the constitutional verdict, etc.),
  each yielding *pass*, *fail*, or *indeterminate*.
- **VerificationResult** — the immutable object returned by the Verifier.
- **Legitimacy score (`μ`)** — a measure of how legitimate an adjudicated NAct is
  under its constitution.
- **Coherence score (`ξ`)** — a measure of the internal consistency of an
  adjudicated NAct's demand, action, and justification.

---

## 2. What the Verifier and VerificationResult Are

### 2.1 Definition

The **Verifier** is a pure, total function that takes an NAct and a
LegitimacyContext and returns a VerificationResult stating a single determination,
the reasons for it, any warnings, the scores where they apply, and the provenance
needed to reproduce the judgement. The **VerificationResult** is the immutable
record of that judgement.

### 2.2 Why They Exist

The Verifier exists to render the one thing the preceding RFCs deliberately
withheld: a **determination**. It is the point at which explicit inputs
(RFC-0001), an honest observable reality (RFC-0002), and a defined constitutional
semantics (RFC-0003) become an adjudication — one that any party can reproduce
exactly, because it is a pure function of its two inputs.

### 2.3 Purity and Statelessness

The Verifier MUST be:

- **pure** — a deterministic function of `(NAct, LegitimacyContext)` with no side
  effects (RFC-0001 INV-6);
- **stateless** — holding no state across invocations;
- **closed** — observing only what the LegitimacyContext admits; it MUST NOT read
  a clock, open a connection, consult ambient state, or otherwise discover facts
  (RFC-0002 OM-2, INV-9); and
- **side-effect-free** — it MUST NOT sign, revoke, record nonces, execute, or log
  in any way that alters state.

### 2.4 What They Are NOT

- The Verifier is **not an executor**: a *valid* result authorizes nothing to run;
  execution is out of scope (RFC-0001 §3.1). A determination is a *finding*, not a
  grant.
- The Verifier is **not a fact source**: it discovers nothing (RFC-0002 INV-9).
- A VerificationResult is **not authority, and not persistent state**: it is an
  immutable statement about one NAct, under one context, at one instant.

---

## 3. The Verification Function

The Verifier is the function

```
verify : (NAct, LegitimacyContext) → VerificationResult
```

It evaluates the conditions of [Section 4](#4-the-determination-procedure) using
only observations drawn from the LegitimacyContext per RFC-0002 §5 and the
constitutional verdict computed per RFC-0003 §4, selects one determination, and
returns the VerificationResult of [Section 5](#5-the-verificationresult). Given
identical inputs it MUST return an identical result (RFC-0001 INV-6).

---

## 4. The Determination Procedure

The Verifier assigns exactly one determination. This section defines the ordered
procedure that realizes the precedence of RFC-0001 §5.7. The precedence is by
**condition applicability**: *unverifiable* means the verifier genuinely cannot
reach a determination for the question at hand; where a determination *can* be
reached (e.g., tampering is detectable), it is returned in preference to falling
back to *unverifiable*.

### 4.1 Ordered Procedure

The Verifier MUST evaluate the following stages in order and return the first
determination that applies.

- **D1 — Checkability of authenticity.** If the signature algorithm (`alg`) is
  unrecognized, or the canonical serialization cannot be reproduced (an
  unrecognized `version` or `compiler_version`, RFC-0001 D-2), the verifier cannot
  check authenticity → **unverifiable**.
- **D2 — Authenticity.** Otherwise verify authenticity using material carried in
  the NAct itself (the embedded public key, RFC-0001 D-1): the `signature` MUST
  verify over the canonical serialization; `issuer` MUST equal
  `ik1:base32(SHA-256(public_key))`; and `id` MUST re-derive (RFC-0001 D-3). If any
  fails → **tampered**. A tampered NAct's other fields MUST NOT be evaluated
  further (RFC-0001 §5.5).
- **D3 — Verifiability of the remainder.** Otherwise, using the LegitimacyContext,
  establish that the remaining conditions *can* be decided: the constitution
  resolves and is trusted (RFC-0002 resolve-constitution); the issuer is
  recognized and authorized by the keyring; every testimony/evidence the
  constitution requires resolves and is integral; a verification time is present;
  the nonce ledger is present if replay must be decided (RFC-0002 D-9); and the
  constitutional verdict is **not** *indeterminate* (RFC-0003 §4.4). If **any** of
  these is missing, untrusted, or indeterminate → **unverifiable**.
- **D4 — Temporal.** Otherwise, if the verification time (widened by any
  `skew_tolerance`) is not within `[creation_time, expiration_time)` → **expired**
  (RFC-0001 §5.3).
- **D5 — Revocation.** Otherwise, if the context's trusted revocation facts
  include the NAct's `id` → **revoked** (RFC-0001 §5.4; absent facts mean not
  revoked, RFC-0001 D-10).
- **D6 — Constitutional and nonce adjudication.** Otherwise, if the nonce is
  reported consumed (replay, RFC-0002 D-9) **or** the constitutional verdict is
  *not-granted* (RFC-0003 §4.4) → **invalid** (RFC-0001 §5.2).
- **D7 — Valid.** Otherwise → **valid** (RFC-0001 §5.1).

### 4.2 Consistency with RFC-0001 §5.7

Stages D1–D7 realize the RFC-0001 §5.7 order (unverifiable, tampered, expired,
revoked, invalid, valid) under the applicability reading of §1.4/§5.6: D1 and D3
are the two ways the verifier "cannot reach a determination" (missing the means
to check authenticity, or missing the means to adjudicate legitimacy); D2 detects
a reachable negative determination (tampered) and therefore takes precedence over
the context-dependent *unverifiable* of D3, because a determination *can* be
reached. No determination other than D7 may be reported as authorization.

### 4.3 Reasons and Warnings

Every non-*valid* determination MUST be accompanied by **reasons**: the
identifiers of the responsible elements — the failing condition, and for an
*invalid* constitutional verdict the specific violated constraints, exceeded
boundaries, or unmet requirements carried out of RFC-0003 §4.4. Determinations
MAY also carry **warnings** for conditions that did not change the outcome but a
consumer should know (e.g., "revocation facts absent; not-revoked assumed" per
RFC-0002 D-10; "skew tolerance applied").

---

## 5. The VerificationResult

A VerificationResult is immutable (RFC-0002 encoding conventions apply: JCS JSON,
RFC 3339 UTC timestamps). Its fields:

#### 5.1 `determination`

- **Type:** one of `valid`, `invalid`, `expired`, `revoked`, `tampered`,
  `unverifiable`.
- **Obligation:** REQUIRED.
- **Semantics:** the single determination selected in
  [Section 4](#4-the-determination-procedure).

#### 5.2 `valid`

- **Type:** boolean.
- **Obligation:** REQUIRED.
- **Semantics:** `true` if and only if `determination == valid`. Provided for the
  RFC-0001 result shape; it is a strict function of `determination` and MUST NOT
  be `true` for any other determination.

#### 5.3 `legitimacy_score` (`μ`)

- **Type:** an exact rational in `[0, 1]` (represented per
  [Section 6.5](#65-representation-of-scores)), or **null**.
- **Obligation:** REQUIRED to be present (possibly null).
- **Semantics:** the legitimacy score, computed per
  [Section 6.4](#64-concrete-computation). It MUST be **null** unless
  `determination ∈ {valid, invalid}` — the only determinations in which the
  constitutional adjudication was actually performed on an authentic NAct
  ([Section 6.3](#63-when-scores-are-reported)).

#### 5.4 `coherence_score` (`ξ`)

- **Type:** an exact rational in `[0, 1]` (represented per
  [Section 6.5](#65-representation-of-scores)), or **null**.
- **Obligation:** REQUIRED to be present (possibly null).
- **Semantics:** the coherence score, computed per
  [Section 6.4](#64-concrete-computation) and withheld under the same rule as `μ`
  ([Section 6.3](#63-when-scores-are-reported)).

#### 5.5 `reasons`

- **Type:** ordered list of structured reason entries.
- **Obligation:** REQUIRED (MUST be non-empty for any non-*valid* determination;
  MAY be empty for *valid*).
- **Semantics:** the elements responsible for the determination
  ([Section 4.3](#43-reasons-and-warnings)). The reason-code taxonomy is
  [OQ-4](#10-open-questions).

#### 5.6 `warnings`

- **Type:** ordered list of structured warning entries.
- **Obligation:** OPTIONAL; default empty.
- **Semantics:** non-decisive conditions a consumer should know
  ([Section 4.3](#43-reasons-and-warnings)).

#### 5.7 `timestamp`

- **Type:** RFC 3339 timestamp, UTC.
- **Obligation:** REQUIRED.
- **Semantics:** the instant the result pertains to. It **MUST equal the
  LegitimacyContext's `verification_time`** (RFC-0002 §4.2.2). The Verifier MUST
  NOT read a clock (RFC-0002 OM-2); the result's time is an observed input, not a
  wall-clock reading. This is what keeps a VerificationResult reproducible.

#### 5.8 `verifier_version`

- **Type:** version token.
- **Obligation:** REQUIRED.
- **Semantics:** the version of this verifier specification/implementation that
  produced the result, for provenance. Scheme is [OQ-5](#10-open-questions).

#### 5.9 Provenance fields

- **`nact_id`** (REQUIRED) — the `id` of the adjudicated NAct.
- **`context_identifier`** (REQUIRED) — the LegitimacyContext `identifier`
  (RFC-0002 §4.2.1).
- **`constitution`** (REQUIRED when a constitution was resolved) — the
  `(identifier, version)` and content address of the constitution evaluated
  (RFC-0003 §3.1), so the exact rules applied are pinned.

Together these make a VerificationResult self-describing: it names the NAct, the
observed reality, and the constitution under which the determination was reached.

---

## 6. Legitimacy and Coherence

### 6.1 What They Mean

- **`μ` — legitimacy.** A measure of *how legitimate* the NAct's authority demand
  is under the referenced constitution, given the admitted observations. It
  answers "to what degree is this authorized?"
- **`ξ` — coherence.** A measure of the *internal consistency* of the NAct — how
  well its `authority_demand`, `action_specification`, and referenced
  testimony/evidence cohere with one another and with the constitution. It answers
  "to what degree does this hang together?"

The two are distinct: an NAct may be coherent yet not legitimate (a well-formed,
self-consistent demand the constitution does not grant), or legitimate on the
decisive conditions yet exhibit low coherence (a granted demand with weak or
loosely related justification). Both are reported so a consumer can distinguish
"authorized" from "consistent."

### 6.2 The Scoring Contract

Whatever their concrete definitions, both scores MUST satisfy:

- **SC-1 — Determinism and purity.** Each is a pure, deterministic function of
  `(NAct, LegitimacyContext, constitutional verdict)` (RFC-0001 INV-6; RFC-0003
  RC-2/RC-3).
- **SC-2 — Bounded range.** Each ranges over the fixed closed interval **[0, 1]**
  (confirmed in v1.1; formerly OQ-3).
- **SC-3 — Consistency with the determination.** The scores MUST be consistent
  with `determination`. The **grant threshold is `1`**: a *valid* determination
  MUST carry `μ = 1` and `ξ = 1`. An *invalid* determination MUST carry `μ < 1`
  **or** `ξ < 1` **when its invalidity arises from a failed constitutional grant**
  (a *not-granted* verdict, or another failed legitimacy component represented by
  `μ` or `ξ`). Score deficiency is **necessary for invalidity caused by failed
  constitutional grant, but not for invalidity caused solely by replay** (a
  consumed nonce, D6) **or another post-adjudication execution-validity failure
  orthogonal to `μ` and `ξ`**: such an *invalid* determination MAY carry
  `μ = ξ = 1`, because a replayed NAct can be constitutionally legitimate and
  cryptographically authentic yet invalid for execution. A score MUST NOT
  contradict the determination it accompanies. (The grant-failure case follows
  from the conjunctive grant semantics of RFC-0003 §4.4 and the concrete
  computation of [Section 6.4](#64-concrete-computation); the replay carve-out
  reflects that replay invalidity is orthogonal to the constitutional
  adjudication, resolving the D6/§6.3/SC-3 defect.)
- **SC-4 — Honest withholding.** Where the constitutional adjudication was not
  performed on an authentic NAct, the score MUST be withheld (null), never
  fabricated ([Section 6.3](#63-when-scores-are-reported)). A number implies
  knowledge; absence of knowledge MUST be represented as null, not as `0`.

### 6.3 When Scores Are Reported

`μ` and `ξ` MUST be reported (non-null) **only** when
`determination ∈ {valid, invalid}` — the determinations in which an authentic NAct
was actually adjudicated against its constitution. For *tampered* (authenticity
failed; fields untrusted), *unverifiable* (adjudication could not be performed),
*expired*, and *revoked* (short-circuited before constitutional adjudication),
both scores MUST be **null**. In particular, an *unverifiable* NAct MUST NOT
receive a score of `0`: "we could not judge" is not "illegitimate."

### 6.4 Concrete Computation

*Added in v1.1 (resolves former OQ-1, OQ-2).* Both scores are **structural**: each
is an exact proportion of the constitutional components that were satisfied,
computed with **no free parameters** by default and **no probabilistic or semantic
inference** (which §8 and CRL §20 prohibit). They are defined only when
`determination ∈ {valid, invalid}` ([Section 6.3](#63-when-scores-are-reported)),
in which case every referenced component is determinate (no *indeterminate*, else
the determination would be *unverifiable*).

**Weights.** Each constraint, boundary, and requirement has a weight `w ≥ 0`. A
constitution MAY declare weights (this resolves RFC-0003 OQ-9); absent a declared
weight, `w = 1`. Weights affect **only** the scores — never the three-valued
verdict (RFC-0003 §4.4), which is unweighted.

**Legitimacy `μ` — the authorization dimension.** Let `A` be the set of
constraints and boundaries referenced by the NAct's `authority_demand`
(RFC-0001 D-7). A constraint counts as satisfied when *satisfied*; a boundary when
*within* (RFC-0003 §4.2). Then

```
μ = ( Σ over satisfied c ∈ A of w_c ) / ( Σ over all c ∈ A of w_c )
```

with the convention that an empty `A` (or zero total weight) yields `μ = 1`
(vacuous full authorization, matching the vacuous grant of RFC-0003 §4.4).

**Coherence `ξ` — the justification dimension.** Let `R` be the constitution's
requirements applicable to the demand (RFC-0003 §3.4). A requirement counts when
*met* (its testimony/evidence type is present and integral, RFC-0003 §4.3). Then

```
ξ = ( Σ over met r ∈ R of w_r ) / ( Σ over all r ∈ R of w_r )
```

with an empty `R` (or zero total weight) yielding `ξ = 1`.

**Why this partition.** `μ` scores what the demand *claimed authority for*
(constraints and boundaries); `ξ` scores whether the demand is *justified as the
constitution requires* (testimony and evidence). They are therefore distinct and
diverge exactly as [Section 6.1](#61-what-they-mean) anticipated: an NAct *invalid*
solely because a required constraint is violated has `μ < 1` but may have `ξ = 1`
(coherent yet not authorized); one *invalid* solely because a required evidence
type is unmet has `μ = 1` but `ξ < 1` (authorized in principle, insufficiently
substantiated). When *valid*, every referenced component is satisfied and every
requirement met, so `μ = ξ = 1`.

**Scope of "coherence."** This defines the deterministically computable,
constitution-grounded core of coherence. A richer *semantic* coherence among
`authority_demand`, `action_specification`, and justification is **out of scope and
prohibited** to compute by inference (no NLP, no embeddings; §8, CRL §20); any
future structural extension (e.g., demand↔action commensurability, RFC-0001
§4.2.7) MUST remain deterministic and MUST preserve SC-1…SC-4.

### 6.5 Representation of Scores

`μ` and `ξ` are **exact rationals** in `[0, 1]`. To avoid binary-floating-point
nondeterminism (as CRL §12 forbids for values), the normative representation is a
**reduced fraction** `{ "num": N, "den": D }` with `D > 0`, `gcd(N, D) = 1`, and
`0 ≤ N ≤ D` (so `1` is `{ "num": 1, "den": 1 }` and `0` is `{ "num": 0, "den": 1 }`).
An implementation MAY additionally present a decimal projection at a declared
precision using round-half-to-even, but the exact rational is authoritative and is
what determinism (SC-1) and reproducibility are defined over.

---

## 7. Invariants

- **INV-1 — Determinism.** `verify(NAct, context)` MUST return an identical
  VerificationResult for identical inputs (RFC-0001 INV-6).
- **INV-2 — Purity and closure.** The Verifier MUST derive every fact from the
  context; it MUST NOT read a clock, perform I/O, or discover facts (RFC-0002
  OM-2, INV-9).
- **INV-3 — Single determination.** A VerificationResult MUST carry exactly one
  determination, selected by the ordered procedure of
  [Section 4](#4-the-determination-procedure).
- **INV-4 — No silent authorization.** No determination other than *valid* may be
  represented as authorization, and `valid` MUST be `true` only for the *valid*
  determination.
- **INV-5 — Honest scoring.** Scores MUST obey the withholding rule
  ([Section 6.3](#63-when-scores-are-reported)); a withheld score is null, never a
  fabricated number.
- **INV-6 — Observed time.** The result `timestamp` MUST equal the context's
  `verification_time`; the Verifier MUST NOT introduce its own time.
- **INV-7 — Immutability.** A VerificationResult MUST be immutable once produced.
- **INV-8 — Reproducible provenance.** A VerificationResult MUST identify the NAct,
  the context, and (when resolved) the constitution, so the determination can be
  reproduced.

---

## 8. Boundaries

- **No execution.** The Verifier MUST NOT perform, trigger, or schedule the action
  an NAct specifies. A *valid* result is a finding; execution is a separate
  concern (RFC-0001 §3.1).
- **No mutation or logging-as-state.** The Verifier MUST NOT sign, revoke, record
  nonces, or write state. Producing a result is not a side effect on the world.
- **No fact discovery.** The Verifier MUST NOT reach outside the context for any
  fact (RFC-0002 INV-9).
- **No constitutional authorship.** The Verifier applies a constitution; it does
  not define or amend one (RFC-0003).
- **No probabilistic determination or scoring.** The determination MUST be reached
  by the deterministic procedure of [Section 4](#4-the-determination-procedure),
  and the scores by the structural computation of
  [Section 6.4](#64-concrete-computation); no learned or sampled judgement
  participates in either. Both satisfy SC-1's determinism.

---

## 9. Security Considerations

- **Determinism is the guarantee.** Because `verify` is pure and closed, a
  determination cannot be influenced by hidden state or a manipulated clock; two
  parties with the same NAct and context reach the same result.
- **`unverifiable` is not `invalid`, and null is not zero.** The procedure and the
  scoring rules keep "cannot decide" strictly separate from "decided against."
  Conflating them — e.g., scoring an unverifiable NAct `0`, or reporting *invalid*
  when the constitution was merely unresolved — would create false assurance in
  both directions; INV-4, INV-5, and D3 forbid it.
- **A valid result is not a capability.** Consumers MUST NOT treat a *valid*
  VerificationResult as permission to execute without whatever separate
  authorization their deployment requires; the Verifier authorizes nothing
  (§2.4, §8).
- **Provenance enables audit, not trust by itself.** The provenance fields let an
  auditor re-run a verification, but the result is only as trustworthy as the
  context that produced it; context trust derives from attestation (RFC-0002
  §2.5), which is itself unresolved (RFC-0002 OQ-2).
- **Result integrity.** This document does not yet define signing/attestation of a
  VerificationResult ([OQ-6](#10-open-questions)); until it does, a result's
  integrity in transit is a deployment concern.

---

## 10. Open Questions

### 10.1 Resolved in v1.1

- **OQ-1 — Concrete legitimacy (`μ`) function.** **Resolved** ([Section 6.4](#64-concrete-computation)):
  `μ` is the weighted proportion of the demand's referenced constraints and
  boundaries that are satisfied.
- **OQ-2 — Concrete coherence (`ξ`) function.** **Resolved** ([Section 6.4](#64-concrete-computation)):
  `ξ` is the weighted proportion of the constitution's applicable requirements that
  are met; a richer semantic coherence is prohibited to infer and is out of scope.
- **OQ-3 — Score range and normalization.** **Resolved**: the closed interval is
  `[0, 1]` (SC-2) and the grant threshold is `1` (SC-3).
- **OQ-8 — Score reporting scope.** **Resolved**: scores are withheld (null) for
  *expired* and *revoked* as for *tampered* and *unverifiable*
  ([Section 6.3](#63-when-scores-are-reported)); a score is reported only when the
  constitutional adjudication was actually performed (`determination ∈
  {valid, invalid}`).

### 10.2 Open

The following remain open and do not block acceptance.

- **OQ-4 — Reason and warning taxonomy.** The structured vocabulary of reason and
  warning codes carried in a VerificationResult.
- **OQ-5 — `verifier_version` scheme.** How the verifier specification/
  implementation version is identified and compared.
- **OQ-6 — Result attestation.** Is a VerificationResult signed or attested by the
  verifier (cf. RFC-0001 D-1), and how, so a consumer can trust a result it did
  not compute itself?
- **OQ-7 — Audit granularity.** Does a VerificationResult carry the per-constraint
  and per-boundary outcomes (RFC-0003 §4) for audit, or only the aggregate
  determination, reasons, and scores?

---

## 11. Relationship to Companion Specifications

- **RFC-0001 (Accepted, v1.0)** — the NAct; supplies authenticity material and the
  six determinations and their precedence (§5) that this procedure realizes.
- **RFC-0002 (Accepted, v1.0)** — the LegitimacyContext; supplies every observed
  fact and the verification time, and imposes closure and "facts are admitted, not
  discovered."
- **RFC-0003 (Accepted, v1.0)** — the Constitution; supplies the three-valued
  verdict that D6 consumes.
- **Constitutional Rule Language RFC (anticipated)** — resolving RFC-0003 OQ-1/OQ-2
  is a prerequisite for constitutions to be concretely writable, and thus for
  end-to-end verification.

With this document, the **verifier's inputs, determination procedure, and result
structure are specified**; its **scoring functions are not**. Per repository
doctrine, **implementation remains suspended** until the outstanding scoring and
rule-language questions are resolved and the relevant RFCs accepted.

---

## 12. References

### 12.1 Normative

- **RFC-0001** — *NAct Constitutional Specification* (Accepted, v1.0).
- **RFC-0002** — *LegitimacyContext Specification* (Accepted, v1.0).
- **RFC-0003** — *Constitution Specification* (Accepted, v1.0).
- **RFC 2119** — *Key words for use in RFCs to Indicate Requirement Levels.*
- **RFC 3339** — *Date and Time on the Internet: Timestamps.*
- **RFC 8785** — *JSON Canonicalization Scheme (JCS).*

### 12.2 Informative

- Prior Intentics Runtime design notes: `docs/result-envelope.md`,
  `docs/architecture.md`.

---

## Appendix A. Determination Summary

| Stage | Condition | Determination if it applies |
|---|---|---|
| D1 | authenticity uncheckable (unknown `alg`/`version`/`compiler_version`) | unverifiable |
| D2 | signature / `issuer` / `id` fails | tampered |
| D3 | constitution, issuer, required refs, time, nonce ledger, or constitutional verdict not decidable | unverifiable |
| D4 | outside `[creation_time, expiration_time)` (± skew) | expired |
| D5 | `id` in trusted revocation set | revoked |
| D6 | nonce consumed (replay) or constitutional verdict *not-granted* | invalid |
| D7 | all conditions pass | valid |

## Appendix B. VerificationResult Field Summary

| Field | Type | Obligation | Notes |
|---|---|---|---|
| `determination` | enum (six values) | REQUIRED | selected by §4 |
| `valid` | boolean | REQUIRED | `true` iff *valid* |
| `legitimacy_score` (`μ`) | exact rational [0,1] \| null | REQUIRED | null unless *valid*/*invalid* (§6.3); weighted proportion of satisfied constraints+boundaries (§6.4) |
| `coherence_score` (`ξ`) | exact rational [0,1] \| null | REQUIRED | null unless *valid*/*invalid* (§6.3); weighted proportion of met requirements (§6.4) |
| `reasons` | list | REQUIRED | non-empty for non-*valid* |
| `warnings` | list | OPTIONAL | non-decisive notes |
| `timestamp` | RFC 3339 UTC | REQUIRED | equals context `verification_time` |
| `verifier_version` | version token | REQUIRED | provenance |
| `nact_id` | NAct `id` | REQUIRED | provenance |
| `context_identifier` | context `identifier` | REQUIRED | provenance |
| `constitution` | `(identifier, version, hash)` | REQUIRED when resolved | pins applied rules |

---

*End of RFC-0004 v1.1 (Accepted).*
