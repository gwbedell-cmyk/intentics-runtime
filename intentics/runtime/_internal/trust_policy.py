"""Private definition of the RFC-0010 trust policy object model.

This module defines **descriptive, typed structures for trust policies** - the
inputs a *future* trust-policy evaluator will consume. It models policy data only:
it **evaluates nothing**. Nothing here computes ``trusted`` / ``not_trusted`` /
``indeterminate``, combines trust results, applies trust precedence, resolves a
trust anchor, validates an attestation, resolves authority, verifies a signature,
evaluates a package, or makes any decision.

**RFC-0010 framing.** Trust policy is a **separate layer** from authority,
attestation lifecycle, signature verification, and decisioning. A trust policy
*describes what kinds of attestation material may be trusted under stated
constraints*; it is not authority, not attestation validation, not signature
verification, and not authorization. Nothing is trusted by default, and the mere
existence of a (even structurally valid) policy is not itself trust.

**Three constraint families (modeled, never evaluated).**

* **Closed accepted filters** - ``accepted_purposes`` / ``accepted_jurisdictions`` /
  ``accepted_subject_types`` / ``accepted_claim_types`` / ``accepted_scopes``. A
  future evaluator treats a *present* value outside a supplied filter as
  ``not_trusted``.
* **Positive trust grants** - ``trusted_issuers`` / ``trusted_attestors`` /
  ``trusted_authority_references`` / ``trust_anchors``. A future evaluator treats the
  *absence* of a positive grant as ``indeterminate`` (never ``not_trusted``): grants
  and filters are asymmetric.
* **Required material** - a :class:`TrustPolicyRequirementSet`. A future evaluator
  treats required-but-missing/unresolved material as ``indeterminate`` and
  required-but-present-and-failing material as ``not_trusted``.

**Empty vs. missing optional collections (documented for the evaluator, not
evaluated here).** ``None`` means *the policy does not constrain / asserts nothing
from* that category. An empty tuple means *supplied but with no members* - for an
accepted filter, "no accepted values"; for a positive grant, "no grants in this
category". The two are preserved distinctly (``None`` is never coerced to ``()``).

**Deferred (RFC-0010).** Negative trust anchors, deny lists, explicit distrust
records, multi-policy composition, and any policy *lifecycle* status are **not**
modeled here. A structurally valid policy is not thereby "active" or "trusted".

This is a private module. Consumers must import these types through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import Any

from intentics.runtime._internal.attestation import (
    AttestationClaimType,
    AttestationSubjectType,
)
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _freeze_str_tuple,
    _require_non_empty_str,
)


@dataclass(frozen=True, slots=True)
class TrustAnchorReference:
    """An opaque reference to a trust anchor (RFC-0010 positive trust grant).

    ``anchor_id`` is an opaque locator for a root of trust; ``anchor_type`` is an
    optional opaque kind. This module resolves, dereferences, and validates nothing
    about the referenced anchor - a reference's presence is **not** a computed trust
    result. Negative/deny anchors are deferred and are not modeled.
    """

    anchor_id: str
    anchor_type: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "anchor_id", _require_non_empty_str(self.anchor_id, "anchor_id")
        )
        if self.anchor_type is not None:
            object.__setattr__(
                self,
                "anchor_type",
                _require_non_empty_str(self.anchor_type, "anchor_type"),
            )

    def to_dict(self) -> dict[str, Any]:
        return {"anchor_id": self.anchor_id, "anchor_type": self.anchor_type}


@dataclass(frozen=True, slots=True)
class TrustPolicyRequirementSet:
    """The required-material constraints of a trust policy (RFC-0010).

    Each flag declares that a future evaluator must find the named material. This
    set only *declares* the requirements; it evaluates none of them. For the future
    evaluator: a required-but-missing/unresolved item will yield ``indeterminate``,
    and a required-but-present-and-failing item will yield ``not_trusted``. All flags
    default to ``False`` (not required).
    """

    require_signature_verification: bool = False
    require_attestor_authority: bool = False
    require_active_lifecycle: bool = False
    require_structural_validity: bool = False
    require_declared_purpose: bool = False
    require_declared_jurisdiction: bool = False

    def __post_init__(self) -> None:
        for name in (
            "require_signature_verification",
            "require_attestor_authority",
            "require_active_lifecycle",
            "require_structural_validity",
            "require_declared_purpose",
            "require_declared_jurisdiction",
        ):
            value = getattr(self, name)
            if not isinstance(value, bool):
                raise TypeError(f"{name} must be a bool, got {type(value).__name__}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "require_signature_verification": self.require_signature_verification,
            "require_attestor_authority": self.require_attestor_authority,
            "require_active_lifecycle": self.require_active_lifecycle,
            "require_structural_validity": self.require_structural_validity,
            "require_declared_purpose": self.require_declared_purpose,
            "require_declared_jurisdiction": self.require_declared_jurisdiction,
        }


def _optional_str_tuple(value: object, field_name: str) -> tuple[str, ...] | None:
    """Freeze an optional string sequence, preserving ``None`` (missing) vs ``()``."""
    if value is None:
        return None
    return _freeze_str_tuple(value, field_name)


def _optional_object_tuple(
    value: object, item_type: type[Any], field_name: str
) -> tuple[Any, ...] | None:
    """Freeze an optional typed sequence, preserving ``None`` (missing) vs ``()``."""
    if value is None:
        return None
    return _freeze_object_tuple(value, item_type, field_name)


@dataclass(frozen=True, slots=True)
class TrustPolicy:
    """A descriptive RFC-0010 trust policy - a constitutional input, not a verdict.

    A trust policy names an identity (``policy_id`` + ``policy_version``), a required
    ``declared_purpose`` and optional ``declared_jurisdiction``, and three families
    of optional constraints: closed accepted filters (``accepted_*``), positive trust
    grants (``trusted_*`` / ``trust_anchors``), and required material
    (``requirements``). It carries policy data only and computes no trust outcome.

    Identity is ``(policy_id, policy_version)`` (see :attr:`identity`). An optional
    collection left as ``None`` is *unconstrained / no assertion*; an empty tuple is
    *supplied but empty* - the two are preserved distinctly (see the module
    docstring). ``metadata`` is optional descriptive string-to-string data.
    """

    policy_id: str
    policy_version: str
    declared_purpose: str
    declared_jurisdiction: str | None = None
    accepted_purposes: Sequence[str] | None = None
    accepted_jurisdictions: Sequence[str] | None = None
    accepted_subject_types: Sequence[AttestationSubjectType] | None = None
    accepted_claim_types: Sequence[AttestationClaimType] | None = None
    accepted_scopes: Sequence[str] | None = None
    trusted_issuers: Sequence[str] | None = None
    trusted_attestors: Sequence[str] | None = None
    trusted_authority_references: Sequence[str] | None = None
    trust_anchors: Sequence[TrustAnchorReference] | None = None
    requirements: TrustPolicyRequirementSet | None = None
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "policy_id", _require_non_empty_str(self.policy_id, "policy_id")
        )
        object.__setattr__(
            self,
            "policy_version",
            _require_non_empty_str(self.policy_version, "policy_version"),
        )
        object.__setattr__(
            self,
            "declared_purpose",
            _require_non_empty_str(self.declared_purpose, "declared_purpose"),
        )
        if self.declared_jurisdiction is not None:
            object.__setattr__(
                self,
                "declared_jurisdiction",
                _require_non_empty_str(
                    self.declared_jurisdiction, "declared_jurisdiction"
                ),
            )

        # Closed accepted filters - each optional; None (unconstrained) preserved.
        object.__setattr__(
            self,
            "accepted_purposes",
            _optional_str_tuple(self.accepted_purposes, "accepted_purposes"),
        )
        object.__setattr__(
            self,
            "accepted_jurisdictions",
            _optional_str_tuple(self.accepted_jurisdictions, "accepted_jurisdictions"),
        )
        object.__setattr__(
            self,
            "accepted_subject_types",
            _optional_object_tuple(
                self.accepted_subject_types,
                AttestationSubjectType,
                "accepted_subject_types",
            ),
        )
        object.__setattr__(
            self,
            "accepted_claim_types",
            _optional_object_tuple(
                self.accepted_claim_types,
                AttestationClaimType,
                "accepted_claim_types",
            ),
        )
        object.__setattr__(
            self,
            "accepted_scopes",
            _optional_str_tuple(self.accepted_scopes, "accepted_scopes"),
        )

        # Positive trust grants - each optional; None (no assertion) preserved.
        object.__setattr__(
            self,
            "trusted_issuers",
            _optional_str_tuple(self.trusted_issuers, "trusted_issuers"),
        )
        object.__setattr__(
            self,
            "trusted_attestors",
            _optional_str_tuple(self.trusted_attestors, "trusted_attestors"),
        )
        object.__setattr__(
            self,
            "trusted_authority_references",
            _optional_str_tuple(
                self.trusted_authority_references, "trusted_authority_references"
            ),
        )
        object.__setattr__(
            self,
            "trust_anchors",
            _optional_object_tuple(
                self.trust_anchors, TrustAnchorReference, "trust_anchors"
            ),
        )

        if self.requirements is not None and not isinstance(
            self.requirements, TrustPolicyRequirementSet
        ):
            raise TypeError(
                "requirements must be a TrustPolicyRequirementSet, "
                f"got {type(self.requirements).__name__}"
            )

        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    @property
    def identity(self) -> tuple[str, str]:
        """The policy's identity: ``(policy_id, policy_version)``."""
        return (self.policy_id, self.policy_version)

    def to_dict(self) -> dict[str, Any]:
        def _enum_list(
            values: Sequence[Any] | None,
        ) -> list[str] | None:
            return None if values is None else [value.value for value in values]

        def _str_list(values: Sequence[str] | None) -> list[str] | None:
            return None if values is None else list(values)

        return {
            "policy_id": self.policy_id,
            "policy_version": self.policy_version,
            "declared_purpose": self.declared_purpose,
            "declared_jurisdiction": self.declared_jurisdiction,
            "accepted_purposes": _str_list(self.accepted_purposes),
            "accepted_jurisdictions": _str_list(self.accepted_jurisdictions),
            "accepted_subject_types": _enum_list(self.accepted_subject_types),
            "accepted_claim_types": _enum_list(self.accepted_claim_types),
            "accepted_scopes": _str_list(self.accepted_scopes),
            "trusted_issuers": _str_list(self.trusted_issuers),
            "trusted_attestors": _str_list(self.trusted_attestors),
            "trusted_authority_references": _str_list(
                self.trusted_authority_references
            ),
            "trust_anchors": (
                None
                if self.trust_anchors is None
                else [anchor.to_dict() for anchor in self.trust_anchors]
            ),
            "requirements": (
                None if self.requirements is None else self.requirements.to_dict()
            ),
            "metadata": dict(self.metadata),
        }
