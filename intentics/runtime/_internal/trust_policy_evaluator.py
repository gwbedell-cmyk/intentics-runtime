"""Private definition of the direct trust policy evaluator.

This module implements the **first trust evaluator behavior**: the
:class:`DirectTrustPolicyEvaluator` consumes one closed :class:`TrustEvaluationInput`
(Sprint 44) and produces one :class:`TrustEvaluationResult` (Sprint 45), mapping the
**admitted policy and material** into an RFC-0010 :class:`TrustResultStatus` via the
documented family semantics - **without reading any hidden context**.

**Direct and closed.** The evaluator inspects *only* the input and the objects inside
it (the :class:`TrustPolicy`, the :class:`AttestationValidationResult`, the optional
attestation, the optional signature result, the admitted ``trust_anchor_references``,
and the optional supporting results). It does **not** read a ``TrustPolicyRegistry`` /
``AttestationRegistry`` / ``AuthorityRecordRegistry``, run a query, resolve a trust
anchor, resolve a ``trusted_issuer`` / ``trusted_attestor`` /
``trusted_authority_reference``, validate an attestation, verify a signature, resolve
authority, evaluate a package, compose multiple policies, read a clock, or make any
decision. It fetches and infers nothing outside the input, and it uses **only** the
direct ``TrustEvaluationInput`` fields (never re-deriving a value from the optional
attestation).

**Semantics (RFC-0010).** Nothing is trusted by default. Evaluation begins from a
*provisional* ``trusted`` and can only be held back:

* **Accepted filters** are closed gates. A missing policy filter does not constrain.
  A present filter with the input value **in** it records a matched filter; with the
  input value **outside** it (including a present-but-empty filter) yields
  ``not_trusted``; with the input value **missing** yields ``indeterminate``.
* **Positive trust grants** are required for ``trusted``. With no grant category on
  the policy, or with categories present but none matching an admitted input value,
  the result is ``indeterminate`` (absence of a grant is never ``not_trusted``).
* **Required material** is checked only against admitted material: present-and-passing
  is a satisfied requirement; present-and-failing yields ``not_trusted`` (unsatisfied);
  missing/unresolved yields ``indeterminate`` (unresolved).

The internal statuses are reconciled with the Sprint 46
``combine_trust_result_statuses`` (precedence ``not_trusted > indeterminate >
trusted``), so any filter failure or unsatisfied requirement dominates, an
unresolved/absent condition holds the result at ``indeterminate``, and only fully
passing filters + satisfied requirements + a matched grant reach ``trusted``.

Evidence is recorded as opaque evaluator-defined **string tokens** (matched filters,
matched grants, requirement dispositions) and admitted ``TrustAnchorReference``
objects (considered anchors). Mismatches / missing material / unmatched grants are
**reasons**, never errors; ``errors`` (malformed result / failed process) stay empty
for a valid closed input.

Nothing here is authorization: a ``trusted`` result is not authorization, a
``not_trusted`` result is not an enforcement denial, and no allow/deny/authorize is
produced. It uses ``TrustResultStatus`` and neither uses nor unifies the Sprint 39
``AttestationTrustStatus`` placeholder.

This is a private module. Consumers must import the evaluator through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from intentics.runtime._internal.attestation import (
    AttestationLifecycleStatus,
)
from intentics.runtime._internal.attestation_validation_result import (
    AttestationStructuralStatus,
)
from intentics.runtime._internal.authority import AuthorityStatus
from intentics.runtime._internal.result import ResultStatus
from intentics.runtime._internal.trust_evaluation_input import TrustEvaluationInput
from intentics.runtime._internal.trust_evaluation_result import (
    TrustEvaluationReason,
    TrustEvaluationResult,
)
from intentics.runtime._internal.trust_policy import TrustAnchorReference
from intentics.runtime._internal.trust_result_combination import (
    combine_trust_result_statuses,
)
from intentics.runtime._internal.trust_status import TrustResultStatus

_TRUSTED = TrustResultStatus.TRUSTED
_NOT_TRUSTED = TrustResultStatus.NOT_TRUSTED
_INDETERMINATE = TrustResultStatus.INDETERMINATE


class _Accumulator:
    """Mutable working state gathered during one policy evaluation."""

    __slots__ = (
        "considered_trust_anchors",
        "matched_filters",
        "matched_grants",
        "reasons",
        "satisfied_requirements",
        "statuses",
        "unresolved_requirements",
        "unsatisfied_requirements",
    )

    def __init__(self) -> None:
        # Seed a provisional trusted; every check can only hold it back.
        self.statuses: list[TrustResultStatus] = [_TRUSTED]
        self.matched_filters: list[str] = []
        self.matched_grants: list[str] = []
        self.satisfied_requirements: list[str] = []
        self.unsatisfied_requirements: list[str] = []
        self.unresolved_requirements: list[str] = []
        self.considered_trust_anchors: list[TrustAnchorReference] = []
        self.reasons: list[TrustEvaluationReason] = []

    def reason(self, code: str, message: str) -> None:
        self.reasons.append(TrustEvaluationReason(code=code, message=message))


class DirectTrustPolicyEvaluator:
    """Evaluates one trust policy directly from a closed input.

    Stateless and pure over its single input (see the module docstring).
    ``evaluate`` is the only entry point; it consumes a
    :class:`TrustEvaluationInput` and returns a :class:`TrustEvaluationResult`.
    """

    def evaluate(self, evaluation_input: TrustEvaluationInput) -> TrustEvaluationResult:
        """Evaluate ``evaluation_input`` directly, producing a trust result.

        Raises:
            TypeError: if ``evaluation_input`` is not a TrustEvaluationInput.
        """
        if not isinstance(evaluation_input, TrustEvaluationInput):
            raise TypeError(
                "evaluation_input must be a TrustEvaluationInput, "
                f"got {type(evaluation_input).__name__}"
            )

        acc = _Accumulator()
        self._evaluate_accepted_filters(evaluation_input, acc)
        self._evaluate_positive_grants(evaluation_input, acc)
        self._evaluate_required_material(evaluation_input, acc)

        trust_status = combine_trust_result_statuses(acc.statuses)
        validation_result = evaluation_input.attestation_validation_result
        policy = evaluation_input.trust_policy
        return TrustEvaluationResult(
            evaluation_id=evaluation_input.evaluation_id,
            trace_id=evaluation_input.trace_id,
            policy_id=policy.policy_id,
            policy_version=policy.policy_version,
            attestation_id=validation_result.attestation_id,
            attestation_version=validation_result.attestation_version,
            trust_status=trust_status,
            matched_filters=tuple(acc.matched_filters),
            matched_grants=tuple(acc.matched_grants),
            satisfied_requirements=tuple(acc.satisfied_requirements),
            unsatisfied_requirements=tuple(acc.unsatisfied_requirements),
            unresolved_requirements=tuple(acc.unresolved_requirements),
            considered_trust_anchors=tuple(acc.considered_trust_anchors),
            reasons=tuple(acc.reasons),
            errors=(),
        )

    @staticmethod
    def _evaluate_accepted_filters(
        evaluation_input: TrustEvaluationInput, acc: _Accumulator
    ) -> None:
        policy = evaluation_input.trust_policy
        # (token, policy closed filter, direct input value) - direct input fields
        # only; a missing input value is never re-derived from the attestation.
        filters = (
            (
                "accepted_purpose",
                policy.accepted_purposes,
                evaluation_input.declared_purpose,
            ),
            (
                "accepted_jurisdiction",
                policy.accepted_jurisdictions,
                evaluation_input.declared_jurisdiction,
            ),
            (
                "accepted_subject_type",
                policy.accepted_subject_types,
                evaluation_input.subject_type,
            ),
            (
                "accepted_claim_type",
                policy.accepted_claim_types,
                evaluation_input.claim_type,
            ),
            ("accepted_scope", policy.accepted_scopes, evaluation_input.claim_scope),
        )
        for token, collection, value in filters:
            if collection is None:
                continue  # filter not declared: no constraint
            if value is None:
                acc.statuses.append(_INDETERMINATE)
                acc.reason(
                    f"{token}_input_missing",
                    f"policy declares {token} but the input value is missing; "
                    "the filter is indeterminate",
                )
            elif value in collection:
                acc.matched_filters.append(token)
            else:
                acc.statuses.append(_NOT_TRUSTED)
                acc.reason(
                    f"{token}_mismatch",
                    f"the input {token} value is not in the policy's accepted set",
                )

    @staticmethod
    def _evaluate_positive_grants(
        evaluation_input: TrustEvaluationInput, acc: _Accumulator
    ) -> None:
        policy = evaluation_input.trust_policy
        any_category = False
        any_matched = False

        string_grants = (
            (
                "trusted_issuer",
                policy.trusted_issuers,
                evaluation_input.issuer_reference,
            ),
            (
                "trusted_attestor",
                policy.trusted_attestors,
                evaluation_input.attestor_reference,
            ),
            (
                "trusted_authority_reference",
                policy.trusted_authority_references,
                evaluation_input.attestor_authority_reference,
            ),
        )
        for token, collection, value in string_grants:
            if collection is None:
                continue
            any_category = True
            if value is not None and value in collection:
                acc.matched_grants.append(token)
                any_matched = True

        if policy.trust_anchors is not None:
            any_category = True
            # Consider every admitted anchor; match by full structural equality.
            acc.considered_trust_anchors.extend(
                evaluation_input.trust_anchor_references
            )
            for anchor in evaluation_input.trust_anchor_references:
                if anchor in policy.trust_anchors:
                    acc.matched_grants.append("trust_anchor")
                    any_matched = True
                    break

        if not any_category:
            acc.statuses.append(_INDETERMINATE)
            acc.reason(
                "no_positive_grant_category",
                "the policy declares no positive trust grant; nothing is trusted "
                "by default",
            )
        elif not any_matched:
            acc.statuses.append(_INDETERMINATE)
            acc.reason(
                "no_positive_grant_matched",
                "no admitted input value matched any positive trust grant; the "
                "result is indeterminate, not not_trusted",
            )

    @staticmethod
    def _evaluate_required_material(
        evaluation_input: TrustEvaluationInput, acc: _Accumulator
    ) -> None:
        requirements = evaluation_input.trust_policy.requirements
        if requirements is None:
            return
        validation_result = evaluation_input.attestation_validation_result

        def satisfied(token: str) -> None:
            acc.satisfied_requirements.append(token)

        def unsatisfied(token: str, message: str) -> None:
            acc.unsatisfied_requirements.append(token)
            acc.statuses.append(_NOT_TRUSTED)
            acc.reason(f"{token}_unsatisfied", message)

        def unresolved(token: str, message: str) -> None:
            acc.unresolved_requirements.append(token)
            acc.statuses.append(_INDETERMINATE)
            acc.reason(f"{token}_unresolved", message)

        if requirements.require_signature_verification:
            token = "require_signature_verification"
            signature = evaluation_input.signature_verification_result
            if signature is None:
                unresolved(token, "no admitted signature verification result")
            elif signature.status is ResultStatus.SUCCESS:
                satisfied(token)
            else:
                unsatisfied(token, "the admitted signature verification result failed")

        if requirements.require_attestor_authority:
            token = "require_attestor_authority"
            authority_status = validation_result.attestor_authority_status
            if authority_status is AuthorityStatus.ACTIVE:
                satisfied(token)
            elif authority_status is AuthorityStatus.INDETERMINATE:
                unresolved(token, "attestor-authority status is indeterminate")
            else:
                unsatisfied(
                    token, f"attestor-authority status is {authority_status.value}"
                )

        if requirements.require_active_lifecycle:
            token = "require_active_lifecycle"
            lifecycle_status = validation_result.lifecycle_status
            if lifecycle_status is AttestationLifecycleStatus.ACTIVE:
                satisfied(token)
            elif lifecycle_status is AttestationLifecycleStatus.INDETERMINATE:
                unresolved(token, "attestation lifecycle status is indeterminate")
            else:
                unsatisfied(
                    token,
                    f"attestation lifecycle status is {lifecycle_status.value}",
                )

        if requirements.require_structural_validity:
            token = "require_structural_validity"
            structural_status = validation_result.structural_status
            if structural_status is AttestationStructuralStatus.VALID:
                satisfied(token)
            elif structural_status is AttestationStructuralStatus.INDETERMINATE:
                unresolved(token, "attestation structural status is indeterminate")
            else:
                unsatisfied(token, "attestation structural status is invalid")

        if requirements.require_declared_purpose:
            token = "require_declared_purpose"
            if evaluation_input.declared_purpose:
                satisfied(token)
            else:  # pragma: no cover - declared_purpose is required and non-empty
                unresolved(token, "input declared_purpose is missing")

        if requirements.require_declared_jurisdiction:
            token = "require_declared_jurisdiction"
            if evaluation_input.declared_jurisdiction is not None:
                satisfied(token)
            else:
                unresolved(token, "input declared_jurisdiction is missing")
