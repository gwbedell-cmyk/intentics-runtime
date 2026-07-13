"""Private definition of the RFC-0003 constitution object model.

This module defines **descriptive, typed structures for a constitution** - the
immutable, versioned normative framework that binds evaluation meaning to a shared
identifier vocabulary. It models constitution *structure* (RFC-0003 §3, the abstract
syntax) only: it **evaluates nothing**. Nothing here draws a constitutional verdict,
evaluates a constraint/boundary/requirement, reads an evaluation input, resolves an
observation, renders a verifier determination, computes a score, or makes any decision
(RFC-0003 §2.4, §4, §7, INV-7). The **evaluation semantics** (RFC-0003 §4) and the
verifier's determinations and ``μ``/``ξ`` scores belong to a later layer; this object
model carries the conditions, not their adjudication.

**RFC-0003 framing.** A constitution is an immutable, versioned, self-contained
normative framework naming an identity (``identifier`` + ``version``) and declaring,
over a shared identifier vocabulary, its **constraints** (positive requirements -
"this must hold"), **boundaries** (limits on the scope of authority a demand may claim -
"authority may not exceed this"), and **requirements** (declared obligations that
specific testimony/evidence types be present and integral), plus optional non-normative
``metadata``. It is evaluated over a *closed world* (RFC-0003 §4.1, RFC-0002 INV-9): it
observes nothing on its own.

**The rule is opaque.** Each constraint and boundary carries a ``rule`` - the evaluable
predicate - expressed in the constitutional language's **concrete syntax**, which
RFC-0003 deliberately defers (OQ-1, "the single largest deferred decision"). This model
carries that rule **verbatim as an opaque string**: it is never parsed, compiled,
validated for grammar, or evaluated here. Preserving the rule text without interpreting
it keeps RC-1…RC-4 (totality, determinism, purity, honest indeterminacy) a property of a
*future* evaluator, not of this representation.

**Weights are scoring inputs, not verdict inputs.** A constraint, boundary, or
requirement MAY declare an optional non-negative ``weight`` (a
:class:`ConstitutionWeight` exact rational, default ``1``). Per RFC-0003 OQ-9 (resolved
by RFC-0004), weights are used **only** by a future verifier's ``μ``/``ξ`` scoring and
**MUST NOT** affect the three-valued constitutional verdict, which is unweighted. The
weight domain is an **exact rational** (not a binary ``float``) so the scores it feeds
can be computed deterministically as exact rationals (RFC-0004 §6.5 erratum). This model
carries the weight; it computes no score with it.

**Identity is exact.** A constitution is named by ``(identifier, version)`` (see
:attr:`Constitution.identity`) and pinned by content address; a verifier evaluates the
**exact** referenced version and never silently substitutes another (RFC-0003
VS-1/VS-3). This model records the identity descriptively; it resolves, canonicalizes,
and content-addresses nothing.

**Represent-only; validation is a later layer.** Identifier uniqueness (RFC-0003 INV-6:
constraint and boundary identifiers unique within a constitution) and any other
structural validation are the job of a later constitution-validation component; this
object model carries the declared components **verbatim, without rejecting duplicates**,
exactly as the RFC-0008 constitution-package object model defers duplicate-identifier
detection to its validator. Construction checks only that individual fields are
well-formed (present non-empty strings; well-typed components; a valid weight).

This is a private module. Consumers must import these types through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from math import gcd
from typing import Any

from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _require_field,
    _require_mapping,
    _require_non_empty_str,
    _require_sequence,
)


@dataclass(frozen=True, slots=True)
class ConstitutionWeight:
    """An exact non-negative rational weight as a reduced fraction (RFC-0003, erratum).

    RFC-0003 originally typed a component ``weight`` as an unrestricted real number
    (default ``1``). RFC-0004 §6.5 requires the ``μ``/``ξ`` scores those weights feed to
    be **exact rationals** computed deterministically, which an unrestricted binary
    ``float`` cannot provide. This value object is the corrected weight domain: a
    reduced fraction ``{num, den}`` with ``den > 0``, ``gcd(num, den) = 1``, and
    ``num >= 0`` (a weight is unbounded above, unlike a ``[0, 1]`` score). ``1`` is
    ``{num: 1, den: 1}`` and ``0`` is ``{num: 0, den: 1}``. It stores an exact rational
    and validates it structurally; it performs no scoring arithmetic and computes no
    verdict (weights are inert with respect to the verdict, RFC-0003 §4.4).
    """

    num: int
    den: int = 1

    def __post_init__(self) -> None:
        for name in ("num", "den"):
            value = getattr(self, name)
            # bool is a subclass of int; a boolean is not a numerator/denominator.
            if not isinstance(value, int) or isinstance(value, bool):
                raise TypeError(f"{name} must be an int, got {type(value).__name__}")
        if self.den <= 0:
            raise ValueError(f"den must be positive, got {self.den}")
        if self.num < 0:
            raise ValueError(f"num must be non-negative, got {self.num}")
        if gcd(self.num, self.den) != 1:
            raise ValueError(
                f"weight must be a reduced fraction, got {self.num}/{self.den}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {"num": self.num, "den": self.den}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstitutionWeight:
        """Reconstruct a weight from its exact ``{num, den}`` canonical form (strict).

        Rejects any key other than ``num``/``den`` and any non-integer numerator or
        denominator; there is **no** float acceptance - a binary float is not part of
        the constitutional weight domain.
        """
        data = _require_mapping(data, cls.__name__)
        _reject_unknown_keys(data, {"num", "den"}, cls.__name__)
        return cls(
            num=_require_field(data, "num", cls.__name__),
            den=_require_field(data, "den", cls.__name__),
        )


# Absent a declared weight, each component has weight 1 (RFC-0003 OQ-9 / §6.5 erratum).
_DEFAULT_WEIGHT = ConstitutionWeight(num=1, den=1)


def _reject_unknown_keys(
    data: Mapping[str, Any], allowed: set[str], context: str
) -> None:
    """Reject any key outside ``allowed`` (strict closed-schema deserialization)."""
    unknown = set(data) - allowed
    if unknown:
        raise ValueError(
            f"{context} has unknown field(s): {', '.join(sorted(unknown))}"
        )


def _require_weight(value: object, field_name: str) -> ConstitutionWeight:
    """Require ``value`` to be an exact :class:`ConstitutionWeight`; otherwise raise.

    The weight domain is the exact-rational :class:`ConstitutionWeight`, not a binary
    ``float`` (RFC-0003 §6.5 erratum). An integer weight ``n`` is written as the exact
    rational shorthand ``ConstitutionWeight(n)`` (``den`` defaults to ``1``).
    """
    if not isinstance(value, ConstitutionWeight):
        raise TypeError(
            f"{field_name} must be a ConstitutionWeight, got {type(value).__name__}"
        )
    return value


def _weight_from_dict(data: Mapping[str, Any]) -> ConstitutionWeight:
    """Read an optional serialized ``weight`` object, defaulting to weight ``1``."""
    if "weight" not in data:
        return _DEFAULT_WEIGHT
    return ConstitutionWeight.from_dict(data["weight"])


@dataclass(frozen=True, slots=True)
class ConstitutionConstraint:
    """A positive requirement declared by a Constitution (RFC-0003 §3.2).

    A constraint asserts something that must be true ("this must hold"). It carries a
    unique ``identifier`` (the token an NAct's
    ``authority_demand.constraint_identifiers`` references, RFC-0001 D-7), a
    human-readable ``description``, an opaque ``rule`` (the evaluable predicate in the
    constitutional language's concrete syntax, RFC-0003 OQ-1 - carried verbatim, never
    parsed or evaluated), and an optional non-negative ``weight`` (default ``1.0``, used
    only by a future verifier's scoring and never affecting the verdict, OQ-9). It is
    descriptive: this model evaluates it to nothing. Its outcome vocabulary under a
    future evaluator is *satisfied* / *violated* / *indeterminate*.
    """

    identifier: str
    rule: str
    description: str = ""
    weight: ConstitutionWeight = _DEFAULT_WEIGHT

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identifier", _require_non_empty_str(self.identifier, "identifier")
        )
        object.__setattr__(self, "rule", _require_non_empty_str(self.rule, "rule"))
        if not isinstance(self.description, str):
            raise TypeError(
                f"description must be a str, got {type(self.description).__name__}"
            )
        object.__setattr__(self, "weight", _require_weight(self.weight, "weight"))

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "description": self.description,
            "rule": self.rule,
            "weight": self.weight.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstitutionConstraint:
        """Reconstruct a constraint from its serialized form (strict closed schema)."""
        data = _require_mapping(data, cls.__name__)
        _reject_unknown_keys(
            data, {"identifier", "description", "rule", "weight"}, cls.__name__
        )
        return cls(
            identifier=_require_field(data, "identifier", cls.__name__),
            rule=_require_field(data, "rule", cls.__name__),
            description=data.get("description", ""),
            weight=_weight_from_dict(data),
        )


@dataclass(frozen=True, slots=True)
class ConstitutionBoundary:
    """A limit on the scope of authority declared by a Constitution (RFC-0003 §3.3).

    A boundary caps what may be granted ("authority may not exceed this"). It carries a
    unique ``identifier`` (referenced by an NAct's
    ``authority_demand.boundary_identifiers``), a human-readable ``description``, an
    opaque ``rule`` (the evaluable predicate, concrete syntax deferred per OQ-1 -
    carried verbatim, never parsed or evaluated), and an optional non-negative
    ``weight`` (default ``1.0``, verifier-scoring only, OQ-9). A boundary is a construct
    **distinct** from a constraint (RFC-0003 OQ-8): a constraint asserts something must
    be true; a boundary caps what may be granted. It groups no constraints. Its outcome
    vocabulary under a future evaluator is *within* / *exceeded* / *indeterminate*.
    """

    identifier: str
    rule: str
    description: str = ""
    weight: ConstitutionWeight = _DEFAULT_WEIGHT

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identifier", _require_non_empty_str(self.identifier, "identifier")
        )
        object.__setattr__(self, "rule", _require_non_empty_str(self.rule, "rule"))
        if not isinstance(self.description, str):
            raise TypeError(
                f"description must be a str, got {type(self.description).__name__}"
            )
        object.__setattr__(self, "weight", _require_weight(self.weight, "weight"))

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "description": self.description,
            "rule": self.rule,
            "weight": self.weight.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstitutionBoundary:
        """Reconstruct a boundary from its serialized form (strict closed schema)."""
        data = _require_mapping(data, cls.__name__)
        _reject_unknown_keys(
            data, {"identifier", "description", "rule", "weight"}, cls.__name__
        )
        return cls(
            identifier=_require_field(data, "identifier", cls.__name__),
            rule=_require_field(data, "rule", cls.__name__),
            description=data.get("description", ""),
            weight=_weight_from_dict(data),
        )


@dataclass(frozen=True, slots=True)
class ConstitutionRequirement:
    """A required testimony/evidence type declared by a Constitution (RFC-0003 §3.4).

    A requirement names a testimony or evidence ``evidence_type`` that MUST be present
    and integrity-valid (as an observation admitted by the LegitimacyContext, RFC-0002
    §4.2.5-4.2.6) for a demand to be granted (RFC-0001 D-6). The type taxonomy - how
    types are named, namespaced, versioned, and matched - is deferred (RFC-0003 OQ-3),
    so ``evidence_type`` is an opaque token here. It also carries an optional
    non-negative ``weight`` (default ``1.0``, verifier-scoring only, OQ-9). Descriptive
    only: it resolves and validates no observation. Its outcome vocabulary under a
    future evaluator is *met* / *unmet* / *indeterminate*.
    """

    evidence_type: str
    weight: ConstitutionWeight = _DEFAULT_WEIGHT

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "evidence_type",
            _require_non_empty_str(self.evidence_type, "evidence_type"),
        )
        object.__setattr__(self, "weight", _require_weight(self.weight, "weight"))

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_type": self.evidence_type,
            "weight": self.weight.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstitutionRequirement:
        """Reconstruct a requirement from its serialized form (strict closed schema)."""
        data = _require_mapping(data, cls.__name__)
        _reject_unknown_keys(data, {"evidence_type", "weight"}, cls.__name__)
        return cls(
            evidence_type=_require_field(data, "evidence_type", cls.__name__),
            weight=_weight_from_dict(data),
        )


@dataclass(frozen=True, slots=True)
class Constitution:
    """An immutable, versioned RFC-0003 constitution - a framework, not a verdict.

    Names an identity (``identifier`` + ``version``, matched exactly - RFC-0003
    VS-1/VS-3, no silent substitution) and declares its components over a shared
    identifier vocabulary: ``constraints`` (positive requirements), ``boundaries``
    (limits on the scope of authority), ``requirements`` (required testimony/evidence
    types), and
    optional non-normative ``metadata`` (which MUST NOT affect a verdict, §3.5). Each
    component collection is explicit but MAY be empty; ``metadata`` is an optional
    string-to-string map.

    Construction checks only that ``identifier`` / ``version`` are present non-empty
    strings and that each component collection holds well-formed objects of the right
    type; it enforces **no** identifier uniqueness (RFC-0003 INV-6) and performs **no**
    other validation - that is a later constitution-validation layer's job, so duplicate
    identifiers are carried, not rejected. It is representation only: it defines the
    conditions of legitimate authority and their identifier vocabulary but evaluates
    nothing, reads no evaluation input, observes nothing, resolves nothing, renders no
    determination or score, holds no state, and makes no decision (RFC-0003 §2.4, §7,
    INV-7).
    """

    identifier: str
    version: str
    constraints: Sequence[ConstitutionConstraint] = ()
    boundaries: Sequence[ConstitutionBoundary] = ()
    requirements: Sequence[ConstitutionRequirement] = ()
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identifier", _require_non_empty_str(self.identifier, "identifier")
        )
        object.__setattr__(
            self, "version", _require_non_empty_str(self.version, "version")
        )
        object.__setattr__(
            self,
            "constraints",
            _freeze_object_tuple(
                self.constraints, ConstitutionConstraint, "constraints"
            ),
        )
        object.__setattr__(
            self,
            "boundaries",
            _freeze_object_tuple(self.boundaries, ConstitutionBoundary, "boundaries"),
        )
        object.__setattr__(
            self,
            "requirements",
            _freeze_object_tuple(
                self.requirements, ConstitutionRequirement, "requirements"
            ),
        )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    @property
    def identity(self) -> tuple[str, str]:
        """The exact ``(identifier, version)`` identity (RFC-0003 §3.1, VS-1)."""
        return (self.identifier, self.version)

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "version": self.version,
            "constraints": [constraint.to_dict() for constraint in self.constraints],
            "boundaries": [boundary.to_dict() for boundary in self.boundaries],
            "requirements": [
                requirement.to_dict() for requirement in self.requirements
            ],
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Constitution:
        """Reconstruct a Constitution from a serialized artifact (strict closed schema).

        This is the exact inverse of :meth:`to_dict`. It reconstructs structure only: it
        rejects unknown fields and malformed components, but **evaluates nothing** - it
        binds no rule, draws no verdict, resolves no observation, and computes no score
        (RFC-0003 §2.4, §7). Reconstruction is not trust: content-integrity verification
        of a resolved artifact against its content address is a separate step (RFC-0002
        INV-5).
        """
        data = _require_mapping(data, cls.__name__)
        _reject_unknown_keys(
            data,
            {
                "identifier",
                "version",
                "constraints",
                "boundaries",
                "requirements",
                "metadata",
            },
            cls.__name__,
        )
        constraints = _require_sequence(
            data.get("constraints", ()), f"{cls.__name__} 'constraints'"
        )
        boundaries = _require_sequence(
            data.get("boundaries", ()), f"{cls.__name__} 'boundaries'"
        )
        requirements = _require_sequence(
            data.get("requirements", ()), f"{cls.__name__} 'requirements'"
        )
        return cls(
            identifier=_require_field(data, "identifier", cls.__name__),
            version=_require_field(data, "version", cls.__name__),
            constraints=[
                ConstitutionConstraint.from_dict(item) for item in constraints
            ],
            boundaries=[ConstitutionBoundary.from_dict(item) for item in boundaries],
            requirements=[
                ConstitutionRequirement.from_dict(item) for item in requirements
            ],
            metadata=data.get("metadata", _EMPTY_STR_MAP),
        )
