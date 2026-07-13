"""Example: verifying authority to approve a (synthetic) invoice payment.

This is the Runtime's flagship operation end to end: an :class:`NAct` — a signed
instrument that *demands* authority, never *grants* it — is checked against a
:class:`LegitimacyContext` by :class:`DirectVerifier`, which renders exactly one
RFC-0001 §5 determination (``valid`` / ``invalid`` / ``tampered`` / ``expired`` /
``revoked`` / ``unverifiable``) and, for ``valid`` / ``invalid`` only, exact-rational
legitimacy (μ) and coherence (ξ) scores.

Everything here is **synthetic**: the vendor, invoice, approver, keys, and signature
are non-functional placeholders. The Runtime performs **no cryptography of its own** —
signature verification is a caller-injected callable. In production that callable
delegates to a real key store / crypto provider; here two tiny stubs stand in for a
genuine and a failing signature so the example can show both a legitimate approval and
a tampered one. The example imports **only** from ``intentics.runtime`` and contains no
constitutional logic of its own; it is a pure *consumer* of the public API.
"""

from __future__ import annotations

from intentics.runtime import (
    Constitution,
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalRequest,
    ConstitutionConstraint,
    ConstitutionContentAddresser,
    DirectVerifier,
    IssuerKeyIdentifierDeriver,
    IssuerTrustRecord,
    IssuerTrustStatus,
    LegitimacyContext,
    NAct,
    NActAuthorityDemand,
    NActConstitutionReference,
    NActIdentifierDeriver,
    NActSignature,
    NonceLedger,
    SignatureVerificationOutcome,
    VerificationInput,
)

# --- synthetic, non-functional material --------------------------------------------
# base64url("pubkey"); a placeholder, not a real key. The Runtime never interprets it —
# the injected verifier callable does.
_PUBLIC_KEY = "cHVia2V5"
_ISSUER = IssuerKeyIdentifierDeriver().derive(_PUBLIC_KEY)
_ALG = "Ed25519"
_VERSION = "1"
_COMPILER = "compiler/1"
_NONCE = "AAECAwQFBgcICQoLDA0ODw"  # single-use, unconsumed in the ledger below
_VERIFY_TIME = "2026-07-12T00:00:00Z"

# A CRL rule that holds for any well-formed act (its derived identity is always
# present). It stands in for a real invoice-policy predicate; the synthetic
# projection exposes only NAct fields, so the illustrative constraint checks that
# the approval act has an identity.
_APPROVAL_RULE = (
    '{"crl_version": "1", "rule_id": "invoice-approval", "rule_version": "1", '
    '"expression": {"op": "exists", "field": "nact.id"}}'
)


class _AcceptingVerifier:
    """A stub signature verifier that reports a genuine signature (``VALID``).

    Implements the ``SignatureVerifier`` protocol exactly. A production
    implementation would verify ``signature`` over ``preimage`` with a real
    ``algorithm`` and ``public_key``; this stub simply accepts.
    """

    def __call__(
        self,
        *,
        algorithm: str,
        public_key: str,
        preimage: bytes,
        signature: str,
    ) -> SignatureVerificationOutcome:
        return SignatureVerificationOutcome.VALID


class _RejectingVerifier:
    """A stub signature verifier that reports a cryptographically invalid signature."""

    def __call__(
        self,
        *,
        algorithm: str,
        public_key: str,
        preimage: bytes,
        signature: str,
    ) -> SignatureVerificationOutcome:
        return SignatureVerificationOutcome.INVALID


def _invoice_request() -> ConstitutionalRequest:
    """The operation whose legitimacy is in question: approve an invoice payment."""
    return ConstitutionalRequest(
        identifier="invoice:INV-2026-0042",
        actor=ConstitutionalActor(identifier="approver:alice"),
        action=ConstitutionalAction(identifier="approve-invoice-payment"),
        context=ConstitutionalContext(identifier="vendor:synthetic-vendor-co"),
    )


def _invoice_constitution() -> Constitution:
    """The normative framework governing invoice-payment approval."""
    return Constitution(
        identifier="urn:constitution:invoice-approval",
        version="1",
        constraints=(
            ConstitutionConstraint(
                identifier="constraint:approval-act-well-formed",
                description="the approval instrument must carry a derivable identity",
                rule=_APPROVAL_RULE,
            ),
        ),
        boundaries=(),
        requirements=(),
    )


def _signed_nact(constitution: Constitution, *, signature_value: str) -> NAct:
    """Assemble the signed n[act] demanding authority to approve the invoice."""
    address = ConstitutionContentAddresser().address(constitution).address

    def _build(identifier: str) -> NAct:
        return NAct(
            id=identifier,
            version=_VERSION,
            issuer=_ISSUER,
            constitution_reference=NActConstitutionReference(
                hash=address, version=constitution.version
            ),
            authority_demand=NActAuthorityDemand(
                constraint_identifiers=("constraint:approval-act-well-formed",),
            ),
            action_specification=_invoice_request(),
            nonce=_NONCE,
            creation_time="2026-07-11T00:00:00Z",
            expiration_time="2026-07-13T00:00:00Z",
            signature=NActSignature(
                alg=_ALG, public_key=_PUBLIC_KEY, value=signature_value
            ),
            compiler_version=_COMPILER,
        )

    # The id excludes itself from its own preimage: build a provisional act, derive
    # the true content-addressed id from it, then rebuild with that id.
    provisional = _build("na1:aaql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq")
    return _build(NActIdentifierDeriver().derive(provisional))


def _context(constitution: Constitution) -> LegitimacyContext:
    """The observed constitutional reality at one verification time."""
    address = ConstitutionContentAddresser().address(constitution).address
    return LegitimacyContext(
        identifier="ctx:invoice-approval",
        verification_time=_VERIFY_TIME,
        trusted_constitutions={address: constitution.to_dict()},
        issuer_keyring={
            _ISSUER: IssuerTrustRecord(
                status=IssuerTrustStatus.TRUSTED, authorized_keys=[_PUBLIC_KEY]
            )
        },
        nonce_ledger=NonceLedger(scope="global", consumed=()),
    )


def main() -> None:
    constitution = _invoice_constitution()
    context = _context(constitution)

    # The Runtime hard-codes no cryptography or trust policy: the recognized signature
    # algorithms, NAct versions, and compiler versions are injected, and signature
    # verification is a supplied callable.
    accepting = DirectVerifier(
        verify_signature=_AcceptingVerifier(),
        recognized_algs=frozenset({_ALG}),
        recognized_versions=frozenset({_VERSION}),
        recognized_compiler_versions=frozenset({_COMPILER}),
    )

    # 1) A legitimately signed approval — expected determination: valid, with μ = ξ = 1.
    legitimate = accepting.verify(
        VerificationInput(
            nact=_signed_nact(constitution, signature_value="c2ln"),
            legitimacy_context=context,
        )
    )
    print("legitimate approval:")
    print("  determination:", legitimate.determination.value)
    print("  valid:", legitimate.valid)
    if legitimate.legitimacy_score is not None:
        score = legitimate.legitimacy_score
        print(f"  legitimacy (mu): {score.num}/{score.den}")
    if legitimate.coherence_score is not None:
        score = legitimate.coherence_score
        print(f"  coherence (xi):  {score.num}/{score.den}")

    # 2) The same act whose signature does not verify — determination: tampered.
    #    Authenticity fails closed; the act is rejected without inventing authority.
    rejecting = DirectVerifier(
        verify_signature=_RejectingVerifier(),
        recognized_algs=frozenset({_ALG}),
        recognized_versions=frozenset({_VERSION}),
        recognized_compiler_versions=frozenset({_COMPILER}),
    )
    tampered = rejecting.verify(
        VerificationInput(
            nact=_signed_nact(constitution, signature_value="dGFtcGVyZWQ"),
            legitimacy_context=context,
        )
    )
    print("tampered approval:")
    print("  determination:", tampered.determination.value)
    print("  valid:", tampered.valid)
    print("  reasons:", [reason.code for reason in tampered.reasons])


if __name__ == "__main__":
    main()
