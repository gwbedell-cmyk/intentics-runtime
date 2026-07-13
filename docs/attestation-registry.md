# The Attestation Registry

Sprint 35 adds the **Attestation Registry**: a controlled, in-memory Runtime
collection for storing, deduplicating, retrieving, and listing `Attestation`
objects (Sprint 34). It is the attestation-layer analogue of the
`AuthorityRecordRegistry` (Sprint 26) — infrastructural storage only.

## What it is

Exposed through the public Runtime API (`intentics.runtime`) as
`AttestationRegistry` plus its error types (`AttestationRegistryError`,
`DuplicateAttestationError`, `AttestationNotFoundError`). It supports:

- `add(attestation)` — add one attestation;
- `add_all(attestations)` — add many, in iteration order;
- `get(attestation_id, attestation_version)` — retrieve by identity;
- `contains(attestation_id, attestation_version)` — existence check;
- `identities()` / `attestations()` — list identities / objects in insertion order;
- `in` (`(id, version)` tuple), iteration, and `len()`.

It preserves insertion order, rejects duplicate identities, and is append-only
(there is intentionally no removal).

## What it is not

The registry interprets nothing. It does **not** validate an attestation,
canonicalize or sign it, verify a signature, resolve `attestor_authority_reference`
or any reference, resolve attestor authority, apply trust policy, evaluate
packages, or make any decision. It holds named, immutable objects and looks them
up — nothing more.

## How it relates to Sprint 34 `Attestation`

The registry is a container for the Sprint 34 object model. It stores whole
`Attestation` objects verbatim and returns the very same instances; it reads only
their identity fields (`attestation_id`, `attestation_version`) for keying and
touches no other field's meaning. A stored attestation's `lifecycle_status`,
`claim_type`, `signature_reference`, and `attestor_authority_reference` are carried
through unchanged and uninterpreted.

## How it aligns with RFC-0009

RFC-0009 distinguishes structural validity, lifecycle status, attestor-authority
status, and trust status. The registry operates entirely below those axes: it
neither computes lifecycle status nor determines authority or trust. It is a
storage substrate the later validation/trust modules will draw from.

## Why storing attestations is not validating attestations

Adding an object to a collection asserts only that it is a well-formed
`Attestation` (the Sprint 34 constructor already guaranteed that). It makes no
claim that the attestation is *valid* against a policy, correctly *signed*, made by
an *authorized* attestor, or *trusted*. Validation is a separate, later,
separately-reviewed step; the registry deliberately performs none of it.

## Why a structurally valid attestation is not trust or authority

Structural validity means "well-formed as data." Whether the attestor is
*authorized* to make the claim (attestor-authority status) and whether the claim is
*believed* (trust status) are orthogonal determinations made elsewhere. Holding an
attestation confers neither.

## Why `signature_reference` presence is not verification

A `signature_reference` is an opaque locator (Sprint 34). The registry neither
checks nor verifies it and exposes no verification outcome; its presence on a
stored attestation says nothing about whether any signature is cryptographically
valid.

## Why `authority_revoked` claims are descriptive only

`authority_revoked` (and `authority_granted` / `authority_suspended`) is a value in
the closed `claim_type` vocabulary — a *descriptive claim about* an authority.
Storing such an attestation records the claim as data; it performs no revocation,
carries no authority status, and leaves any referenced authority untouched.

## Attestation identity policy

Identity is the **pair** `(attestation_id, attestation_version)`. Sprint 34 made
`attestation_version` a first-class, required, structurally-validated field, with a
newer version *superseding* an older one — so versions are meant to coexist and be
distinguishable, with version *selection* left to a later layer. Keying by
`attestation_id` alone would force a supersession/eviction decision (only one
version could be held), which is interpretation — out of scope. Keying by the pair
is the smallest-assumption policy consistent with the Sprint 34 model: the registry
stores exactly the revisions it is given, rejects only true identity duplicates
(`DuplicateAttestationError`), and selects nothing. Adding a second attestation
with an already-present `(attestation_id, attestation_version)` is a duplicate;
adding a *different* version of the same `attestation_id` is not.

## How future attestation validation/trust modules may consume the registry

Later modules will read `Attestation` objects *from* the registry as a closed
source and add — as separate, reviewed steps — attestation validation, signature
verification, attestor-authority resolution (via `attestor_authority_reference`,
reusing the Sprint 25–33 authority layer), lifecycle-status derivation, and trust
evaluation (RFC-0010). The registry gives those layers controlled, deduplicated
storage without itself performing any of their work.
