"""Tests for the RFC-0004 Direct Verifier (Sprint 74c-2).

``DirectVerifier`` renders exactly one of the six RFC-0001 §5 determinations by the
fail-closed D1-D7 procedure (RFC-0004 §4.1), with exact-rational ``mu``/``xi`` scores
reported only for *valid*/*invalid* (§6.3). Signature verification is a
constructor-injected callable; recognized algorithms, NAct versions, and compiler
versions are three separate injected immutable sets. These tests pin every determination
path, the injected-callable contract, the recognized-set semantics, exact scoring,
the demand-resolution rulings, and the fail-closed guarantee that no malformed,
unsupported, ambiguous, provider-error, or unknown-reference path returns *valid*.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import intentics.runtime._internal.direct_verifier as module
from intentics.runtime import (
    Constitution,
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalRequest,
    ConstitutionBoundary,
    ConstitutionConstraint,
    ConstitutionContentAddresser,
    ConstitutionRequirement,
    ConstitutionWeight,
    DirectVerificationError,
    DirectVerifier,
    EpistemicArtifactContentAddresser,
    IssuerKeyIdentifierDeriver,
    IssuerTrustRecord,
    IssuerTrustStatus,
    LegitimacyContext,
    NAct,
    NActAuthorityDemand,
    NActConstitutionReference,
    NActIdentifierDeriver,
    NActReference,
    NActSignature,
    NonceLedger,
    RevocationFacts,
    SignatureVerificationOutcome,
    VerificationDetermination,
    VerificationInput,
)

# --- fixed material -----------------------------------------------------------------

_PUBLIC_KEY = "cHVia2V5"  # base64url("pubkey")
_ISSUER = IssuerKeyIdentifierDeriver().derive(_PUBLIC_KEY)
_TIME = "2026-07-12T00:00:00Z"
_NONCE = "AAECAwQFBgcICQoLDA0ODw"
_VERSION = "1"
_COMPILER = "compiler/1"
_ALG = "Ed25519"

_ID_DERIVER = NActIdentifierDeriver()
_CONSTITUTION_ADDRESSER = ConstitutionContentAddresser()
_ARTIFACT_ADDRESSER = EpistemicArtifactContentAddresser()


def _valid(**_: object) -> SignatureVerificationOutcome:
    return SignatureVerificationOutcome.VALID


def _rule(expression: dict[str, object]) -> str:
    return json.dumps(
        {
            "crl_version": "1",
            "rule_id": "r-1",
            "rule_version": "1",
            "expression": expression,
        }
    )


# A rule that is TRUE for any well-formed NAct (the id is always present in projection).
_SATISFIED = _rule({"op": "exists", "field": "nact.id"})
# A rule that is FALSE: the version is "1", never "impossible".
_VIOLATED = _rule(
    {
        "op": "equals",
        "field": "nact.version",
        "value": {"type": "string", "literal": "x"},
    }
)


def _request() -> ConstitutionalRequest:
    return ConstitutionalRequest(
        identifier="req-1",
        actor=ConstitutionalActor(identifier="alice"),
        action=ConstitutionalAction(identifier="open-account"),
        context=ConstitutionalContext(identifier="ctx"),
    )


def _constitution(**over: object) -> Constitution:
    kwargs: dict[str, Any] = {
        "identifier": "urn:c:1",
        "version": "1",
        "constraints": (),
        "boundaries": (),
        "requirements": (),
    }
    kwargs.update(over)
    return Constitution(**kwargs)


def _address(constitution: Constitution) -> str:
    return _CONSTITUTION_ADDRESSER.address(constitution).address


def _nact(constitution: Constitution, **over: object) -> NAct:
    address = _address(constitution)
    base: dict[str, Any] = {
        "id": "na1:aaql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq",
        "version": _VERSION,
        "issuer": _ISSUER,
        "constitution_reference": NActConstitutionReference(
            hash=address, version=constitution.version
        ),
        "authority_demand": NActAuthorityDemand(),
        "action_specification": _request(),
        "nonce": _NONCE,
        "creation_time": "2026-07-11T00:00:00Z",
        "expiration_time": "2026-07-13T00:00:00Z",
        "signature": NActSignature(alg=_ALG, public_key=_PUBLIC_KEY, value="c2ln"),
        "compiler_version": _COMPILER,
    }
    base.update(over)
    provisional = NAct(**base)
    # The id excludes itself from its preimage, so derive the true id then rebuild.
    base["id"] = _ID_DERIVER.derive(provisional)
    return NAct(**base)


def _context(constitution: Constitution, **over: object) -> LegitimacyContext:
    address = _address(constitution)
    kwargs: dict[str, Any] = {
        "identifier": "ctx-1",
        "verification_time": _TIME,
        "trusted_constitutions": {address: constitution.to_dict()},
        "issuer_keyring": {
            _ISSUER: IssuerTrustRecord(
                status=IssuerTrustStatus.TRUSTED, authorized_keys=[_PUBLIC_KEY]
            )
        },
        "nonce_ledger": NonceLedger(scope="global", consumed=()),
    }
    kwargs.update(over)
    return LegitimacyContext(**kwargs)


def _input(
    constitution: Constitution,
    *,
    nact_over: dict[str, Any] | None = None,
    **context_over: object,
) -> VerificationInput:
    nact = _nact(constitution, **(nact_over or {}))
    context = _context(constitution, **context_over)
    return VerificationInput(nact=nact, legitimacy_context=context)


def _verifier(
    *,
    algs: frozenset[str] | None = None,
    versions: frozenset[str] | None = None,
    compilers: frozenset[str] | None = None,
    verify_signature: object = _valid,
) -> DirectVerifier:
    return DirectVerifier(
        verify_signature=verify_signature,  # type: ignore[arg-type]
        recognized_algs=algs if algs is not None else frozenset({_ALG}),
        recognized_versions=versions if versions is not None else frozenset({_VERSION}),
        recognized_compiler_versions=(
            compilers if compilers is not None else frozenset({_COMPILER})
        ),
    )


def _verify(constitution: Constitution | None = None, **kw: object) -> Any:
    constitution = constitution if constitution is not None else _constitution()
    verifier = _verifier()
    return verifier.verify(_input(constitution, **kw))  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# D7 - the valid path
# ---------------------------------------------------------------------------


def test_valid_vacuous_demand() -> None:
    result = _verify()
    assert result.determination is VerificationDetermination.VALID
    assert result.valid is True
    assert result.legitimacy_score is not None
    assert (result.legitimacy_score.num, result.legitimacy_score.den) == (1, 1)
    assert (result.coherence_score.num, result.coherence_score.den) == (1, 1)
    assert result.reasons == ()
    assert result.timestamp == _TIME
    assert result.nact_id == _input(_constitution()).nact.id
    assert result.context_identifier == "ctx-1"
    assert result.constitution is not None


def test_valid_with_satisfied_constraint_and_met_requirement() -> None:
    artifact = {"kind": "kyc"}
    addr = _ARTIFACT_ADDRESSER.address(artifact)
    constitution = _constitution(
        constraints=(ConstitutionConstraint(identifier="c1", rule=_SATISFIED),),
        requirements=(ConstitutionRequirement(evidence_type="kyc"),),
    )
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "authority_demand": NActAuthorityDemand(constraint_identifiers=["c1"]),
                "evidence_reference": [NActReference(hash=addr, type="kyc")],
            },
            resolved_evidence={addr: artifact},
        )
    )
    assert result.determination is VerificationDetermination.VALID
    assert result.legitimacy_score is not None
    assert result.coherence_score is not None
    assert (result.legitimacy_score.num, result.legitimacy_score.den) == (1, 1)
    assert (result.coherence_score.num, result.coherence_score.den) == (1, 1)


def test_verification_is_deterministic() -> None:
    a = _verify().to_dict()
    b = _verify().to_dict()
    assert a == b


# ---------------------------------------------------------------------------
# D1 - recognition (three independent injected sets)
# ---------------------------------------------------------------------------


def test_unrecognized_version() -> None:
    result = _verifier(versions=frozenset()).verify(_input(_constitution()))
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_UNRECOGNIZED_VERSION
    assert result.legitimacy_score is None


def test_unrecognized_compiler_version() -> None:
    result = _verifier(compilers=frozenset()).verify(_input(_constitution()))
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_UNRECOGNIZED_COMPILER_VERSION


def test_unrecognized_algorithm() -> None:
    result = _verifier(algs=frozenset()).verify(_input(_constitution()))
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_UNRECOGNIZED_ALGORITHM


def test_version_and_compiler_sets_do_not_cross_recognize() -> None:
    # A verifier that recognizes the compiler token as a version (and vice versa) must
    # still reject: the two namespaces are independent.
    result = _verifier(
        versions=frozenset({_COMPILER}), compilers=frozenset({_VERSION})
    ).verify(_input(_constitution()))
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_UNRECOGNIZED_VERSION


def test_recognition_uses_exact_equality_not_case_folding() -> None:
    result = _verifier(algs=frozenset({"ed25519"})).verify(_input(_constitution()))
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_UNRECOGNIZED_ALGORITHM


def test_callable_not_invoked_when_recognition_fails() -> None:
    calls: list[dict[str, object]] = []

    def spy(**kw: object) -> SignatureVerificationOutcome:
        calls.append(kw)
        return SignatureVerificationOutcome.VALID

    _verifier(versions=frozenset(), verify_signature=spy).verify(
        _input(_constitution())
    )
    assert calls == []


# ---------------------------------------------------------------------------
# D2 - authenticity
# ---------------------------------------------------------------------------


def test_invalid_signature_is_tampered() -> None:
    result = _verifier(
        verify_signature=lambda **_: SignatureVerificationOutcome.INVALID
    ).verify(_input(_constitution()))
    assert result.determination is VerificationDetermination.TAMPERED
    assert result.reasons[0].code == module.REASON_SIGNATURE_INVALID
    assert result.legitimacy_score is None


def test_provider_unsupported_is_unverifiable() -> None:
    result = _verifier(
        verify_signature=lambda **_: SignatureVerificationOutcome.UNSUPPORTED_OPERATION
    ).verify(_input(_constitution()))
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_SIGNATURE_PROVIDER_UNSUPPORTED


def test_provider_failure_is_unverifiable() -> None:
    result = _verifier(
        verify_signature=lambda **_: SignatureVerificationOutcome.VERIFICATION_FAILURE
    ).verify(_input(_constitution()))
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_SIGNATURE_PROVIDER_FAILURE


def test_provider_exception_is_caught_and_unverifiable() -> None:
    def boom(**_: object) -> SignatureVerificationOutcome:
        raise RuntimeError("crypto backend exploded")

    result = _verifier(verify_signature=boom).verify(_input(_constitution()))
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_SIGNATURE_PROVIDER_FAILURE
    assert result.valid is False


def test_provider_non_outcome_return_is_unverifiable() -> None:
    result = _verifier(verify_signature=lambda **_: "yes").verify(
        _input(_constitution())
    )
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_SIGNATURE_PROVIDER_FAILURE


def test_malformed_public_key_is_unverifiable() -> None:
    constitution = _constitution()
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "signature": NActSignature(
                    alg=_ALG, public_key="not base64url!!", value="c2ln"
                ),
                "issuer": _ISSUER,
            },
        )
    )
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_UNSUPPORTED_KEY_REPRESENTATION


def test_issuer_binding_mismatch_is_tampered() -> None:
    # A different public key whose ik1 does not equal the declared issuer.
    other_key = "b3RoZXJrZXk"  # base64url("otherkey")
    constitution = _constitution()
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "signature": NActSignature(alg=_ALG, public_key=other_key, value="c2ln")
            },
            issuer_keyring={
                _ISSUER: IssuerTrustRecord(
                    status=IssuerTrustStatus.TRUSTED, authorized_keys=[other_key]
                )
            },
        )
    )
    assert result.determination is VerificationDetermination.TAMPERED
    assert result.reasons[0].code == module.REASON_ISSUER_BINDING_MISMATCH


def test_identifier_mismatch_is_tampered() -> None:
    constitution = _constitution()
    # Build a valid NAct then corrupt the id so it no longer re-derives.
    good = _nact(constitution)
    tampered = NAct(
        **{
            **_nact_kwargs(good),
            "id": "na1:zzql4cpvvs4gbpuoz7ryohxeqmx5nfeunfhahbsifukohdc3jsyq",
        }
    )
    context = _context(constitution)
    result = _verifier().verify(
        VerificationInput(nact=tampered, legitimacy_context=context)
    )
    assert result.determination is VerificationDetermination.TAMPERED
    assert result.reasons[0].code == module.REASON_IDENTIFIER_MISMATCH


def _nact_kwargs(nact: NAct) -> dict[str, Any]:
    return {
        "id": nact.id,
        "version": nact.version,
        "issuer": nact.issuer,
        "constitution_reference": nact.constitution_reference,
        "testimony_reference": list(nact.testimony_reference),
        "evidence_reference": list(nact.evidence_reference),
        "authority_demand": nact.authority_demand,
        "action_specification": nact.action_specification,
        "nonce": nact.nonce,
        "creation_time": nact.creation_time,
        "expiration_time": nact.expiration_time,
        "signature": nact.signature,
        "compiler_version": nact.compiler_version,
    }


# ---------------------------------------------------------------------------
# D3 - verifiability of the remainder
# ---------------------------------------------------------------------------


def test_unresolved_constitution_is_unverifiable() -> None:
    constitution = _constitution()
    result = _verifier().verify(
        _input(constitution, trusted_constitutions={})  # nothing to resolve against
    )
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_CONSTITUTION_UNRESOLVED
    assert result.constitution is None


def test_unrecognized_issuer_is_unverifiable() -> None:
    constitution = _constitution()
    result = _verifier().verify(_input(constitution, issuer_keyring={}))
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_ISSUER_NOT_RECOGNIZED
    assert result.constitution is not None  # resolved before issuer recognition


def test_absent_nonce_ledger_is_unverifiable() -> None:
    constitution = _constitution()
    result = _verifier().verify(_input(constitution, nonce_ledger=None))
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_NONCE_LEDGER_ABSENT


def test_indeterminate_verdict_is_unverifiable() -> None:
    # A structurally malformed requirement type token cannot be decided (RFC-0012):
    # the requirement is indeterminate, so the constitutional verdict is indeterminate.
    constitution = _constitution(
        requirements=(ConstitutionRequirement(evidence_type="bad token"),)
    )
    result = _verifier().verify(_input(constitution))
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_VERDICT_INDETERMINATE


def test_ambiguous_demand_identifier_is_unverifiable() -> None:
    # The constitution declares the same constraint identifier twice (duplicates are not
    # rejected at construction), so a demanded reference resolves ambiguously.
    constitution = _constitution(
        constraints=(
            ConstitutionConstraint(identifier="c1", rule=_SATISFIED),
            ConstitutionConstraint(identifier="c1", rule=_VIOLATED),
        )
    )
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "authority_demand": NActAuthorityDemand(constraint_identifiers=["c1"])
            },
        )
    )
    assert result.determination is VerificationDetermination.UNVERIFIABLE
    assert result.reasons[0].code == module.REASON_AMBIGUOUS_DEMAND_CONSTRAINT


# ---------------------------------------------------------------------------
# Gap-2 ruling: unknown demand reference is a determinate INVALID
# ---------------------------------------------------------------------------


def test_unknown_demand_constraint_is_invalid_not_unverifiable() -> None:
    constitution = _constitution()  # declares no constraints
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "authority_demand": NActAuthorityDemand(
                    constraint_identifiers=["ghost"]
                )
            },
        )
    )
    assert result.determination is VerificationDetermination.INVALID
    codes = {r.code for r in result.reasons}
    assert module.REASON_UNKNOWN_DEMAND_CONSTRAINT in codes
    # Scores are reported (not withheld): the unknown ref stays in the mu denominator.
    assert result.legitimacy_score is not None
    assert result.coherence_score is not None
    assert (result.legitimacy_score.num, result.legitimacy_score.den) == (0, 1)
    assert (result.coherence_score.num, result.coherence_score.den) == (1, 1)


def test_unknown_demand_boundary_is_invalid() -> None:
    constitution = _constitution()
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "authority_demand": NActAuthorityDemand(boundary_identifiers=["ghost"])
            },
        )
    )
    assert result.determination is VerificationDetermination.INVALID
    assert module.REASON_UNKNOWN_DEMAND_BOUNDARY in {r.code for r in result.reasons}


def test_wrong_family_identifier_is_unknown_in_its_family() -> None:
    # A demanded *constraint* whose id exists only as a *boundary* is unknown there.
    constitution = _constitution(
        boundaries=(ConstitutionBoundary(identifier="shared", rule=_SATISFIED),)
    )
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "authority_demand": NActAuthorityDemand(
                    constraint_identifiers=["shared"]
                )
            },
        )
    )
    assert result.determination is VerificationDetermination.INVALID
    assert module.REASON_UNKNOWN_DEMAND_CONSTRAINT in {r.code for r in result.reasons}


def test_unknown_reference_prevents_valid_even_when_others_pass() -> None:
    constitution = _constitution(
        constraints=(ConstitutionConstraint(identifier="c1", rule=_SATISFIED),)
    )
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "authority_demand": NActAuthorityDemand(
                    constraint_identifiers=["c1", "ghost"]
                )
            },
        )
    )
    assert result.determination is VerificationDetermination.INVALID
    # mu denominator retains both; only c1 satisfied -> 1/2.
    assert result.legitimacy_score is not None
    assert (result.legitimacy_score.num, result.legitimacy_score.den) == (1, 2)


# ---------------------------------------------------------------------------
# D4 / D5 / D6 - temporal, revocation, adjudication precedence
# ---------------------------------------------------------------------------


def test_expired_before_window() -> None:
    constitution = _constitution()
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "creation_time": "2026-08-01T00:00:00Z",
                "expiration_time": "2026-08-02T00:00:00Z",
            },
        )
    )
    assert result.determination is VerificationDetermination.EXPIRED
    assert result.reasons[0].code == module.REASON_EXPIRED
    assert result.legitimacy_score is None


def test_expired_at_expiration_is_exclusive() -> None:
    constitution = _constitution()
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "creation_time": "2026-07-10T00:00:00Z",
                "expiration_time": _TIME,  # window end is exclusive
            },
        )
    )
    assert result.determination is VerificationDetermination.EXPIRED


def test_skew_tolerance_widens_window() -> None:
    constitution = _constitution()
    # Verification time is 1 second before creation, but 2s skew rescues it.
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "creation_time": "2026-07-12T00:00:01Z",
                "expiration_time": "2026-07-13T00:00:00Z",
            },
            skew_tolerance=2.0,
        )
    )
    assert result.determination is VerificationDetermination.VALID
    assert any(w.code == module.WARNING_SKEW_TOLERANCE_APPLIED for w in result.warnings)


def test_revoked_takes_precedence_over_invalid() -> None:
    # A not-granted verdict would be invalid, but revocation is checked first (D5 < D6).
    constitution = _constitution(
        constraints=(ConstitutionConstraint(identifier="c1", rule=_VIOLATED),)
    )
    nact = _nact(
        constitution,
        authority_demand=NActAuthorityDemand(constraint_identifiers=["c1"]),
    )
    context = _context(
        constitution,
        revocation_facts=RevocationFacts(authority="rev", revoked=[nact.id]),
    )
    result = _verifier().verify(
        VerificationInput(nact=nact, legitimacy_context=context)
    )
    assert result.determination is VerificationDetermination.REVOKED
    assert result.legitimacy_score is None


def test_not_granted_constraint_is_invalid() -> None:
    constitution = _constitution(
        constraints=(ConstitutionConstraint(identifier="c1", rule=_VIOLATED),)
    )
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "authority_demand": NActAuthorityDemand(constraint_identifiers=["c1"])
            },
        )
    )
    assert result.determination is VerificationDetermination.INVALID
    assert result.legitimacy_score is not None
    assert (result.legitimacy_score.num, result.legitimacy_score.den) == (0, 1)
    assert result.reasons[0].code == module.REASON_NOT_GRANTED


def test_unmet_requirement_is_invalid_with_low_xi() -> None:
    constitution = _constitution(
        requirements=(ConstitutionRequirement(evidence_type="kyc"),)
    )
    result = _verifier().verify(_input(constitution))  # no evidence supplied
    assert result.determination is VerificationDetermination.INVALID
    assert result.legitimacy_score is not None
    assert result.coherence_score is not None
    assert (result.legitimacy_score.num, result.legitimacy_score.den) == (1, 1)
    assert (result.coherence_score.num, result.coherence_score.den) == (0, 1)


def test_legitimate_but_replayed_is_invalid_with_unit_scores() -> None:
    # A constitutionally legitimate, authentic, but replayed NAct is invalid (D6) yet
    # carries mu = xi = 1: replay is orthogonal to legitimacy (SC-3 narrowing).
    constitution = _constitution()
    result = _verifier().verify(
        _input(
            constitution,
            nonce_ledger=NonceLedger(scope="global", consumed=[_NONCE]),
        )
    )
    assert result.determination is VerificationDetermination.INVALID
    assert module.REASON_NONCE_REPLAY in {r.code for r in result.reasons}
    assert result.legitimacy_score is not None
    assert result.coherence_score is not None
    assert (result.legitimacy_score.num, result.legitimacy_score.den) == (1, 1)
    assert (result.coherence_score.num, result.coherence_score.den) == (1, 1)


def test_replay_plus_failed_legitimacy_reports_both_and_honest_scores() -> None:
    # Replay AND a violated constraint: invalid, mu < 1, and both reasons present.
    constitution = _constitution(
        constraints=(ConstitutionConstraint(identifier="c1", rule=_VIOLATED),)
    )
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "authority_demand": NActAuthorityDemand(constraint_identifiers=["c1"])
            },
            nonce_ledger=NonceLedger(scope="global", consumed=[_NONCE]),
        )
    )
    assert result.determination is VerificationDetermination.INVALID
    codes = {r.code for r in result.reasons}
    assert module.REASON_NONCE_REPLAY in codes
    assert module.REASON_NOT_GRANTED in codes
    assert result.legitimacy_score is not None
    assert (result.legitimacy_score.num, result.legitimacy_score.den) == (0, 1)


# ---------------------------------------------------------------------------
# Exact mu / xi scoring (RFC-0004 §6.4/§6.5)
# ---------------------------------------------------------------------------


def test_weighted_mu_is_exact_fraction() -> None:
    constitution = _constitution(
        constraints=(
            ConstitutionConstraint(
                identifier="c1", rule=_SATISFIED, weight=ConstitutionWeight(3)
            ),
            ConstitutionConstraint(
                identifier="c2", rule=_VIOLATED, weight=ConstitutionWeight(1)
            ),
        )
    )
    result = _verifier().verify(
        _input(
            constitution,
            nact_over={
                "authority_demand": NActAuthorityDemand(
                    constraint_identifiers=["c1", "c2"]
                )
            },
        )
    )
    assert result.determination is VerificationDetermination.INVALID
    # satisfied weight 3 of total weight 4 -> 3/4.
    assert result.legitimacy_score is not None
    assert (result.legitimacy_score.num, result.legitimacy_score.den) == (3, 4)


def test_scores_withheld_for_tampered() -> None:
    result = _verifier(
        verify_signature=lambda **_: SignatureVerificationOutcome.INVALID
    ).verify(_input(_constitution()))
    assert result.legitimacy_score is None
    assert result.coherence_score is None


# ---------------------------------------------------------------------------
# Injected callable contract
# ---------------------------------------------------------------------------


def test_callable_receives_exact_prepared_arguments() -> None:
    seen: dict[str, object] = {}

    def spy(
        *, algorithm: str, public_key: str, preimage: bytes, signature: str
    ) -> SignatureVerificationOutcome:
        seen.update(
            algorithm=algorithm,
            public_key=public_key,
            preimage=preimage,
            signature=signature,
        )
        return SignatureVerificationOutcome.VALID

    constitution = _constitution()
    nact = _nact(constitution)
    _verifier(verify_signature=spy).verify(
        VerificationInput(nact=nact, legitimacy_context=_context(constitution))
    )
    assert seen["algorithm"] == _ALG
    assert seen["public_key"] == _PUBLIC_KEY
    assert seen["signature"] == "c2ln"
    assert isinstance(seen["preimage"], bytes)
    assert b'"id":' in seen["preimage"]  # signature preimage includes the id


# ---------------------------------------------------------------------------
# Constructor and input validation (fail closed)
# ---------------------------------------------------------------------------


def test_non_callable_verify_signature_rejected() -> None:
    with pytest.raises(DirectVerificationError):
        DirectVerifier(
            verify_signature="nope",  # type: ignore[arg-type]
            recognized_algs=frozenset(),
            recognized_versions=frozenset(),
            recognized_compiler_versions=frozenset(),
        )


def test_recognized_sets_are_defensively_copied() -> None:
    algs = {_ALG}
    verifier = _verifier(algs=frozenset(algs))
    algs.clear()  # mutating the caller's set must not affect the verifier
    result = verifier.verify(_input(_constitution()))
    assert result.determination is VerificationDetermination.VALID


def test_string_recognized_set_rejected() -> None:
    with pytest.raises(DirectVerificationError):
        DirectVerifier(
            verify_signature=_valid,
            recognized_algs="Ed25519",  # a bare string is not a set of algs
            recognized_versions=frozenset(),
            recognized_compiler_versions=frozenset(),
        )


def test_non_string_set_member_rejected() -> None:
    with pytest.raises(DirectVerificationError):
        DirectVerifier(
            verify_signature=_valid,
            recognized_algs=frozenset({1}),  # type: ignore[arg-type]
            recognized_versions=frozenset(),
            recognized_compiler_versions=frozenset(),
        )


def test_wrong_verify_argument_type_raises() -> None:
    with pytest.raises(DirectVerificationError):
        _verifier().verify("not a verification input")  # type: ignore[arg-type]


def test_empty_recognized_sets_recognize_nothing() -> None:
    result = DirectVerifier(
        verify_signature=_valid,
        recognized_algs=frozenset(),
        recognized_versions=frozenset(),
        recognized_compiler_versions=frozenset(),
    ).verify(_input(_constitution()))
    assert result.determination is VerificationDetermination.UNVERIFIABLE


# ---------------------------------------------------------------------------
# Security / purity
# ---------------------------------------------------------------------------


def test_verifier_is_stateless_slots() -> None:
    with pytest.raises(AttributeError):
        _verifier().unexpected = 1  # type: ignore[attr-defined]


def test_no_determination_other_than_valid_sets_valid_true() -> None:
    results = (
        _verifier(versions=frozenset()).verify(_input(_constitution())),
        _verifier(
            verify_signature=lambda **_: SignatureVerificationOutcome.INVALID
        ).verify(_input(_constitution())),
        _verifier().verify(_input(_constitution(), issuer_keyring={})),
    )
    for result in results:
        assert result.valid is False


def test_module_has_no_clock_or_external_io() -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
    for forbidden in (
        "eval(",
        "exec(",
        "__import__",
        "importlib",
        "pickle",
        "subprocess",
        "socket",
        "urllib",
        "open(",
        "os.environ",
        "datetime.now",
        "time.time",
    ):
        assert forbidden not in source
