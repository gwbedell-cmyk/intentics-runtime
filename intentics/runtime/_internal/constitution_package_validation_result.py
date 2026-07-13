"""Private definition of the constitution package validation result.

This module defines the **typed output shape** a *future* constitution-package
validator may return: :class:`ConstitutionPackageValidationResult`, plus its
representation-only status vocabulary :class:`ConstitutionPackageValidationStatus` and
reason type :class:`ConstitutionPackageValidationReason`. It carries an RFC-0008
package-validation outcome across **separate axes** - structural, issuer-authority,
authority, attestation, trust, signature, canonicalization, CRL-material, boundary, and
constraint - together with the *matched* supporting result material, requirement
disposition, and reasons/errors - **without performing any validation**.

**Representation, not computation.** This object records outcomes that some other
component produced; it computes none of them. It does **not** validate a package,
compute any status axis from package fields or supporting material, resolve the issuer /
authority / attestation / trust-policy / signature references or the
``crl_rule_set_reference``, load or evaluate a CRL rule set, canonicalize the package,
generate a digest / manifest / signature, verify a signature, validate an attestation,
evaluate a trust policy, resolve authority, enforce or evaluate boundaries/constraints,
enforce identifier uniqueness, or make any decision. It may *represent* that a future
validator found something ``valid`` / ``invalid`` / ``indeterminate`` (or ``trusted`` /
an ``active`` authority) - but it never derives that.

**Separate axes, never collapsed.** Each status axis means only itself and nothing more:
a ``valid`` ``structural_status`` is not authority, trust, or authorization; an
``active`` ``issuer_authority_status`` is not trust; an ``attestation_status`` is not
trust; a ``trusted`` ``trust_status`` is not authorization; a ``signature_status`` is
not trust; a ``canonicalization_status`` is not package validity by itself; a
``crl_material_status`` is not CRL evaluation; a ``boundary_status`` is not runtime
boundary enforcement; a ``constraint_status`` is not constraint evaluation. There is
deliberately **no** aggregate ``package_valid`` boolean - this sprint composes nothing.

**Canonical vocabularies reused.** ``issuer_authority_status`` and
``authority_statuses`` use the canonical :class:`AuthorityStatus`; ``trust_status`` uses
the canonical RFC-0010
:class:`TrustResultStatus`. The remaining axes (structural, attestation, signature,
canonicalization, CRL-material, boundary, constraint) use the minimal package-scoped
:class:`ConstitutionPackageValidationStatus` (``valid`` / ``invalid`` /
``indeterminate``), which only *names* outcomes and performs no check.

**Matched material is data.** ``matched_authority_results`` /
``matched_attestation_results`` / ``matched_trust_results`` /
``signature_verification_results`` / ``canonicalization_result`` /
``crl_rule_set_validation_result`` are outcomes produced by *other* layers and carried
here verbatim; their presence resolves nothing, validates nothing, verifies nothing,
canonicalizes nothing, and evaluates no CRL rule, and is not package validity, trust,
authority, signature verification, canonicalization, or authorization.

**Reasons vs. errors.** ``reasons`` (:class:`ConstitutionPackageValidationReason`)
record *honest package-validation conditions, mismatches, missing material, unresolved
material, or indeterminacy*; an ``error`` (:class:`RuntimeErrorDetail`) records a
*malformed result or a failed validation process*. An honest ``invalid`` /
``indeterminate`` is a reason, never an error.

This is a private module. Consumers must import the result through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from enum import Enum
from typing import Any

from intentics.runtime._internal.attestation_validation_result import (
    AttestationValidationResult,
)
from intentics.runtime._internal.authority import AuthorityStatus
from intentics.runtime._internal.authority_resolution_result import (
    AuthorityResolutionResult,
)
from intentics.runtime._internal.result import RuntimeErrorDetail, RuntimeResult
from intentics.runtime._internal.trust_evaluation_result import TrustEvaluationResult
from intentics.runtime._internal.trust_status import TrustResultStatus
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _freeze_str_tuple,
    _require_non_empty_str,
)


class ConstitutionPackageValidationStatus(Enum):
    """The minimal package-scoped validity axis (RFC-0008), representation only.

    ``valid`` / ``invalid`` are the determinate outcomes a future validator may report;
    ``indeterminate`` means the outcome could not be determined from the admitted
    material (never that it is valid or invalid). This enum only *names* the outcomes;
    nothing here performs a check, and no axis using it implies any other axis.
    """

    VALID = "valid"
    INVALID = "invalid"
    INDETERMINATE = "indeterminate"


# Optional package-status axes carried as ConstitutionPackageValidationStatus.
_PACKAGE_STATUS_AXES = (
    "attestation_status",
    "signature_status",
    "canonicalization_status",
    "crl_material_status",
    "boundary_status",
    "constraint_status",
)

# Opaque validator-defined requirement-disposition token collections.
_REQUIREMENT_TOKEN_FIELDS = (
    "satisfied_requirements",
    "unsatisfied_requirements",
    "unresolved_requirements",
)


@dataclass(frozen=True, slots=True)
class ConstitutionPackageValidationReason:
    """A structured, machine-readable reason for a package-validation outcome.

    A *reason* is an honest package-validation condition, mismatch, missing material,
    unresolved material, or indeterminacy (why an axis is what it is) - distinct from an
    ``error`` (a malformed result or failed validation process). ``code`` and
    ``message`` are required; ``details`` is an optional string-to-string map.
    """

    code: str
    message: str
    details: Mapping[str, str] = dataclass_field(default_factory=lambda: _EMPTY_STR_MAP)

    def __post_init__(self) -> None:
        object.__setattr__(self, "code", _require_non_empty_str(self.code, "code"))
        object.__setattr__(
            self, "message", _require_non_empty_str(self.message, "message")
        )
        object.__setattr__(
            self, "details", _freeze_str_mapping(self.details, "details")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "details": dict(self.details),
        }


@dataclass(frozen=True, slots=True)
class ConstitutionPackageValidationResult:
    """An immutable result carrying one RFC-0008 package-validation outcome.

    It echoes the identity of the validation question and the package judged, and
    records each status axis separately plus the *matched* supporting material,
    requirement disposition, reasons, errors, and metadata. It is representation only:
    it computes no axis, resolves nothing, evaluates nothing, composes nothing, and
    carries no authorization.

    Fields:

    * ``validation_id`` / ``trace_id`` - identity of the validation question.
    * ``package_id`` / ``package_version`` - identity of the package judged.
    * ``structural_status`` - required :class:`ConstitutionPackageValidationStatus`.
    * ``issuer_authority_status`` - optional :class:`AuthorityStatus` for the issuer.
    * ``authority_statuses`` - optional :class:`AuthorityStatus` values considered.
    * ``attestation_status`` / ``signature_status`` / ``canonicalization_status`` /
      ``crl_material_status`` / ``boundary_status`` / ``constraint_status`` - optional
      :class:`ConstitutionPackageValidationStatus` axes.
    * ``trust_status`` - optional RFC-0010 :class:`TrustResultStatus`.
    * ``matched_authority_results`` / ``matched_attestation_results`` /
      ``matched_trust_results`` - optional supporting result objects, carried verbatim.
    * ``signature_verification_results`` - optional already-computed
      :class:`RuntimeResult` objects (placeholder until a dedicated type exists).
    * ``canonicalization_result`` / ``crl_rule_set_validation_result`` - optional
      already-computed :class:`RuntimeResult` (placeholders).
    * ``satisfied_requirements`` / ``unsatisfied_requirements`` /
      ``unresolved_requirements`` - opaque validator-defined requirement tokens.
    * ``reasons`` - optional honest package-validation conditions / indeterminacy.
    * ``errors`` - optional malformed-result / failed-process details.
    * ``metadata`` - optional descriptive string-to-string metadata.
    """

    validation_id: str
    trace_id: str
    package_id: str
    package_version: str
    structural_status: ConstitutionPackageValidationStatus
    issuer_authority_status: AuthorityStatus | None = None
    authority_statuses: Sequence[AuthorityStatus] = ()
    attestation_status: ConstitutionPackageValidationStatus | None = None
    trust_status: TrustResultStatus | None = None
    signature_status: ConstitutionPackageValidationStatus | None = None
    canonicalization_status: ConstitutionPackageValidationStatus | None = None
    crl_material_status: ConstitutionPackageValidationStatus | None = None
    boundary_status: ConstitutionPackageValidationStatus | None = None
    constraint_status: ConstitutionPackageValidationStatus | None = None
    matched_authority_results: Sequence[AuthorityResolutionResult] = ()
    matched_attestation_results: Sequence[AttestationValidationResult] = ()
    matched_trust_results: Sequence[TrustEvaluationResult] = ()
    signature_verification_results: Sequence[RuntimeResult] = ()
    canonicalization_result: RuntimeResult | None = None
    crl_rule_set_validation_result: RuntimeResult | None = None
    satisfied_requirements: Sequence[str] = ()
    unsatisfied_requirements: Sequence[str] = ()
    unresolved_requirements: Sequence[str] = ()
    reasons: Sequence[ConstitutionPackageValidationReason] = ()
    errors: Sequence[RuntimeErrorDetail] = ()
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        for name in ("validation_id", "trace_id", "package_id", "package_version"):
            object.__setattr__(
                self, name, _require_non_empty_str(getattr(self, name), name)
            )

        if not isinstance(self.structural_status, ConstitutionPackageValidationStatus):
            raise TypeError(
                "structural_status must be a ConstitutionPackageValidationStatus, "
                f"got {type(self.structural_status).__name__}"
            )
        if self.issuer_authority_status is not None and not isinstance(
            self.issuer_authority_status, AuthorityStatus
        ):
            raise TypeError(
                "issuer_authority_status must be an AuthorityStatus, "
                f"got {type(self.issuer_authority_status).__name__}"
            )
        for name in _PACKAGE_STATUS_AXES:
            value = getattr(self, name)
            if value is not None and not isinstance(
                value, ConstitutionPackageValidationStatus
            ):
                raise TypeError(
                    f"{name} must be a ConstitutionPackageValidationStatus, "
                    f"got {type(value).__name__}"
                )
        if self.trust_status is not None and not isinstance(
            self.trust_status, TrustResultStatus
        ):
            raise TypeError(
                "trust_status must be a TrustResultStatus, "
                f"got {type(self.trust_status).__name__}"
            )

        object.__setattr__(
            self,
            "authority_statuses",
            _freeze_object_tuple(
                self.authority_statuses, AuthorityStatus, "authority_statuses"
            ),
        )
        object.__setattr__(
            self,
            "matched_authority_results",
            _freeze_object_tuple(
                self.matched_authority_results,
                AuthorityResolutionResult,
                "matched_authority_results",
            ),
        )
        object.__setattr__(
            self,
            "matched_attestation_results",
            _freeze_object_tuple(
                self.matched_attestation_results,
                AttestationValidationResult,
                "matched_attestation_results",
            ),
        )
        object.__setattr__(
            self,
            "matched_trust_results",
            _freeze_object_tuple(
                self.matched_trust_results,
                TrustEvaluationResult,
                "matched_trust_results",
            ),
        )
        object.__setattr__(
            self,
            "signature_verification_results",
            _freeze_object_tuple(
                self.signature_verification_results,
                RuntimeResult,
                "signature_verification_results",
            ),
        )

        if self.canonicalization_result is not None and not isinstance(
            self.canonicalization_result, RuntimeResult
        ):
            raise TypeError(
                "canonicalization_result must be a RuntimeResult, "
                f"got {type(self.canonicalization_result).__name__}"
            )
        if self.crl_rule_set_validation_result is not None and not isinstance(
            self.crl_rule_set_validation_result, RuntimeResult
        ):
            raise TypeError(
                "crl_rule_set_validation_result must be a RuntimeResult, "
                f"got {type(self.crl_rule_set_validation_result).__name__}"
            )

        for name in _REQUIREMENT_TOKEN_FIELDS:
            object.__setattr__(self, name, _freeze_str_tuple(getattr(self, name), name))
        object.__setattr__(
            self,
            "reasons",
            _freeze_object_tuple(
                self.reasons, ConstitutionPackageValidationReason, "reasons"
            ),
        )
        object.__setattr__(
            self,
            "errors",
            _freeze_object_tuple(self.errors, RuntimeErrorDetail, "errors"),
        )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    @staticmethod
    def _status_value(status: Enum | None) -> str | None:
        return None if status is None else status.value

    def to_dict(self) -> dict[str, Any]:
        return {
            "validation_id": self.validation_id,
            "trace_id": self.trace_id,
            "package_id": self.package_id,
            "package_version": self.package_version,
            "structural_status": self.structural_status.value,
            "issuer_authority_status": self._status_value(self.issuer_authority_status),
            "authority_statuses": [status.value for status in self.authority_statuses],
            "attestation_status": self._status_value(self.attestation_status),
            "trust_status": self._status_value(self.trust_status),
            "signature_status": self._status_value(self.signature_status),
            "canonicalization_status": self._status_value(self.canonicalization_status),
            "crl_material_status": self._status_value(self.crl_material_status),
            "boundary_status": self._status_value(self.boundary_status),
            "constraint_status": self._status_value(self.constraint_status),
            "matched_authority_results": [
                result.to_dict() for result in self.matched_authority_results
            ],
            "matched_attestation_results": [
                result.to_dict() for result in self.matched_attestation_results
            ],
            "matched_trust_results": [
                result.to_dict() for result in self.matched_trust_results
            ],
            "signature_verification_results": [
                result.to_dict() for result in self.signature_verification_results
            ],
            "canonicalization_result": (
                None
                if self.canonicalization_result is None
                else self.canonicalization_result.to_dict()
            ),
            "crl_rule_set_validation_result": (
                None
                if self.crl_rule_set_validation_result is None
                else self.crl_rule_set_validation_result.to_dict()
            ),
            "satisfied_requirements": list(self.satisfied_requirements),
            "unsatisfied_requirements": list(self.unsatisfied_requirements),
            "unresolved_requirements": list(self.unresolved_requirements),
            "reasons": [reason.to_dict() for reason in self.reasons],
            "errors": [error.to_dict() for error in self.errors],
            "metadata": dict(self.metadata),
        }
