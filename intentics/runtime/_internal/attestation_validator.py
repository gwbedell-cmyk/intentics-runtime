"""Private definition of the direct attestation validator.

This module implements the **first attestation validator behavior**: the
:class:`DirectAttestationValidator` consumes one closed
:class:`AttestationValidationInput` (Sprint 38) and produces one
:class:`AttestationValidationResult` (Sprint 39), mapping the **admitted input
material** into the four RFC-0009 axes (structural validity, lifecycle status,
attestor-authority status, trust status).

**Direct and closed.** The validator inspects *only* the input and the
:class:`Attestation` inside it. It does **not** read an
:class:`AttestationRegistry` or :class:`AuthorityRecordRegistry`, run a query,
resolve authority, verify a signature, evaluate a package, apply trust policy, read
a clock, or make any decision. It fetches and infers nothing outside the input.

Axis mapping:

* **structural** - starts ``valid`` and is escalated by *admitted expectation*
  checks only: an expected subject/claim type that is present and mismatches, a
  present ``subject_reference`` whose identity sub-field mismatches, a
  ``declared_purpose`` that mismatches (literal equality - there is no attestation
  purpose-coverage helper), or a present ``declared_jurisdiction`` that mismatches
  the attestation's, all yield ``invalid`` with a reason; a required jurisdiction
  the attestation lacks yields ``indeterminate`` with a reason. An absent
  expectation is never inferred. (Precedence: ``invalid`` > ``indeterminate`` >
  ``valid`` - a determinate invalidity dominates an indeterminacy.)
* **lifecycle** - **mirrors** ``attestation.lifecycle_status`` verbatim. It is never
  computed from ``validity_start`` / ``validity_end`` / ``reference_time`` /
  supporting attestations / withdrawal or supersession claims / the clock.
* **attestor-authority** - the distilled status of an *admitted*
  ``attestor_authority_result`` if present; otherwise ``indeterminate`` with a
  reason. Authority is **never** resolved here.
* **trust** - always the canonical :class:`TrustResultStatus` ``indeterminate`` (with
  a reason): no trust result is admitted and no RFC-0010 trust policy is applied.
  Trust is never inferred from structural validity, active lifecycle, active attestor
  authority, or a signature. (Since Sprint 48 the trust axis uses ``TrustResultStatus``
  directly; the earlier ``AttestationTrustStatus`` name is a compatibility alias.)

A present ``signature_verification_result`` is preserved verbatim onto the result
(Sprint 39 policy); signatures are **not** verified, and a signature *reference* on
the attestation is not verification. Mismatches are carried as *reasons*, not
errors; ``errors`` (malformed-result / failed-process) stay empty for a valid closed
input. The validator never collapses the axes into an allow/deny/authorize decision
and adds no aggregate ``valid_attestation`` boolean.

This is a private module. Consumers must import the validator through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from intentics.runtime._internal.attestation import Attestation
from intentics.runtime._internal.attestation_validation_input import (
    AttestationValidationInput,
)
from intentics.runtime._internal.attestation_validation_result import (
    AttestationStructuralStatus,
    AttestationValidationReason,
    AttestationValidationResult,
)
from intentics.runtime._internal.authority import AuthorityStatus
from intentics.runtime._internal.trust_status import TrustResultStatus

# Structural escalation order: a determinate invalidity dominates an indeterminacy,
# which dominates the default valid.
_STRUCTURAL_RANK = {
    AttestationStructuralStatus.VALID: 0,
    AttestationStructuralStatus.INDETERMINATE: 1,
    AttestationStructuralStatus.INVALID: 2,
}


class DirectAttestationValidator:
    """Validates an attestation directly from a closed input.

    Stateless and pure over its single input (see the module docstring).
    ``validate`` is the only entry point; it consumes an
    :class:`AttestationValidationInput` and returns an
    :class:`AttestationValidationResult`.
    """

    def validate(
        self, validation_input: AttestationValidationInput
    ) -> AttestationValidationResult:
        """Validate ``validation_input`` directly, populating the four axes.

        Raises:
            TypeError: if ``validation_input`` is not an AttestationValidationInput.
        """
        if not isinstance(validation_input, AttestationValidationInput):
            raise TypeError(
                "validation_input must be an AttestationValidationInput, "
                f"got {type(validation_input).__name__}"
            )

        attestation = validation_input.attestation
        reasons: list[AttestationValidationReason] = []

        structural_status = self._structural_status(
            validation_input, attestation, reasons
        )

        # Lifecycle axis: mirror the stored value verbatim - never computed.
        lifecycle_status = attestation.lifecycle_status

        # Attestor-authority axis: only from an admitted result; never resolved here.
        authority_result = validation_input.attestor_authority_result
        if authority_result is not None:
            attestor_authority_status = authority_result.resolved_status
        else:
            attestor_authority_status = AuthorityStatus.INDETERMINATE
            reasons.append(
                AttestationValidationReason(
                    code="attestor_authority_not_resolved",
                    message=(
                        "no attestor_authority_result was admitted; the "
                        "attestor-authority axis is indeterminate"
                    ),
                )
            )

        # Trust axis: no admitted trust material and no RFC-0010 policy this sprint.
        reasons.append(
            AttestationValidationReason(
                code="trust_not_assessed",
                message=(
                    "the direct validator applies no trust policy; the trust axis "
                    "is indeterminate"
                ),
            )
        )

        return AttestationValidationResult(
            validation_id=validation_input.validation_id,
            trace_id=validation_input.trace_id,
            attestation_id=attestation.attestation_id,
            attestation_version=attestation.attestation_version,
            structural_status=structural_status,
            lifecycle_status=lifecycle_status,
            attestor_authority_status=attestor_authority_status,
            trust_status=TrustResultStatus.INDETERMINATE,
            signature_verification_result=(
                validation_input.signature_verification_result
            ),
            reasons=tuple(reasons),
            errors=(),
        )

    @staticmethod
    def _structural_status(
        validation_input: AttestationValidationInput,
        attestation: Attestation,
        reasons: list[AttestationValidationReason],
    ) -> AttestationStructuralStatus:
        # The input and attestation are already structurally valid by construction;
        # the structural axis starts valid and is escalated only by admitted
        # expectation checks (an absent expectation is never inferred).
        status = AttestationStructuralStatus.VALID

        def escalate(to: AttestationStructuralStatus, code: str, message: str) -> None:
            nonlocal status
            if _STRUCTURAL_RANK[to] > _STRUCTURAL_RANK[status]:
                status = to
            reasons.append(AttestationValidationReason(code=code, message=message))

        expected_subject_type = validation_input.expected_subject_type
        if (
            expected_subject_type is not None
            and expected_subject_type is not attestation.subject_type
        ):
            escalate(
                AttestationStructuralStatus.INVALID,
                "subject_type_mismatch",
                "attestation.subject_type does not equal the expected subject type",
            )

        expected_claim_type = validation_input.expected_claim_type
        if (
            expected_claim_type is not None
            and expected_claim_type is not attestation.claim_type
        ):
            escalate(
                AttestationStructuralStatus.INVALID,
                "claim_type_mismatch",
                "attestation.claim_type does not equal the expected claim type",
            )

        # subject_reference is matched by its identity sub-field (reference_id),
        # the Sprint 36 discipline - not whole-object equality.
        expected_subject_reference = validation_input.subject_reference
        if (
            expected_subject_reference is not None
            and expected_subject_reference.reference_id
            != attestation.subject_reference.reference_id
        ):
            escalate(
                AttestationStructuralStatus.INVALID,
                "subject_reference_mismatch",
                "attestation.subject_reference.reference_id does not equal the "
                "expected subject reference id",
            )

        # declared_purpose is required; literal equality only (no attestation
        # purpose-coverage helper exists).
        if validation_input.declared_purpose != attestation.declared_purpose:
            escalate(
                AttestationStructuralStatus.INVALID,
                "declared_purpose_mismatch",
                "attestation.declared_purpose does not equal the input "
                "declared_purpose",
            )

        required_jurisdiction = validation_input.declared_jurisdiction
        if required_jurisdiction is not None:
            attestation_jurisdiction = attestation.declared_jurisdiction
            if attestation_jurisdiction is None:
                escalate(
                    AttestationStructuralStatus.INDETERMINATE,
                    "declared_jurisdiction_missing_on_attestation",
                    "a jurisdiction was required but the attestation declares "
                    "none; the structural jurisdiction check is indeterminate",
                )
            elif attestation_jurisdiction != required_jurisdiction:
                escalate(
                    AttestationStructuralStatus.INVALID,
                    "declared_jurisdiction_mismatch",
                    "attestation.declared_jurisdiction does not equal the input "
                    "declared_jurisdiction",
                )

        return status
