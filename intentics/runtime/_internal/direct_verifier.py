"""Private definition of the RFC-0004 Direct Verifier (Sprint 74c-2).

This module implements the RFC-0004 verification function

    verify : (NAct, LegitimacyContext) -> VerificationResult

as an explicit, fail-closed **D1-D7** determination procedure (RFC-0004 §4.1) that
orchestrates the already-built, individually-reviewed prerequisites and renders exactly
one of the six RFC-0001 §5 determinations, with exact-rational ``mu``/``xi`` scores
(RFC-0004 §6.4/§6.5) reported only when the constitutional adjudication was actually
performed on an authentic NAct (``determination in {valid, invalid}``, §6.3).

**Crypto/policy neutrality (Ruling A1).** The Runtime core embeds no cryptographic
backend and no deployment policy. Signature verification is a **constructor-injected
callable**; the recognized signature algorithms, NAct artifact versions, and compiler
versions are **three separate constructor-injected immutable sets**. The verifier reads
no clock, opens no file, and reaches outside the supplied context for nothing (RFC-0004
INV-2). Given identical inputs and identical injected-callable behavior it returns an
identical result (INV-1).

**Determination procedure (RFC-0004 §4.1).**

* **D1 - checkability of authenticity.** The NAct ``version``, ``compiler_version``, and
  signature ``alg`` are each recognized by exact string equality against their own
  injected set; an unrecognized one -> *unverifiable* (before any cryptographic work).
* **D2 - authenticity.** The signature is verified by the injected callable over the
  RFC-0001 §4.3 preimage; the ``issuer`` re-derives to ``ik1(public_key)`` and the
  ``id`` re-derives (RFC-0001 D-3). A cryptographically invalid signature or a
  re-derivation mismatch -> *tampered*; malformed key material, an unsupported provider
  operation, or a provider failure/exception -> *unverifiable* (never a successful or
  determinate-valid result).
* **D3 - verifiability of the remainder.** The constitution resolves and is trusted; the
  issuer is recognized by the keyring; a nonce ledger is present (else replay is
  unobservable); the RFC-0006 projection succeeds; and the constitutional verdict is
  determinate. Any missing/untrusted/ambiguous/indeterminate condition ->
  *unverifiable*.
* **D4 - temporal.** ``verification_time`` (widened by ``skew_tolerance``) outside
  ``[creation_time, expiration_time)`` -> *expired*.
* **D5 - revocation.** ``id`` in the trusted revocation set -> *revoked*.
* **D6 - constitutional and nonce adjudication.** A consumed nonce (replay) or a
  *not_granted* verdict -> *invalid*.
* **D7 - valid.** Otherwise -> *valid* (only after a closure audit passes).

**Reliably-determined absence vs inability to determine (CTO ruling, Gap 2).** A
structurally valid ``authority_demand`` constraint/boundary identifier that the resolved
Constitution does **not** declare is a *reliably determined* unmet demand: it stays in
the ``mu`` denominator, contributes zero, and yields *invalid* (D6). An *ambiguous*
(duplicate-declaration) reference, a component that could not be evaluated, or a
malformed structure is an *inability to determine* -> *unverifiable*.

This is a private module. Consumers must import through the public Runtime API
(``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import timedelta
from enum import Enum
from fractions import Fraction
from typing import Any, Protocol

from intentics.runtime._internal.constitution import (
    Constitution,
    ConstitutionBoundary,
    ConstitutionConstraint,
    ConstitutionWeight,
)
from intentics.runtime._internal.constitution_content_address import (
    ConstitutionContentAddress,
    ConstitutionContentAddresser,
)
from intentics.runtime._internal.constitution_predicate_evaluation import (
    ConstitutionPredicateEvaluationOutcome,
    ConstitutionPredicateEvaluator,
)
from intentics.runtime._internal.constitution_requirement_evaluation import (
    ConstitutionRequirementEvaluationInput,
    DirectConstitutionRequirementEvaluator,
)
from intentics.runtime._internal.constitution_resolution import (
    TrustedConstitutionResolver,
)
from intentics.runtime._internal.constitution_verdict import (
    ConstitutionRequirementOutcome,
    ConstitutionRequirementStatus,
    ConstitutionVerdictComposer,
    ConstitutionVerdictLabel,
)
from intentics.runtime._internal.crl import CRLResultLabel
from intentics.runtime._internal.issuer_recognition import (
    IssuerKeyringRecognizer,
    IssuerRecognitionStatus,
)
from intentics.runtime._internal.legitimacy_context import LegitimacyContext
from intentics.runtime._internal.nact import NAct, _parse_rfc3339_utc
from intentics.runtime._internal.nact_evaluation_projection import (
    NActEvaluationInputProjector,
    NActEvaluationProjectionError,
)
from intentics.runtime._internal.nact_identity import (
    IssuerKeyIdentifierDeriver,
    NActIdentifierDeriver,
    NActIdentityError,
)
from intentics.runtime._internal.nact_signature_preimage import (
    NActSignaturePreimageDeriver,
    NActSignaturePreimageError,
)
from intentics.runtime._internal.verification_input import VerificationInput
from intentics.runtime._internal.verification_result import (
    REPLAY_INVALIDITY_REASON,
    VerificationDetermination,
    VerificationReason,
    VerificationResult,
    VerificationScore,
)

# Provenance token for this verifier implementation (RFC-0004 §5.8; OQ-5 open). Stable
# and repository-owned so a result is reproducible; it is not a deployment policy value.
_VERIFIER_VERSION = "intentics-direct-verifier/1"


# --- The injected signature-verification contract (Ruling A1) -----------------------


class SignatureVerificationOutcome(Enum):
    """The typed, non-exceptional outcome an injected signature verifier returns.

    The four outcomes keep distinct failure states distinct (never a bare boolean):
    ``VALID`` and ``INVALID`` are *determinate* cryptographic results; ``UNSUPPORTED_
    OPERATION`` (the provider cannot perform this algorithm/operation) and
    ``VERIFICATION_FAILURE`` (the provider failed to complete) are *capability/failure*
    outcomes the verifier maps to *unverifiable*, never to a successful determination.
    """

    VALID = "valid"
    INVALID = "invalid"
    UNSUPPORTED_OPERATION = "unsupported_operation"
    VERIFICATION_FAILURE = "verification_failure"


class SignatureVerifier(Protocol):
    """The narrow callable contract the DirectVerifier invokes for D2 authenticity.

    The callable receives only the fully prepared verification inputs: the recognized
    ``algorithm`` identifier, the embedded ``public_key`` (opaque to the Runtime), the
    exact signature ``preimage`` bytes the Runtime authoritatively produced, and the
    ``signature`` as carried in the NAct. It MUST return a
    :class:`SignatureVerificationOutcome` and MUST NOT canonicalize the NAct, construct
    the preimage, resolve issuer keys, select algorithms, decide recognition, determine
    legitimacy, or mutate any input. Any exception it raises is caught at the verifier
    boundary and converted to *unverifiable* - it never escapes as a successful result.
    """

    def __call__(
        self,
        *,
        algorithm: str,
        public_key: str,
        preimage: bytes,
        signature: str,
    ) -> SignatureVerificationOutcome: ...


# --- Reason taxonomy (RFC-0004 §4.3 / OQ-4; narrowly scoped, stable) ----------------
#
# A wrong-typed ``verify`` argument raises ``DirectVerificationError`` (a caller error),
# and a ``VerificationInput`` is malformation-free by construction (Sprint 72), so there
# is no "malformed verification input" *determination* reason - that case never yields a
# result. An unforeseen internal failure maps to ``REASON_INTERNAL``.

REASON_UNRECOGNIZED_VERSION = "unrecognized_artifact_version"
REASON_UNRECOGNIZED_COMPILER_VERSION = "unrecognized_compiler_version"
REASON_UNRECOGNIZED_ALGORITHM = "unrecognized_signature_algorithm"
REASON_UNSUPPORTED_KEY_REPRESENTATION = "unsupported_key_representation"
REASON_PREIMAGE_FAILURE = "preimage_construction_failure"
REASON_SIGNATURE_INVALID = "signature_invalid"
REASON_SIGNATURE_PROVIDER_UNSUPPORTED = "signature_provider_unsupported"
REASON_SIGNATURE_PROVIDER_FAILURE = "signature_provider_failure"
REASON_ISSUER_BINDING_MISMATCH = "issuer_binding_mismatch"
REASON_IDENTIFIER_MISMATCH = "identifier_mismatch"
REASON_CONSTITUTION_UNRESOLVED = "constitution_unresolved"
REASON_ISSUER_NOT_RECOGNIZED = "issuer_not_recognized"
REASON_NONCE_LEDGER_ABSENT = "nonce_ledger_absent"
REASON_PROJECTION_FAILURE = "projection_failure"
REASON_COMPONENT_EVALUATION_FAILURE = "component_evaluation_failure"
REASON_AMBIGUOUS_DEMAND_CONSTRAINT = "ambiguous_demand_constraint_identifier"
REASON_AMBIGUOUS_DEMAND_BOUNDARY = "ambiguous_demand_boundary_identifier"
REASON_UNKNOWN_DEMAND_CONSTRAINT = "unknown_demand_constraint_identifier"
REASON_UNKNOWN_DEMAND_BOUNDARY = "unknown_demand_boundary_identifier"
REASON_VERDICT_INDETERMINATE = "constitutional_verdict_indeterminate"
REASON_EXPIRED = "outside_validity_window"
REASON_REVOKED = "revoked"
REASON_NONCE_REPLAY = REPLAY_INVALIDITY_REASON
REASON_NOT_GRANTED = "authority_demand_not_granted"
REASON_SCORE_COMPUTATION_FAILURE = "score_computation_failure"
REASON_CLOSURE_AUDIT_FAILURE = "closure_audit_failure"
REASON_INTERNAL = "internal_verification_failure"

# Non-decisive warnings (RFC-0004 §4.3).
WARNING_REVOCATION_FACTS_ABSENT = "revocation_facts_absent"
WARNING_SKEW_TOLERANCE_APPLIED = "skew_tolerance_applied"


class DirectVerificationError(Exception):
    """Raised for a caller programming error in constructing or invoking the verifier.

    This covers a wrong-typed constructor dependency or a ``verify`` argument that is
    not a :class:`VerificationInput`. It is **not** a determination: a determination is
    always reported as a :class:`VerificationResult`. Fail-closed input validation,
    never a leak.
    """


_DEFAULT_WEIGHT = ConstitutionWeight(1)


@dataclass(frozen=True, slots=True)
class _DemandEvaluation:
    """Internal carrier for the demand-referenced constraint/boundary evaluation."""

    constraint_outcomes: tuple[ConstitutionPredicateEvaluationOutcome, ...]
    boundary_outcomes: tuple[ConstitutionPredicateEvaluationOutcome, ...]
    # (weight, satisfied) per demanded constraint+boundary, including unknown ids.
    mu_components: tuple[tuple[ConstitutionWeight, bool], ...]
    unknown: tuple[tuple[str, str], ...]  # (reason_code, identifier)
    blocking_reason: str | None = (
        None  # ambiguity / unevaluable component -> unverifiable
    )
    blocking_detail: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class _Outcome:
    """Internal carrier of a rendered determination before result assembly."""

    determination: VerificationDetermination
    reasons: tuple[VerificationReason, ...] = ()
    warnings: tuple[VerificationReason, ...] = ()
    legitimacy_score: VerificationScore | None = None
    coherence_score: VerificationScore | None = None
    constitution: ConstitutionContentAddress | None = None


class DirectVerifier:
    """The RFC-0004 Direct Verifier: ``verify(VerificationInput)-> VerificationResult``.

    Constructed with a signature-verification callable and three immutable recognized
    sets (algorithms, NAct versions, compiler versions), all defensively copied. It
    orchestrates the D1-D7 procedure over the injected primitives and the existing
    resolution/projection/predicate/requirement/verdict components; it embeds no crypto
    backend, hard-codes no algorithm or version, reads no clock, and performs no I/O.
    """

    __slots__ = (
        "_addresser",
        "_id_deriver",
        "_issuer_deriver",
        "_issuer_recognizer",
        "_predicate_evaluator",
        "_preimage_deriver",
        "_projector",
        "_recognized_algs",
        "_recognized_compiler_versions",
        "_recognized_versions",
        "_requirement_evaluator",
        "_resolver",
        "_verdict_composer",
        "_verify_signature",
    )

    def __init__(
        self,
        verify_signature: SignatureVerifier,
        recognized_algs: Iterable[str],
        recognized_versions: Iterable[str],
        recognized_compiler_versions: Iterable[str],
    ) -> None:
        if not callable(verify_signature):
            raise DirectVerificationError("verify_signature must be callable")
        self._verify_signature = verify_signature
        self._recognized_algs = _frozen_str_set(recognized_algs, "recognized_algs")
        self._recognized_versions = _frozen_str_set(
            recognized_versions, "recognized_versions"
        )
        self._recognized_compiler_versions = _frozen_str_set(
            recognized_compiler_versions, "recognized_compiler_versions"
        )
        # All collaborators are stateless pure function objects; shared instances keep
        # verification pure and allocation-free per call.
        addresser = ConstitutionContentAddresser()
        self._addresser = addresser
        self._resolver = TrustedConstitutionResolver(addresser)
        self._projector = NActEvaluationInputProjector()
        self._predicate_evaluator = ConstitutionPredicateEvaluator()
        self._requirement_evaluator = DirectConstitutionRequirementEvaluator()
        self._verdict_composer = ConstitutionVerdictComposer()
        self._preimage_deriver = NActSignaturePreimageDeriver()
        self._id_deriver = NActIdentifierDeriver()
        self._issuer_deriver = IssuerKeyIdentifierDeriver()
        self._issuer_recognizer = IssuerKeyringRecognizer()

    # -- public surface -----------------------------------------------------

    def verify(self, verification_input: VerificationInput) -> VerificationResult:
        """Render the single RFC-0004 determination for ``verification_input``.

        ``verification_input`` MUST be a :class:`VerificationInput` (``nact`` +
        ``legitimacy_context``); a wrong type raises :class:`DirectVerificationError`
        (a caller error, not a determination). The returned :class:`VerificationResult`
        is immutable and reproducible: its ``timestamp`` is the context's observed
        ``verification_time`` (no clock is read).
        """
        if not isinstance(verification_input, VerificationInput):
            raise DirectVerificationError(
                "verification_input must be a VerificationInput, "
                f"got {type(verification_input).__name__}"
            )
        nact = verification_input.nact
        context = verification_input.legitimacy_context
        try:
            outcome = self._run(nact, context)
        except DirectVerificationError:
            raise
        except Exception:  # defensive: never leak an internal exception as a crash
            outcome = _Outcome(
                determination=VerificationDetermination.UNVERIFIABLE,
                reasons=(
                    VerificationReason(
                        code=REASON_INTERNAL,
                        message="verification could not be completed",
                    ),
                ),
            )
        return self._assemble(nact, context, outcome)

    # -- the D1-D7 procedure ------------------------------------------------

    def _run(self, nact: NAct, context: LegitimacyContext) -> _Outcome:
        # D1 - checkability of authenticity (recognize before any cryptographic work).
        d1 = self._d1_recognition(nact)
        if d1 is not None:
            return d1

        # D2 - authenticity.
        d2 = self._d2_authenticity(nact)
        if d2 is not None:
            return d2

        # D3 - verifiability of the remainder. Resolve the constitution first so its
        # address is available as provenance for every subsequent determination.
        resolution = self._resolver.resolve(context, nact.constitution_reference)
        if not resolution.resolved:
            return _unverifiable(
                REASON_CONSTITUTION_UNRESOLVED,
                "the constitution does not resolve to a trusted, matched form",
                {"status": resolution.status.value},
            )
        constitution = resolution.constitution
        assert constitution is not None  # RESOLVED invariant (ConstitutionResolution)
        address = self._addresser.address(constitution)

        recognition = self._issuer_recognizer.recognize(
            nact.issuer,
            nact.signature.public_key,
            context.issuer_keyring,
            context.verification_time,
        )
        if recognition.status is not IssuerRecognitionStatus.RECOGNIZED:
            return _unverifiable(
                REASON_ISSUER_NOT_RECOGNIZED,
                "the issuer/key binding is not recognized by the keyring",
                {"status": recognition.status.value},
                constitution=address,
            )

        if context.nonce_ledger is None:
            # Replay is unobservable without a ledger (RFC-0002 §4.2.9 / D-9).
            return _unverifiable(
                REASON_NONCE_LEDGER_ABSENT,
                "no nonce ledger is present, so replay is unobservable",
                constitution=address,
            )

        try:
            projection = self._projector.project(nact, context)
        except NActEvaluationProjectionError as exc:
            return _unverifiable(
                REASON_PROJECTION_FAILURE,
                "the NAct could not be projected into an evaluation input",
                {"cause": exc.code},
                constitution=address,
            )

        demand = self._evaluate_demand(nact, constitution, projection)
        if demand.blocking_reason is not None:
            return _unverifiable(
                demand.blocking_reason,
                "a demanded component could not be reliably decided",
                demand.blocking_detail,
                constitution=address,
            )

        requirement_outcomes = self._evaluate_requirements(nact, constitution, context)

        verdict = self._verdict_composer.compose(
            constraints=demand.constraint_outcomes,
            boundaries=demand.boundary_outcomes,
            requirements=requirement_outcomes,
        )
        if verdict.verdict is ConstitutionVerdictLabel.INDETERMINATE:
            return _unverifiable(
                REASON_VERDICT_INDETERMINATE,
                "the constitutional verdict is indeterminate",
                _findings_detail(verdict.findings),
                constitution=address,
            )

        # A reliably-determined absent demand reference forces a not_granted demand even
        # when every resolvable component and requirement passed (CTO ruling, Gap 2).
        not_granted = verdict.verdict is ConstitutionVerdictLabel.NOT_GRANTED or bool(
            demand.unknown
        )

        warnings = self._warnings(context)

        # D4 - temporal.
        if self._is_outside_validity_window(nact, context):
            return _Outcome(
                determination=VerificationDetermination.EXPIRED,
                reasons=(
                    VerificationReason(
                        code=REASON_EXPIRED,
                        message="verification time is outside the validity window",
                    ),
                ),
                warnings=warnings,
                constitution=address,
            )

        # D5 - revocation.
        facts = context.revocation_facts
        if facts is not None and nact.id in facts.revoked:
            return _Outcome(
                determination=VerificationDetermination.REVOKED,
                reasons=(
                    VerificationReason(
                        code=REASON_REVOKED,
                        message="the NAct id is in the trusted revocation set",
                        details={"authority": facts.authority},
                    ),
                ),
                warnings=warnings,
                constitution=address,
            )

        # Scores are computed now: from D6 on, the determination is valid or invalid -
        # the only determinations that carry (non-null) scores (RFC-0004 §6.3).
        try:
            mu = _score(demand.mu_components)
            xi = _score(
                tuple(
                    (req.weight, outcome.status is ConstitutionRequirementStatus.MET)
                    for req, outcome in requirement_outcomes_with_weight(
                        constitution, requirement_outcomes
                    )
                )
            )
        except Exception:
            return _unverifiable(
                REASON_SCORE_COMPUTATION_FAILURE,
                "the legitimacy/coherence scores could not be computed",
                constitution=address,
            )

        # D6 - constitutional and nonce adjudication.
        nonce_replayed = nact.nonce in context.nonce_ledger.consumed
        if nonce_replayed or not_granted:
            reasons = self._invalid_reasons(
                nonce_replayed, not_granted, demand, verdict
            )
            return _Outcome(
                determination=VerificationDetermination.INVALID,
                reasons=reasons,
                warnings=warnings,
                legitimacy_score=mu,
                coherence_score=xi,
                constitution=address,
            )

        # D7 - valid, subject to a closure audit that must pass before authorization.
        audit = self._closure_audit(nact, address, mu, xi, demand)
        if audit is not None:
            return audit
        return _Outcome(
            determination=VerificationDetermination.VALID,
            warnings=warnings,
            legitimacy_score=mu,
            coherence_score=xi,
            constitution=address,
        )

    # -- D1 ------------------------------------------------------------------

    def _d1_recognition(self, nact: NAct) -> _Outcome | None:
        if nact.version not in self._recognized_versions:
            return _unverifiable(
                REASON_UNRECOGNIZED_VERSION,
                "the NAct artifact version is not recognized",
                {"version": nact.version},
            )
        if nact.compiler_version not in self._recognized_compiler_versions:
            return _unverifiable(
                REASON_UNRECOGNIZED_COMPILER_VERSION,
                "the NAct compiler version is not recognized",
                {"compiler_version": nact.compiler_version},
            )
        if nact.signature.alg not in self._recognized_algs:
            return _unverifiable(
                REASON_UNRECOGNIZED_ALGORITHM,
                "the signature algorithm is not recognized",
                {"algorithm": nact.signature.alg},
            )
        return None

    # -- D2 ------------------------------------------------------------------

    def _d2_authenticity(self, nact: NAct) -> _Outcome | None:
        # Structural authenticity-material gate: derive ik1(public_key) before crypto.
        # Malformed/undecodable key material is an inability to determine, not a tamper.
        try:
            derived_issuer = self._issuer_deriver.derive(nact.signature.public_key)
        except NActIdentityError:
            return _unverifiable(
                REASON_UNSUPPORTED_KEY_REPRESENTATION,
                "the signing public key is not a supported key representation",
            )

        try:
            preimage = self._preimage_deriver.preimage(nact)
        except NActSignaturePreimageError as exc:
            return _unverifiable(
                REASON_PREIMAGE_FAILURE,
                "the signature preimage could not be constructed",
                {"cause": exc.code},
            )

        try:
            crypto = self._verify_signature(
                algorithm=nact.signature.alg,
                public_key=nact.signature.public_key,
                preimage=preimage,
                signature=nact.signature.value,
            )
        except Exception:  # a provider exception is never a successful result
            return _unverifiable(
                REASON_SIGNATURE_PROVIDER_FAILURE,
                "the signature provider raised an unexpected error",
            )

        if not isinstance(crypto, SignatureVerificationOutcome):
            return _unverifiable(
                REASON_SIGNATURE_PROVIDER_FAILURE,
                "the signature provider returned an unrecognized outcome",
            )
        if crypto is SignatureVerificationOutcome.INVALID:
            return _tampered(
                REASON_SIGNATURE_INVALID, "the signature is cryptographically invalid"
            )
        if crypto is SignatureVerificationOutcome.UNSUPPORTED_OPERATION:
            return _unverifiable(
                REASON_SIGNATURE_PROVIDER_UNSUPPORTED,
                "the signature provider does not support this operation",
            )
        if crypto is SignatureVerificationOutcome.VERIFICATION_FAILURE:
            return _unverifiable(
                REASON_SIGNATURE_PROVIDER_FAILURE,
                "the signature provider could not complete verification",
            )

        # crypto is VALID: the signature verifies. Now the issuer and id must re-derive.
        if derived_issuer != nact.issuer:
            return _tampered(
                REASON_ISSUER_BINDING_MISMATCH,
                "the issuer does not equal ik1(public_key)",
            )
        if not self._id_deriver.matches(nact).matches:
            return _tampered(
                REASON_IDENTIFIER_MISMATCH, "the NAct id does not re-derive"
            )
        return None

    # -- D3 demand + requirement evaluation ---------------------------------

    def _evaluate_demand(
        self,
        nact: NAct,
        constitution: Constitution,
        projection: Any,
    ) -> _DemandEvaluation:
        constraint_outcomes: list[ConstitutionPredicateEvaluationOutcome] = []
        boundary_outcomes: list[ConstitutionPredicateEvaluationOutcome] = []
        mu_components: list[tuple[ConstitutionWeight, bool]] = []
        unknown: list[tuple[str, str]] = []

        constraint_index = _unique_index(
            constitution.constraints, lambda c: c.identifier
        )
        boundary_index = _unique_index(constitution.boundaries, lambda b: b.identifier)

        for identifier in nact.authority_demand.constraint_identifiers:
            resolved = constraint_index.get(identifier, _ABSENT)
            if resolved is _AMBIGUOUS:
                return _blocked(
                    REASON_AMBIGUOUS_DEMAND_CONSTRAINT, identifier, "constraint"
                )
            if resolved is _ABSENT:
                unknown.append((REASON_UNKNOWN_DEMAND_CONSTRAINT, identifier))
                mu_components.append((_DEFAULT_WEIGHT, False))
                continue
            assert isinstance(resolved, ConstitutionConstraint)
            outcome = self._predicate_evaluator.evaluate(resolved, projection)
            if outcome.result is None:
                return _blocked_component(identifier, "constraint", outcome)
            constraint_outcomes.append(outcome)
            mu_components.append(
                (resolved.weight, outcome.result is CRLResultLabel.GRANTED)
            )

        for identifier in nact.authority_demand.boundary_identifiers:
            resolved = boundary_index.get(identifier, _ABSENT)
            if resolved is _AMBIGUOUS:
                return _blocked(
                    REASON_AMBIGUOUS_DEMAND_BOUNDARY, identifier, "boundary"
                )
            if resolved is _ABSENT:
                unknown.append((REASON_UNKNOWN_DEMAND_BOUNDARY, identifier))
                mu_components.append((_DEFAULT_WEIGHT, False))
                continue
            assert isinstance(resolved, ConstitutionBoundary)
            outcome = self._predicate_evaluator.evaluate(resolved, projection)
            if outcome.result is None:
                return _blocked_component(identifier, "boundary", outcome)
            boundary_outcomes.append(outcome)
            mu_components.append(
                (resolved.weight, outcome.result is CRLResultLabel.GRANTED)
            )

        return _DemandEvaluation(
            constraint_outcomes=tuple(constraint_outcomes),
            boundary_outcomes=tuple(boundary_outcomes),
            mu_components=tuple(mu_components),
            unknown=tuple(unknown),
        )

    def _evaluate_requirements(
        self,
        nact: NAct,
        constitution: Constitution,
        context: LegitimacyContext,
    ) -> tuple[ConstitutionRequirementOutcome, ...]:
        outcomes: list[ConstitutionRequirementOutcome] = []
        for requirement in constitution.requirements:
            evaluation_input = ConstitutionRequirementEvaluationInput(
                requirement=requirement,
                testimony_references=tuple(nact.testimony_reference),
                evidence_references=tuple(nact.evidence_reference),
                resolved_testimony=context.resolved_testimony,
                resolved_evidence=context.resolved_evidence,
            )
            outcomes.append(self._requirement_evaluator.evaluate(evaluation_input))
        return tuple(outcomes)

    # -- D4 ------------------------------------------------------------------

    @staticmethod
    def _is_outside_validity_window(nact: NAct, context: LegitimacyContext) -> bool:
        instant = _parse_rfc3339_utc(context.verification_time, "verification_time")
        creation = _parse_rfc3339_utc(nact.creation_time, "creation_time")
        expiration = _parse_rfc3339_utc(nact.expiration_time, "expiration_time")
        skew = timedelta(seconds=context.skew_tolerance)
        return instant < (creation - skew) or instant >= (expiration + skew)

    # -- reasons / warnings / audit -----------------------------------------

    @staticmethod
    def _invalid_reasons(
        nonce_replayed: bool,
        not_granted: bool,
        demand: _DemandEvaluation,
        verdict: Any,
    ) -> tuple[VerificationReason, ...]:
        reasons: list[VerificationReason] = []
        if nonce_replayed:
            reasons.append(
                VerificationReason(
                    code=REASON_NONCE_REPLAY,
                    message="the nonce has been consumed (replay)",
                )
            )
        if not_granted:
            for reason_code, identifier in demand.unknown:
                reasons.append(
                    VerificationReason(
                        code=reason_code,
                        message="a demanded component is not declared by the "
                        "constitution",
                        details={"identifier": identifier},
                    )
                )
            for finding in verdict.findings:
                reasons.append(
                    VerificationReason(
                        code=REASON_NOT_GRANTED,
                        message="a demanded component is not granted",
                        details={
                            "kind": finding.kind.value,
                            "identifier": finding.identifier,
                            "status": finding.status,
                        },
                    )
                )
        return tuple(reasons)

    @staticmethod
    def _warnings(context: LegitimacyContext) -> tuple[VerificationReason, ...]:
        warnings: list[VerificationReason] = []
        if context.revocation_facts is None:
            warnings.append(
                VerificationReason(
                    code=WARNING_REVOCATION_FACTS_ABSENT,
                    message="revocation facts absent; not-revoked assumed",
                )
            )
        if context.skew_tolerance > 0:
            warnings.append(
                VerificationReason(
                    code=WARNING_SKEW_TOLERANCE_APPLIED,
                    message="a clock-skew tolerance was applied to the validity window",
                )
            )
        return tuple(warnings)

    @staticmethod
    def _closure_audit(
        nact: NAct,
        address: ConstitutionContentAddress,
        mu: VerificationScore,
        xi: VerificationScore,
        demand: _DemandEvaluation,
    ) -> _Outcome | None:
        # A valid result must survive an explicit closure audit (RFC-0004 §7): the
        # scores must be a full 1, no demanded reference may be unknown, and provenance
        # must be present. Any inconsistency fails closed to unverifiable.
        full = (mu.num, mu.den) == (1, 1) and (xi.num, xi.den) == (1, 1)
        if not full or demand.unknown:
            return _unverifiable(
                REASON_CLOSURE_AUDIT_FAILURE,
                "the closure audit did not confirm a fully legitimate, coherent result",
                constitution=address,
            )
        return None

    # -- assembly -----------------------------------------------------------

    def _assemble(
        self, nact: NAct, context: LegitimacyContext, outcome: _Outcome
    ) -> VerificationResult:
        return VerificationResult(
            determination=outcome.determination,
            valid=outcome.determination is VerificationDetermination.VALID,
            legitimacy_score=outcome.legitimacy_score,
            coherence_score=outcome.coherence_score,
            reasons=outcome.reasons,
            warnings=outcome.warnings,
            timestamp=context.verification_time,
            verifier_version=_VERIFIER_VERSION,
            nact_id=nact.id,
            context_identifier=context.identifier,
            constitution=outcome.constitution,
        )


# --- module helpers -----------------------------------------------------------------


class _Sentinel:
    __slots__ = ()


_ABSENT = _Sentinel()
_AMBIGUOUS = _Sentinel()


def _frozen_str_set(values: Iterable[str], field_name: str) -> frozenset[str]:
    """Defensively copy an injected recognized set into an immutable set of strings."""
    if isinstance(values, (str, bytes)):
        raise DirectVerificationError(
            f"{field_name} must be an iterable of strings, not a single string"
        )
    try:
        materialized = list(values)
    except TypeError as exc:
        raise DirectVerificationError(
            f"{field_name} must be an iterable of strings"
        ) from exc
    for value in materialized:
        if not isinstance(value, str):
            raise DirectVerificationError(
                f"{field_name} members must be strings, got {type(value).__name__}"
            )
    return frozenset(materialized)


def _unique_index(items: Sequence[Any], key: Any) -> dict[str, Any]:
    """Index ``items`` by ``key``; a duplicated key maps to the ``_AMBIGUOUS`` sentinel.

    Ambiguity is preserved, not silently collapsed: a demanded identifier that resolves
    to more than one declaration is an inability to determine (-> unverifiable).
    """
    index: dict[str, Any] = {}
    for item in items:
        identifier = key(item)
        index[identifier] = _AMBIGUOUS if identifier in index else item
    return index


def _blocked(reason_code: str, identifier: str, kind: str) -> _DemandEvaluation:
    return _DemandEvaluation(
        constraint_outcomes=(),
        boundary_outcomes=(),
        mu_components=(),
        unknown=(),
        blocking_reason=reason_code,
        blocking_detail={"identifier": identifier, "kind": kind},
    )


def _blocked_component(
    identifier: str, kind: str, outcome: ConstitutionPredicateEvaluationOutcome
) -> _DemandEvaluation:
    detail = {"identifier": identifier, "kind": kind}
    if outcome.error is not None:
        detail["cause"] = outcome.error.code
    return _DemandEvaluation(
        constraint_outcomes=(),
        boundary_outcomes=(),
        mu_components=(),
        unknown=(),
        blocking_reason=REASON_COMPONENT_EVALUATION_FAILURE,
        blocking_detail=detail,
    )


def requirement_outcomes_with_weight(
    constitution: Constitution,
    outcomes: Sequence[ConstitutionRequirementOutcome],
) -> list[tuple[Any, ConstitutionRequirementOutcome]]:
    """Pair each requirement outcome with its requirement (for its weight), in order."""
    return list(zip(constitution.requirements, outcomes, strict=True))


def _score(components: Sequence[tuple[ConstitutionWeight, bool]]) -> VerificationScore:
    """Exact weighted proportion of satisfied components as a reduced fraction.

    An empty component set (or zero total weight) yields ``1`` (vacuous full score,
    RFC-0004 §6.4). The result is an exact rational (RFC-0004 §6.5), never a float.
    """
    total = Fraction(0)
    satisfied = Fraction(0)
    for weight, ok in components:
        w = Fraction(weight.num, weight.den)
        total += w
        if ok:
            satisfied += w
    value = Fraction(1) if total == 0 else satisfied / total
    return VerificationScore(num=value.numerator, den=value.denominator)


def _findings_detail(findings: Sequence[Any]) -> dict[str, str]:
    if not findings:
        return {}
    return {"components": ",".join(f"{f.kind.value}:{f.identifier}" for f in findings)}


def _unverifiable(
    code: str,
    message: str,
    details: dict[str, str] | None = None,
    *,
    constitution: ConstitutionContentAddress | None = None,
) -> _Outcome:
    return _Outcome(
        determination=VerificationDetermination.UNVERIFIABLE,
        reasons=(
            VerificationReason(code=code, message=message, details=details or {}),
        ),
        constitution=constitution,
    )


def _tampered(code: str, message: str) -> _Outcome:
    return _Outcome(
        determination=VerificationDetermination.TAMPERED,
        reasons=(VerificationReason(code=code, message=message),),
    )
