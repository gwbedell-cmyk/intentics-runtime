# The Constitution Object Model

Sprint 64 opens the **RFC-0003 Constitution layer** with its object model: the
immutable, versioned normative framework that binds evaluation meaning to a shared
identifier vocabulary. It is the constitution a package (RFC-0008) bundles the
materials of, and the framework an NAct (RFC-0001) demands authority under.

This sprint delivers **structure only** (RFC-0003 §3, the abstract syntax). The
**evaluation semantics** (RFC-0003 §4 — how a constitution draws a three-valued verdict
on a demand) belong to a later layer; the **Local Verifier remains suspended** until the
Verifier / VerificationResult RFC is accepted.

## What it is

Exposed through the public Runtime API (`intentics.runtime`):

| Symbol | Role |
|---|---|
| `Constitution` | the versioned framework: identity + constraints + boundaries + requirements + metadata |
| `ConstitutionConstraint` | a positive requirement ("must hold"): identifier, description, opaque rule, weight |
| `ConstitutionBoundary` | a limit on the scope of authority ("may not exceed"): identifier, description, opaque rule, weight |
| `ConstitutionRequirement` | a required testimony/evidence type: evidence_type, weight |

```python
constitution = Constitution(
    identifier="const:onboarding",
    version="1.0.0",
    constraints=(ConstitutionConstraint(identifier="c:quorum", rule="votes >= 3"),),
    boundaries=(ConstitutionBoundary(identifier="b:budget", rule="spend <= cap"),),
    requirements=(ConstitutionRequirement(evidence_type="evidence:kyc"),),
    metadata={"author": "gov"},
)
constitution.identity  # ("const:onboarding", "1.0.0") — matched exactly, never substituted
```

## Structure (RFC-0003 §3)

- **Identity** — `identifier` + `version`, matched **exactly** (VS-1/VS-3): a verifier
  evaluates the exact referenced version and never silently substitutes a newer one. The
  `.identity` property returns the `(identifier, version)` pair. This model records the
  identity descriptively; it resolves, canonicalizes, and content-addresses nothing.
- **Constraints** — positive requirements a demand must satisfy (referenced by an NAct's
  `authority_demand.constraint_identifiers`). Outcome vocabulary under a future
  evaluator: *satisfied* / *violated* / *indeterminate*.
- **Boundaries** — limits on the scope of authority a demand may claim (referenced by
  `authority_demand.boundary_identifiers`). Outcome vocabulary: *within* / *exceeded* /
  *indeterminate*. A boundary is a construct **distinct** from a constraint (OQ-8) and
  groups no constraints — unlike the legacy descriptive `ConstitutionalBoundary`, which is
  a constraint grouping.
- **Requirements** — declared obligations that a testimony/evidence type be present and
  integrity-valid for a demand to be granted (RFC-0001 D-6). Outcome vocabulary: *met* /
  *unmet* / *indeterminate*.
- **Metadata** — optional non-normative annotations; MUST NOT affect a verdict (§3.5).

## The rule is opaque (OQ-1)

Each constraint and boundary carries a `rule` — the evaluable predicate — expressed in
the constitutional language's **concrete syntax**, which RFC-0003 deliberately defers
(OQ-1, "the single largest deferred decision"). This model carries that rule **verbatim
as an opaque non-empty string**: it is never parsed, compiled, validated for grammar, or
evaluated here. Preserving the rule text without interpreting it keeps RC-1…RC-4
(totality, determinism, purity, honest indeterminacy) a property of a *future* evaluator,
not of this representation.

## Weights are scoring inputs, not verdict inputs (OQ-9)

Each constraint, boundary, and requirement MAY declare an optional non-negative `weight`
(default `1.0`). Per RFC-0003 OQ-9 (resolved by RFC-0004), weights are used **only** by a
future verifier's `μ`/`ξ` scoring and **MUST NOT** affect the three-valued constitutional
verdict, which is unweighted. This model carries the weight; it computes no score.
`bool` is rejected as a weight (it is a flag, not a number), and negative weights are
rejected.

## Represent-only; validation is a later layer

Construction validates only that individual fields are well-formed: `identifier` /
`version` / `rule` / `evidence_type` are present non-empty strings, component collections
hold well-typed objects, and each `weight` is a non-negative real number. It enforces
**no identifier uniqueness** (RFC-0003 INV-6) and performs no other structural validation
— that is a later constitution-validation component's job, so **duplicate identifiers are
carried, not rejected**, exactly as the RFC-0008 constitution-package object model defers
duplicate-identifier detection to its validator.

## What it is not

A Constitution is representation only (RFC-0003 §2.4, §7, INV-7). It is **not** the
verifier, **not** the NAct or LegitimacyContext, **not** an executable program, **not** a
source of facts, and **not** a verdict or a score. It evaluates nothing, reads no
evaluation input, observes and resolves nothing, renders no determination or score, holds
no state, performs no I/O or clock read, and makes no decision. It defines the conditions
of legitimate authority; a *future* verifier applies them.

## Deferred to later, separately-reviewed work

- the **concrete rule language** (OQ-1) and the **evaluation semantics** (§4);
- the constitution's **content-addressed canonical form** (OQ-7);
- **identifier-uniqueness and structural validation** (INV-6);
- the **verifier's** determinations and `μ`/`ξ` scores (RFC-0004).
