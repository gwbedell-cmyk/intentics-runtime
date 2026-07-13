# Authority Status Combination

Sprint 27 adds **pure RFC-0007 authority status combination**: deterministic
helpers for combining and comparing already-known `AuthorityStatus` values under
the RFC-0007 §20.3 precedence. It performs **no** authority resolution and makes
**no** decision.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as two functions,
which complement the Sprint 25 pairwise helper `dominant_authority_status`:

| Symbol | Role |
|---|---|
| `compare_authority_statuses(first, second)` | order two statuses by precedence → `int` |
| `combine_authority_statuses(statuses)` | fold a sequence into the single dominant status |

The precedence is RFC-0007 §20.3 (highest wins):

```
revoked  ►  suspended  ►  expired  ►  indeterminate  ►  active
```

- `compare_authority_statuses(a, b)` returns a **positive** int if `a` dominates
  `b`, a **negative** int if `b` dominates `a`, and `0` if they are the same
  status.
- `combine_authority_statuses(statuses)` returns the highest-precedence status in
  the sequence. Any determinate negative (`revoked`/`suspended`/`expired`)
  dominates `indeterminate`, and `indeterminate` dominates `active` — so a single
  unresolved signal prevents a positive `active` conclusion.

Together with `dominant_authority_status(first, second)` (Sprint 25), the three
cover the RFC-0007 combination operations: compare two, combine two, combine many.

## Empty-sequence behavior

**An empty sequence combines to `indeterminate`.** With no statuses to combine
there is nothing to determine authority from, so the honest result is
`indeterminate` — never a fabricated `active`. This matches the RFC-0007 §20.1
meaning of `indeterminate` ("the Runtime cannot determine authority status from
the admitted material") and the substrate's never-guess doctrine. RFC-0007 does
not specify otherwise, so this is the smallest, safest choice.

## Invalid-status behavior

**Unsupported input fails clearly.** `combine_authority_statuses` raises
`TypeError` if its argument is not a sequence (a bare string, `None`, or a single
`AuthorityStatus` is rejected) or if any element is not an `AuthorityStatus`.
`compare_authority_statuses` raises `TypeError` if either argument is not an
`AuthorityStatus`. Nothing is coerced and nothing is guessed.

## What it is not

Combining status is **not** resolving authority. These helpers:

- do **not** resolve authority against a demand, or test scope/purpose/jurisdiction
  coverage;
- do **not** select an authority version — precedence orders *statuses*, not
  records, and never picks the "latest"/"highest" version (RFC-0007 §22
  supersession is a resolver's job);
- do **not** build or evaluate delegation chains;
- do **not** look up or compute revocation, suspension, or expiry — they never
  read a validity window, revocation material, a record, a signature, or a clock;
- do **not** apply trust policy, validate attestations, or evaluate packages;
- do **not** enforce, score, escalate, or produce any allow/deny/authorize
  outcome.

They are pure: no mutation of inputs, no external calls, no registry access, no
clock access, and no `AuthorityRecord` inspection — the defining module imports no
record type, no registry, and no clock. The inputs are status *values*; the output
is one of the same status values.

## Why precedence does not select authority records or versions

Precedence answers *"given these status values, which one dominates?"* — a
question purely about the five RFC-0007 states. It does not answer *"which record
governs?"* or *"which version is current?"*. Selecting a superseding version
(RFC-0007 §22), choosing among independent grants (§28), or locating a covering
chain (§17) are **resolution** concerns that consume authority records and admitted
facts. This helper consumes neither; it never sees a record. A resolver will
*derive* per-link/per-record statuses (from windows, revocation facts, chain
validity) and then *use* this helper to fold those already-derived statuses — the
derivation is the resolver's, the folding is this helper's.

## Why active authority is not trust or authorization

A combined `active` status means only *"the dominant of these authority states is
active."* It does **not** mean the authority is **trusted** — which issuers/roots
are believed is a trust-policy determination (RFC-0007 §25, RFC-0010) — and it does
**not** mean anything is **authorized** — producing an allow/deny/authorize outcome
is a later decisioning phase (§26). These functions return an `AuthorityStatus`,
never a boolean, a trust judgment, or a decision.

## How it aligns with RFC-0007

- The precedence order is exactly RFC-0007 §20.3, reusing the Sprint 25
  `AuthorityStatus.precedence` ranks; `combine_authority_statuses` folds via the
  Sprint 25 `dominant_authority_status`, so all three helpers agree by
  construction.
- The dominance rationale is RFC-0007's: determinate negatives dominate
  `indeterminate` (a determinate "no" outranks "cannot determine"), and
  `indeterminate` dominates `active` (the authority-layer expression of the
  substrate's UNKNOWN-absorption doctrine).

## How future authority-resolution modules may consume this helper

A future resolver (RFC-0007 §8 layer 2/3; RFC-0011) will:

- compute each chain link's status from an as-of time and explicitly supplied
  revocation/suspension facts — *that derivation is the resolver's, not this
  helper's*;
- fold a chain's per-link statuses into one chain status with
  `combine_authority_statuses`, so a revoked/suspended/expired link dominates and
  an unresolved link forces `indeterminate` (RFC-0007 §17, §20.3);
- combine independent chains' statuses existentially per RFC-0007 §28, again using
  the same precedence, so ambiguity resolves to `indeterminate` and is never
  fabricated into `active`.

Sprint 27 fixes only the pure combination the later modules will call; it takes no
step toward resolution itself.
