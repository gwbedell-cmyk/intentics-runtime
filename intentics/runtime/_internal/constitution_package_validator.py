"""Private definition of the direct constitution package validator.

This module implements the **first constitution-package validator behavior**: the
:class:`DirectConstitutionPackageValidator` consumes one closed
:class:`ConstitutionPackageValidationInput` (Sprint 53) and produces one
:class:`ConstitutionPackageValidationResult` (Sprint 54), mapping the **admitted input
material** into the RFC-0008 package-validation axes (structural, issuer-authority,
authority, attestation, trust, signature, canonicalization, CRL-material, boundary,
constraint).

**Direct and closed.** The validator inspects *only* the input, the
:class:`ConstitutionPackage` inside it, and the admitted result material. It does
**not** read a :class:`ConstitutionPackageRegistry` / :class:`AuthorityRecordRegistry` /
:class:`AttestationRegistry` / :class:`TrustPolicyRegistry`, run a query, resolve a
reference, resolve authority, validate an attestation, evaluate a trust policy, load or
evaluate a CRL rule set, canonicalize a package, generate a digest/manifest/signature,
verify a signature, read a clock, evaluate a package, or make any decision. It fetches
and infers nothing outside the input.

Axis mapping (each axis means only itself; nothing is collapsed into a verdict):

* **structural** - starts ``valid`` and is escalated by *admitted expectation* and
  direct structural checks only: an expected ``package_id`` / ``package_version`` /
  ``issuer_reference`` that is present and mismatches, a missing required descriptive
  field, absent CRL material (neither source), or duplicate boundary/constraint
  identifiers each yield ``invalid`` with a reason. An absent expectation is never
  inferred. (Precedence: ``invalid`` > ``indeterminate`` > ``valid``.)
* **crl-material** - ``valid`` when at least one CRL source is present (embedded rule
  set and/or opaque reference; both allowed - a note records that the embedded set is
  future-evaluation authoritative and the reference is metadata/provenance);
  ``invalid`` when neither is present. Embedded rule sets are **not** evaluated and
  references are **not** resolved.
* **issuer-authority / authority** - the distilled :class:`AuthorityStatus` of an
  *admitted* ``issuer_authority_result`` / ``authority_resolution_results`` if present;
  otherwise ``indeterminate`` with a reason. Authority is **never** resolved here.
* **attestation** - summarised from *admitted* ``attestation_validation_results`` (any
  ``invalid`` -> ``invalid``; else any ``indeterminate`` -> ``indeterminate``; else
  ``valid``); ``indeterminate`` with a reason when the package references attestations
  but none are admitted; omitted when neither is present. Attestations are **not**
  validated.
* **trust** - combined from *admitted* ``trust_evaluation_results`` via the RFC-0010
  :func:`combine_trust_result_statuses`; ``indeterminate`` with a reason when the
  package references trust policies but none are admitted; omitted when neither is
  present. Trust policy is **not** evaluated.
* **signature** - mapped from *admitted* ``signature_verification_results`` (any
  failure -> ``invalid``; else ``valid``); ``indeterminate`` with a reason when the
  package references signatures but none are admitted; omitted when neither is present.
  Signatures are **not** verified - a reference is not verification.
* **canonicalization** - mapped from an *admitted* ``canonicalization_result``
  (success -> ``valid``; failure -> ``invalid``); ``indeterminate`` with a reason when
  absent. Packages are **not** canonicalized and no digest/manifest is produced.

Supporting result material is preserved verbatim onto the result; requirement
dispositions use opaque string tokens. Mismatches and missing/unresolved material are
carried as *reasons*, not errors; ``errors`` (malformed-result / failed-process) stay
empty for a valid closed input. The validator adds no aggregate ``package_valid``
boolean and returns no allow/deny/authorize decision: a ``valid`` structure is not
authority/trust/authorization, an ``active`` issuer authority is not trust, and a
``trusted`` trust status is not authorization.

This is a private module. Consumers must import the validator through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from intentics.runtime._internal.attestation_validation_result import (
    AttestationStructuralStatus,
)
from intentics.runtime._internal.authority import AuthorityStatus
from intentics.runtime._internal.constitution_package import ConstitutionPackage
from intentics.runtime._internal.constitution_package_validation_input import (
    ConstitutionPackageValidationInput,
)
from intentics.runtime._internal.constitution_package_validation_result import (
    ConstitutionPackageValidationReason,
    ConstitutionPackageValidationResult,
    ConstitutionPackageValidationStatus,
)
from intentics.runtime._internal.result import ResultStatus, RuntimeResult
from intentics.runtime._internal.trust_result_combination import (
    combine_trust_result_statuses,
)
from intentics.runtime._internal.trust_status import TrustResultStatus

_Status = ConstitutionPackageValidationStatus

# Structural escalation order: a determinate invalidity dominates an indeterminacy,
# which dominates the default valid.
_STRUCTURAL_RANK = {
    _Status.VALID: 0,
    _Status.INDETERMINATE: 1,
    _Status.INVALID: 2,
}


class DirectConstitutionPackageValidator:
    """Validates a constitution package directly from a closed input.

    Stateless and pure over its single input (see the module docstring). ``validate`` is
    the only entry point; it consumes a :class:`ConstitutionPackageValidationInput` and
    returns a :class:`ConstitutionPackageValidationResult`.
    """

    def validate(
        self, validation_input: ConstitutionPackageValidationInput
    ) -> ConstitutionPackageValidationResult:
        """Validate ``validation_input`` directly, populating the result axes.

        Raises:
            TypeError: if ``validation_input`` is not a
                ConstitutionPackageValidationInput.
        """
        if not isinstance(validation_input, ConstitutionPackageValidationInput):
            raise TypeError(
                "validation_input must be a ConstitutionPackageValidationInput, "
                f"got {type(validation_input).__name__}"
            )

        package = validation_input.constitution_package
        reasons: list[ConstitutionPackageValidationReason] = []
        satisfied: list[str] = []
        unsatisfied: list[str] = []
        unresolved: list[str] = []
        structural = _StructuralAccumulator(reasons)

        self._check_expected_fields(
            validation_input, package, structural, satisfied, unsatisfied
        )
        crl_material_status = self._check_crl_material(
            package, structural, satisfied, unsatisfied, reasons
        )
        self._check_required_descriptive_fields(package, satisfied)
        self._check_duplicate_identifiers(
            package, structural, satisfied, unsatisfied, reasons
        )

        issuer_authority_status = self._issuer_authority_status(
            validation_input, satisfied, unresolved, reasons
        )
        authority_statuses = tuple(
            result.resolved_status
            for result in validation_input.authority_resolution_results
        )
        self._track_material(
            "authority_results_present",
            bool(validation_input.authority_resolution_results),
            satisfied,
            unresolved,
        )

        attestation_status = self._attestation_status(
            validation_input, package, satisfied, unresolved, reasons
        )
        trust_status = self._trust_status(
            validation_input, package, satisfied, unresolved, reasons
        )
        signature_status = self._signature_status(
            validation_input, package, satisfied, unresolved, reasons
        )
        canonicalization_status = self._canonicalization_status(
            validation_input, satisfied, unresolved, reasons
        )
        self._track_material(
            "crl_rule_set_validation_result_present",
            validation_input.crl_rule_set_validation_result is not None,
            satisfied,
            unresolved,
        )

        return ConstitutionPackageValidationResult(
            validation_id=validation_input.validation_id,
            trace_id=validation_input.trace_id,
            package_id=package.package_id,
            package_version=package.package_version,
            structural_status=structural.status,
            issuer_authority_status=issuer_authority_status,
            authority_statuses=authority_statuses,
            attestation_status=attestation_status,
            trust_status=trust_status,
            signature_status=signature_status,
            canonicalization_status=canonicalization_status,
            crl_material_status=crl_material_status,
            boundary_status=None,
            constraint_status=None,
            matched_authority_results=validation_input.authority_resolution_results,
            matched_attestation_results=(
                validation_input.attestation_validation_results
            ),
            matched_trust_results=validation_input.trust_evaluation_results,
            signature_verification_results=(
                validation_input.signature_verification_results
            ),
            canonicalization_result=validation_input.canonicalization_result,
            crl_rule_set_validation_result=(
                validation_input.crl_rule_set_validation_result
            ),
            satisfied_requirements=tuple(satisfied),
            unsatisfied_requirements=tuple(unsatisfied),
            unresolved_requirements=tuple(unresolved),
            reasons=tuple(reasons),
            errors=(),
        )

    # -- structural / expectation checks ------------------------------------

    @staticmethod
    def _check_expected_fields(
        validation_input: ConstitutionPackageValidationInput,
        package: ConstitutionPackage,
        structural: _StructuralAccumulator,
        satisfied: list[str],
        unsatisfied: list[str],
    ) -> None:
        # Each expected field is checked only when present; an absent expectation is
        # never inferred as a failure. Identity is literal, matching package-query
        # discipline (issuer by its stable principal_id).
        checks = (
            (
                "expected_package_id",
                validation_input.expected_package_id,
                package.package_id,
            ),
            (
                "expected_package_version",
                validation_input.expected_package_version,
                package.package_version,
            ),
            (
                "expected_issuer_reference",
                validation_input.expected_issuer_reference,
                package.issuer_reference.principal_id,
            ),
        )
        for token, expected, actual in checks:
            if expected is None:
                continue
            if expected == actual:
                satisfied.append(token)
            else:
                unsatisfied.append(token)
                structural.escalate(
                    _Status.INVALID,
                    f"{token}_mismatch",
                    f"{token} ({expected!r}) does not equal the package value "
                    f"({actual!r})",
                )

    @staticmethod
    def _check_crl_material(
        package: ConstitutionPackage,
        structural: _StructuralAccumulator,
        satisfied: list[str],
        unsatisfied: list[str],
        reasons: list[ConstitutionPackageValidationReason],
    ) -> _Status:
        has_embedded = package.crl_rule_set is not None
        has_reference = package.crl_rule_set_reference is not None
        if not has_embedded and not has_reference:
            unsatisfied.append("crl_material_present")
            structural.escalate(
                _Status.INVALID,
                "crl_material_absent",
                "the package carries neither an embedded crl_rule_set nor a "
                "crl_rule_set_reference (RFC-0008 requires at least one)",
            )
            return _Status.INVALID
        satisfied.append("crl_material_present")
        if has_embedded and has_reference:
            reasons.append(
                ConstitutionPackageValidationReason(
                    code="crl_material_both_present",
                    message=(
                        "both CRL material sources are present; the embedded "
                        "crl_rule_set is future-evaluation authoritative and the "
                        "crl_rule_set_reference is metadata/provenance only "
                        "(neither is evaluated or resolved here)"
                    ),
                )
            )
        return _Status.VALID

    @staticmethod
    def _check_required_descriptive_fields(
        package: ConstitutionPackage, satisfied: list[str]
    ) -> None:
        # RFC-0008 required descriptive fields are guaranteed present by the object
        # model; the direct validator records their presence as satisfied tokens
        # without canonicalizing, enforcing boundaries, or evaluating constraints.
        for token in (
            "issuer_reference_present",
            "canonicalization_present",
            "boundaries_present",
            "constraints_present",
        ):
            satisfied.append(token)

    @staticmethod
    def _check_duplicate_identifiers(
        package: ConstitutionPackage,
        structural: _StructuralAccumulator,
        satisfied: list[str],
        unsatisfied: list[str],
        reasons: list[ConstitutionPackageValidationReason],
    ) -> None:
        # RFC-0008 §32: duplicate boundary/constraint identifiers are a structural
        # error. Detection is by the stable ``identifier`` sub-field only; meaning is
        # never evaluated.
        for kind, items in (
            ("boundary", package.boundaries),
            ("constraint", package.constraints),
        ):
            token = f"unique_{kind}_identifiers"
            duplicates = _duplicate_identifiers(items)
            if duplicates:
                unsatisfied.append(token)
                structural.escalate(
                    _Status.INVALID,
                    f"duplicate_{kind}_identifiers",
                    f"the package declares duplicate {kind} identifier(s): "
                    f"{', '.join(sorted(duplicates))}",
                )
            else:
                satisfied.append(token)

    # -- supporting-material axes -------------------------------------------

    @staticmethod
    def _issuer_authority_status(
        validation_input: ConstitutionPackageValidationInput,
        satisfied: list[str],
        unresolved: list[str],
        reasons: list[ConstitutionPackageValidationReason],
    ) -> AuthorityStatus:
        result = validation_input.issuer_authority_result
        if result is not None:
            satisfied.append("issuer_authority_result_present")
            return result.resolved_status
        unresolved.append("issuer_authority_result_present")
        reasons.append(
            ConstitutionPackageValidationReason(
                code="issuer_authority_not_admitted",
                message=(
                    "no issuer_authority_result was admitted; the issuer-authority "
                    "axis is indeterminate (authority is never resolved here)"
                ),
            )
        )
        return AuthorityStatus.INDETERMINATE

    def _attestation_status(
        self,
        validation_input: ConstitutionPackageValidationInput,
        package: ConstitutionPackage,
        satisfied: list[str],
        unresolved: list[str],
        reasons: list[ConstitutionPackageValidationReason],
    ) -> _Status | None:
        results = validation_input.attestation_validation_results
        if results:
            satisfied.append("attestation_results_present")
            statuses = [result.structural_status for result in results]
            if any(s is AttestationStructuralStatus.INVALID for s in statuses):
                return _Status.INVALID
            if any(s is AttestationStructuralStatus.INDETERMINATE for s in statuses):
                return _Status.INDETERMINATE
            return _Status.VALID
        unresolved.append("attestation_results_present")
        if package.attestation_references:
            reasons.append(
                ConstitutionPackageValidationReason(
                    code="attestation_results_not_admitted",
                    message=(
                        "the package references attestations but no "
                        "attestation_validation_results were admitted; the "
                        "attestation axis is indeterminate"
                    ),
                )
            )
            return _Status.INDETERMINATE
        # No references and no admitted results: the axis is omitted (Sprint 54 policy).
        return None

    def _trust_status(
        self,
        validation_input: ConstitutionPackageValidationInput,
        package: ConstitutionPackage,
        satisfied: list[str],
        unresolved: list[str],
        reasons: list[ConstitutionPackageValidationReason],
    ) -> TrustResultStatus | None:
        results = validation_input.trust_evaluation_results
        if results:
            satisfied.append("trust_results_present")
            # Pure RFC-0010 status combination of already-known statuses only.
            return combine_trust_result_statuses(
                [result.trust_status for result in results]
            )
        unresolved.append("trust_results_present")
        if package.trust_policy_references:
            reasons.append(
                ConstitutionPackageValidationReason(
                    code="trust_results_not_admitted",
                    message=(
                        "the package references trust policies but no "
                        "trust_evaluation_results were admitted; the trust axis is "
                        "indeterminate"
                    ),
                )
            )
            return TrustResultStatus.INDETERMINATE
        return None

    def _signature_status(
        self,
        validation_input: ConstitutionPackageValidationInput,
        package: ConstitutionPackage,
        satisfied: list[str],
        unresolved: list[str],
        reasons: list[ConstitutionPackageValidationReason],
    ) -> _Status | None:
        results = validation_input.signature_verification_results
        if results:
            satisfied.append("signature_results_present")
            # Classify only already-clear admitted material; no signature is verified.
            return _map_runtime_results(results)
        unresolved.append("signature_results_present")
        if package.signature_references:
            reasons.append(
                ConstitutionPackageValidationReason(
                    code="signature_results_not_admitted",
                    message=(
                        "the package references signatures but no "
                        "signature_verification_results were admitted; the signature "
                        "axis is indeterminate (a reference is not verification)"
                    ),
                )
            )
            return _Status.INDETERMINATE
        return None

    @staticmethod
    def _canonicalization_status(
        validation_input: ConstitutionPackageValidationInput,
        satisfied: list[str],
        unresolved: list[str],
        reasons: list[ConstitutionPackageValidationReason],
    ) -> _Status:
        result = validation_input.canonicalization_result
        if result is not None:
            satisfied.append("canonicalization_result_present")
            # Classify only the already-clear admitted result; nothing is canonicalized.
            return _map_runtime_results((result,))
        unresolved.append("canonicalization_result_present")
        reasons.append(
            ConstitutionPackageValidationReason(
                code="canonicalization_result_not_admitted",
                message=(
                    "no canonicalization_result was admitted; the canonicalization "
                    "axis is indeterminate (the package is never canonicalized here)"
                ),
            )
        )
        return _Status.INDETERMINATE

    @staticmethod
    def _track_material(
        token: str, present: bool, satisfied: list[str], unresolved: list[str]
    ) -> None:
        (satisfied if present else unresolved).append(token)


class _StructuralAccumulator:
    """Tracks the structural axis, escalating by precedence and recording reasons."""

    def __init__(self, reasons: list[ConstitutionPackageValidationReason]) -> None:
        self.status: _Status = _Status.VALID
        self._reasons = reasons

    def escalate(self, to: _Status, code: str, message: str) -> None:
        if _STRUCTURAL_RANK[to] > _STRUCTURAL_RANK[self.status]:
            self.status = to
        self._reasons.append(
            ConstitutionPackageValidationReason(code=code, message=message)
        )


def _duplicate_identifiers(items: Sequence[Any]) -> set[str]:
    """Return the set of identifiers appearing more than once (by stable identifier)."""
    seen: set[str] = set()
    duplicates: set[str] = set()
    for item in items:
        identifier = item.identifier
        if identifier in seen:
            duplicates.add(identifier)
        seen.add(identifier)
    return duplicates


def _map_runtime_results(results: Sequence[RuntimeResult]) -> _Status:
    """Map already-clear RuntimeResult material to a package status.

    Classification only - it runs nothing. Any failure yields ``invalid``; otherwise
    (all success) ``valid``. This inspects the admitted result's own status; it verifies
    no signature and canonicalizes no package.
    """
    if any(result.status is ResultStatus.FAILURE for result in results):
        return _Status.INVALID
    return _Status.VALID
