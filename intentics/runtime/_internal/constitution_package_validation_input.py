"""Private definition of the constitution package validation input.

This module defines a **typed, immutable, closed** input object that a *future*
constitution-package validator may consume: :class:`ConstitutionPackageValidationInput`.
It pins down the exact package-validation question being asked - the
:class:`ConstitutionPackage` under consideration, the declared purpose it is scoped to,
and the optional *expected* identity/issuer the caller wants checked - together with the
optional **supporting material** explicitly admitted for that question (already-computed
authority / attestation / trust / signature / canonicalization / CRL results).

**Closed input, by construction.** Like the attestation validation input (Sprint 38) and
the trust evaluation input (Sprint 44), this object is the *only* thing a package
validator is meant to read. It performs **no** external calls, **no** registry access
(``ConstitutionPackageRegistry`` / ``AuthorityRecordRegistry`` / ``AttestationRegistry``
/ ``TrustPolicyRegistry``), **no** query (``ConstitutionPackageQuery``), **no** resolver
/ validator / evaluator call, **no** network/filesystem access, and **no** clock access,
and carries **no** hidden context. It admits only what the caller supplies and infers
nothing from missing data: an absent optional field is simply absent, never guessed.

**Input, not answer.** This object does not validate a package. It does **not** check
the package's ``package_id`` / ``package_version`` against ``expected_package_id`` /
``expected_package_version``, does **not** check the package's ``issuer_reference``
against ``expected_issuer_reference``, does **not** enforce boundary/constraint
identifier uniqueness (RFC-0008 §32, deferred), does **not** evaluate boundaries or
constraints, does **not** resolve the issuer / authority / attestation / trust-policy /
signature references or the ``crl_rule_set_reference``, does **not** load or evaluate a
CRL rule set, does **not** canonicalize the package or generate a digest/manifest/
signature, does **not** verify a signature, validate an attestation, evaluate a trust
policy, resolve authority, or make any decision. It **preserves** the package, the
expected fields, and every supporting result verbatim, in order, without selecting,
combining, interpreting, resolving, or mutating them.

**Pre-computed material is data.** ``issuer_authority_result`` (an
:class:`AuthorityResolutionResult`), ``authority_resolution_results``,
``attestation_validation_results``, ``trust_evaluation_results``,
``signature_verification_results`` / ``canonicalization_result`` /
``crl_rule_set_validation_result`` (each an already-computed :class:`RuntimeResult`,
since no dedicated result type exists for those layers yet) are outcomes produced by
*other* layers and passed in as input; carrying them resolves nothing, validates
nothing, verifies nothing, canonicalizes nothing, and evaluates no CRL rule. Their
presence is not validation, trust, authority, signature verification, canonicalization,
or authorization.

Time is data. ``reference_time`` is an *optional* as-of instant supplied by the caller
(RFC-0008 does not require it); if present it must be timezone-aware. The Runtime never
calls the clock to fill it, and this sprint computes nothing from it.

This is a private module. Consumers must import the validation input through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import datetime
from typing import Any

from intentics.runtime._internal.attestation_validation_result import (
    AttestationValidationResult,
)
from intentics.runtime._internal.authority_resolution_result import (
    AuthorityResolutionResult,
)
from intentics.runtime._internal.constitution_package import ConstitutionPackage
from intentics.runtime._internal.result import RuntimeResult
from intentics.runtime._internal.trust_evaluation_result import TrustEvaluationResult
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _require_aware_datetime,
    _require_non_empty_str,
)

# Optional opaque string fields (validated non-empty only when present).
_OPTIONAL_STR_FIELDS = (
    "declared_jurisdiction",
    "expected_package_id",
    "expected_package_version",
    "expected_issuer_reference",
)


@dataclass(frozen=True, slots=True)
class ConstitutionPackageValidationInput:
    """An immutable, closed input describing one package-validation question.

    It binds the :class:`ConstitutionPackage` under consideration to the declared
    purpose the question is scoped to, plus the optional *expected* identity/issuer to
    check later and the optional supporting material admitted for it. It is typed and
    structurally validated; it validates no package, checks no expected-field
    consistency, resolves nothing, evaluates nothing, and makes no decision.

    Required fields:

    * ``validation_id`` - stable identifier of this package-validation question.
    * ``trace_id`` - the request/trace identifier this question belongs to.
    * ``constitution_package`` - the :class:`ConstitutionPackage` under consideration
      (preserved verbatim, never validated beyond structural construction, not mutated).
    * ``declared_purpose`` - the purpose the validation is scoped to.

    Optional expected fields (carried, never checked against the package this sprint):

    * ``declared_jurisdiction`` - optional jurisdiction token.
    * ``expected_package_id`` / ``expected_package_version`` - optional identity the
      caller expects; **not** compared to the package's own identity here.
    * ``expected_issuer_reference`` - optional opaque expected issuer principal locator;
      **not** compared to the package's ``issuer_reference`` here.

    Optional supporting material (already-computed outcomes; admitted material only):

    * ``issuer_authority_result`` - optional :class:`AuthorityResolutionResult` for the
      issuer, preserved without resolution or interpretation.
    * ``authority_resolution_results`` - optional :class:`AuthorityResolutionResult`
      objects, preserved verbatim and in order, never selected/combined/interpreted.
    * ``attestation_validation_results`` - optional :class:`AttestationValidationResult`
      objects, preserved verbatim and in order, never validated or interpreted.
    * ``trust_evaluation_results`` - optional :class:`TrustEvaluationResult` objects,
      preserved verbatim and in order, never evaluated or interpreted.
    * ``signature_verification_results`` - optional already-computed
      :class:`RuntimeResult` objects reporting prior signature verifications (not
      performed here).
    * ``canonicalization_result`` - optional already-computed :class:`RuntimeResult` for
      a prior canonicalization (not performed here).
    * ``crl_rule_set_validation_result`` - optional already-computed
      :class:`RuntimeResult` for a prior CRL rule-set validation (not performed here).
    * ``reference_time`` - optional as-of instant; if present it must be timezone-aware.
      Input data only - never sourced from a clock.
    * ``metadata`` - optional descriptive string-to-string metadata.

    Duplicate supporting material is **preserved**: every result sequence keeps its
    order and its duplicates; nothing is deduplicated, selected, or combined. The object
    is
    *closed*: it reads only these supplied values and never consults a registry, query,
    resolver, validator, evaluator, the network, the filesystem, a clock, or any ambient
    context.
    """

    validation_id: str
    trace_id: str
    constitution_package: ConstitutionPackage
    declared_purpose: str
    declared_jurisdiction: str | None = None
    expected_package_id: str | None = None
    expected_package_version: str | None = None
    expected_issuer_reference: str | None = None
    issuer_authority_result: AuthorityResolutionResult | None = None
    authority_resolution_results: Sequence[AuthorityResolutionResult] = ()
    attestation_validation_results: Sequence[AttestationValidationResult] = ()
    trust_evaluation_results: Sequence[TrustEvaluationResult] = ()
    signature_verification_results: Sequence[RuntimeResult] = ()
    canonicalization_result: RuntimeResult | None = None
    crl_rule_set_validation_result: RuntimeResult | None = None
    reference_time: datetime | None = None
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        for name in ("validation_id", "trace_id", "declared_purpose"):
            object.__setattr__(
                self, name, _require_non_empty_str(getattr(self, name), name)
            )
        if not isinstance(self.constitution_package, ConstitutionPackage):
            raise TypeError(
                "constitution_package must be a ConstitutionPackage, "
                f"got {type(self.constitution_package).__name__}"
            )
        for name in _OPTIONAL_STR_FIELDS:
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _require_non_empty_str(value, name))

        if self.issuer_authority_result is not None and not isinstance(
            self.issuer_authority_result, AuthorityResolutionResult
        ):
            raise TypeError(
                "issuer_authority_result must be an AuthorityResolutionResult, "
                f"got {type(self.issuer_authority_result).__name__}"
            )

        # Preserve every supporting result sequence verbatim and in order: no
        # deduplication, selection, or combination - duplicates are kept.
        object.__setattr__(
            self,
            "authority_resolution_results",
            _freeze_object_tuple(
                self.authority_resolution_results,
                AuthorityResolutionResult,
                "authority_resolution_results",
            ),
        )
        object.__setattr__(
            self,
            "attestation_validation_results",
            _freeze_object_tuple(
                self.attestation_validation_results,
                AttestationValidationResult,
                "attestation_validation_results",
            ),
        )
        object.__setattr__(
            self,
            "trust_evaluation_results",
            _freeze_object_tuple(
                self.trust_evaluation_results,
                TrustEvaluationResult,
                "trust_evaluation_results",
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
        if self.reference_time is not None:
            _require_aware_datetime(self.reference_time, "reference_time")
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "validation_id": self.validation_id,
            "trace_id": self.trace_id,
            "constitution_package": self.constitution_package.to_dict(),
            "declared_purpose": self.declared_purpose,
            "declared_jurisdiction": self.declared_jurisdiction,
            "expected_package_id": self.expected_package_id,
            "expected_package_version": self.expected_package_version,
            "expected_issuer_reference": self.expected_issuer_reference,
            "issuer_authority_result": (
                None
                if self.issuer_authority_result is None
                else self.issuer_authority_result.to_dict()
            ),
            "authority_resolution_results": [
                result.to_dict() for result in self.authority_resolution_results
            ],
            "attestation_validation_results": [
                result.to_dict() for result in self.attestation_validation_results
            ],
            "trust_evaluation_results": [
                result.to_dict() for result in self.trust_evaluation_results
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
            "reference_time": (
                None if self.reference_time is None else self.reference_time.isoformat()
            ),
            "metadata": dict(self.metadata),
        }
