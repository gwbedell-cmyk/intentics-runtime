# The Constitution Package Registry

Sprint 50 adds the **Constitution Package Registry**: a controlled, in-memory Runtime
collection for storing, deduplicating, retrieving, and listing `ConstitutionPackage`
objects (Sprint 49). It is the package-layer analogue of the trust policy registry
(Sprint 42), the attestation registry (Sprint 35), and the authority record registry
(Sprint 26).

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as
`ConstitutionPackageRegistry` plus three error types:
`ConstitutionPackageRegistryError` (base), `DuplicateConstitutionPackageError`, and
`ConstitutionPackageNotFoundError`.

```python
registry = ConstitutionPackageRegistry()
registry.add(package)                              # add one
registry.add_all([pkg_a, pkg_b])                   # add many
registry.get("cpkg:onboarding", "1.0.0")           # retrieve by identity
registry.contains("cpkg:onboarding", "1.0.0")      # existence check
registry.packages()                                # list all (insertion order)
registry.identities()                              # list (id, version) pairs
```

The registry is **append-only** (there is intentionally no removal), keyed by the
`(package_id, package_version)` identity pair, and supports `len()`, iteration, and
`(id, version) in registry`.

## What it is not

**Storing a package is not evaluating it.** The registry evaluates no package, evaluates
or loads no CRL rule set, resolves no reference (the `crl_rule_set_reference` or any
authority / attestation / trust-policy / signature reference), validates no authority,
resolves no authority, validates no attestation, evaluates no trust policy, verifies no
signature, canonicalizes nothing, and creates no digest / manifest / signature /
verifier. It has no network, filesystem, or clock access. It does not understand what a
package *means* — only that it is a named, immutable object to be held and looked up.

## How it relates to `ConstitutionPackage`

The registry is the **controlled collection layer** over the Sprint 49 object model. It
holds `ConstitutionPackage` objects verbatim and hands the exact stored object back on
retrieval — it neither copies nor mutates them, and adds no fields. The package's
structural validity was fixed at its construction (Sprint 49); the registry re-checks
nothing beyond the type of what it is given and the uniqueness of its identity.

## How it aligns with RFC-0008

RFC-0008 fixes the package as a portable, versioned, inspectable artifact with an
**exact** `(package_id, package_version)` identity and **no silent minor-version
substitution** (OQ-7, §10, §30). The registry honours that exactly: it keys by the full
identity pair, rejects only true identity duplicates, and selects nothing. It performs
none of the deferred package operations (evaluation, canonicalization, manifest,
signature) and resolves none of the opaque references (OQ-2, §35).

## Package identity policy

Identity is `(package_id, package_version)` — the pair the `ConstitutionPackage` exposes
as `identity`. `package_id` names a package across its revisions; `package_version`
distinguishes a specific revision. Different revisions of the same `package_id`
**coexist and are distinguishable** (keying by `package_id` alone would force an
eviction/supersession decision that is out of scope). Matching is **exact** — there is
no silent substitution.

## Ordering policy

The registry preserves **insertion order** — the order packages were added (via the
constructor or `add` / `add_all`). `packages()`, `identities()`, and iteration all
return in that deterministic order, regardless of `package_id`/`package_version` value.
This mirrors the trust policy, attestation, and authority registries.

## Duplicate package behavior

Adding a package whose `(package_id, package_version)` is already present raises
`DuplicateConstitutionPackageError` (a subclass of `ConstitutionPackageRegistryError`),
carrying the offending `package_id` and `package_version`. Adding a *different* version
of the same `package_id` is **not** a duplicate. `add_all` is sequential, not
transactional: packages preceding a duplicate have already been added when the error
raises.

## Missing lookup behavior

`get` on an absent identity raises `ConstitutionPackageNotFoundError` (also a subclass
of `ConstitutionPackageRegistryError`), carrying the requested identity. `contains`
returns `False` for an absent identity. A non-string `package_id`/`package_version`
passed to `get`/`contains` raises `TypeError`. A non-`ConstitutionPackage` passed to
`add` raises `TypeError`.

## Why storing packages is not evaluating packages

Storage and evaluation are distinct concerns (RFC-0008 §26). The registry answers *"is
this revision held, and what is it?"* — never *"do its rules pass, does its authority
resolve, is its signature valid?"* Those are separate, later steps that consume the
registry's contents.

## Why package existence is not package validity

A package's presence in the registry says only that it was added. It says nothing about
whether the package is structurally valid beyond being a `ConstitutionPackage`, and
nothing about whether its rules, authority, attestations, trust policy, or signature
hold. Existence ≠ validity.

## Why a structurally valid package is not trust, authority, or authorization

The registry stores structure; it confers nothing. A stored, structurally valid package
is **not trusted** (trust is an RFC-0010 trust-layer judgment), **not authoritative**
(authority is established only by RFC-0007 resolution + trust over the *referenced*
records; the package is authority-indeterminate by default), and **not authorized** (a
package is an input several layers removed from any allow/deny). Holding a package
produces no allow/deny/authorize/enforce/escalate outcome.

## Why references resolve nothing / rule sets are not loaded or evaluated / signatures are not verified

Every reference a package carries remains **opaque and unresolved** in the registry —
resolution introduces non-determinism, fetch-time attack surface, and dependency
confusion (RFC-0008 §35), and is deferred to a dedicated retrieval RFC (OQ-2). The
embedded `CRLRuleSet` is held as data and **never run**; a `crl_rule_set_reference` is
**never loaded**; authority/attestation references are **never resolved or validated**;
trust-policy references are **never evaluated**; signature references are **never
verified** (a signature reference is authenticity metadata, not authority, and presence
is not verification). The registry dereferences nothing.

## Why package canonicalization, digests, manifests, signatures, and verifiers are deferred

The authoritative canonical (signed) form of a package is deferred to a later
package-manifest / package-canonicalization RFC (RFC-0008 OQ-5, §29). Until that form is
fixed, digests, manifests, signatures, and verifiers over a package have no normative
bytes to bind. The registry therefore creates none of them; it stores the package as-is.

## How future package modules may consume the registry

A future **package query** will select candidate packages from a registry by explicit
fields (mirroring the trust policy / attestation / authority queries); a **package
canonicalizer / manifest / signature verifier** will fix and check the signed form out
of band; and a **package evaluator** will run a retrieved package's embedded CRL rule set
over a closed RFC-0006 input and compose the per-rule verdicts with authority (RFC-0007)
and trust (RFC-0010) — the constitutional decisioning phase. Each consumes packages the
registry holds; this sprint only provides the controlled collection.
