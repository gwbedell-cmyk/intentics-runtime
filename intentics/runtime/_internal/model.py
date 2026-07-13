"""Private definitions of the constitutional object model.

These are **descriptive, typed, immutable** structures. They describe the
inputs and boundaries of constitutional computation — who is acting, what
action is contemplated, in what context, and under which boundaries and
constraints. They **decide nothing**.

Explicitly, this module contains NO:

* constitutional decision logic or policy evaluation,
* testimony, evidence validation, scoring, judgment, or escalation,
* compiler, verifier, or runtime-enforcement behaviour.

The only logic here is *structural* validation (required fields and type
integrity) and *explicit* dict-based serialization. Structural validation
checks that an object is well-formed as data; it makes no constitutional
judgement about the object's meaning.

This is a private module. Consumers must import the model through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import Any

from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _freeze_str_tuple,
    _require_field,
    _require_mapping,
    _require_non_empty_str,
    _require_sequence,
)

# ---------------------------------------------------------------------------
# The constitutional object model
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ConstitutionalActor:
    """Describes an entity that may take an action.

    Identity and descriptive attributes only. An actor carries no rights,
    permissions, or authority in this model — those are constitutional
    judgements that do not exist yet.
    """

    identifier: str
    roles: Sequence[str] = ()
    attributes: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identifier", _require_non_empty_str(self.identifier, "identifier")
        )
        object.__setattr__(self, "roles", _freeze_str_tuple(self.roles, "roles"))
        object.__setattr__(
            self, "attributes", _freeze_str_mapping(self.attributes, "attributes")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "roles": list(self.roles),
            "attributes": dict(self.attributes),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstitutionalActor:
        data = _require_mapping(data, cls.__name__)
        return cls(
            identifier=_require_field(data, "identifier", cls.__name__),
            roles=data.get("roles", ()),
            attributes=data.get("attributes", _EMPTY_STR_MAP),
        )


@dataclass(frozen=True, slots=True)
class ConstitutionalAction:
    """Describes an action that an actor may contemplate.

    A name, an optional human-readable description, and opaque descriptive
    parameters. The parameters are never interpreted or executed here.
    """

    identifier: str
    description: str = ""
    parameters: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identifier", _require_non_empty_str(self.identifier, "identifier")
        )
        if not isinstance(self.description, str):
            raise TypeError(
                f"description must be a str, got {type(self.description).__name__}"
            )
        object.__setattr__(
            self, "parameters", _freeze_str_mapping(self.parameters, "parameters")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "description": self.description,
            "parameters": dict(self.parameters),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstitutionalAction:
        data = _require_mapping(data, cls.__name__)
        return cls(
            identifier=_require_field(data, "identifier", cls.__name__),
            description=data.get("description", ""),
            parameters=data.get("parameters", _EMPTY_STR_MAP),
        )


@dataclass(frozen=True, slots=True)
class ConstitutionalContext:
    """Describes the situational context in which a request is made.

    Descriptive contextual attributes only. The context does not influence any
    outcome in this model, because there are no outcomes yet.
    """

    identifier: str
    attributes: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identifier", _require_non_empty_str(self.identifier, "identifier")
        )
        object.__setattr__(
            self, "attributes", _freeze_str_mapping(self.attributes, "attributes")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "attributes": dict(self.attributes),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstitutionalContext:
        data = _require_mapping(data, cls.__name__)
        return cls(
            identifier=_require_field(data, "identifier", cls.__name__),
            attributes=data.get("attributes", _EMPTY_STR_MAP),
        )


@dataclass(frozen=True, slots=True)
class ConstitutionalConstraint:
    """Describes a single named constraint.

    A constraint is a *description* of a boundary condition — an identifier and
    a human-readable description. It is deliberately inert: this model never
    parses, evaluates, or enforces it.
    """

    identifier: str
    description: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identifier", _require_non_empty_str(self.identifier, "identifier")
        )
        if not isinstance(self.description, str):
            raise TypeError(
                f"description must be a str, got {type(self.description).__name__}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {"identifier": self.identifier, "description": self.description}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstitutionalConstraint:
        data = _require_mapping(data, cls.__name__)
        return cls(
            identifier=_require_field(data, "identifier", cls.__name__),
            description=data.get("description", ""),
        )


@dataclass(frozen=True, slots=True)
class ConstitutionalBoundary:
    """Describes a named boundary that groups related constraints.

    A boundary is a descriptive grouping only. It expresses *that* a set of
    constraints belong together; it does not decide whether they are satisfied.
    """

    identifier: str
    description: str = ""
    constraints: Sequence[ConstitutionalConstraint] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identifier", _require_non_empty_str(self.identifier, "identifier")
        )
        if not isinstance(self.description, str):
            raise TypeError(
                f"description must be a str, got {type(self.description).__name__}"
            )
        object.__setattr__(
            self,
            "constraints",
            _freeze_object_tuple(
                self.constraints, ConstitutionalConstraint, "constraints"
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "description": self.description,
            "constraints": [constraint.to_dict() for constraint in self.constraints],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstitutionalBoundary:
        data = _require_mapping(data, cls.__name__)
        raw_constraints = _require_sequence(
            data.get("constraints", ()), f"{cls.__name__} 'constraints'"
        )
        return cls(
            identifier=_require_field(data, "identifier", cls.__name__),
            description=data.get("description", ""),
            constraints=tuple(
                ConstitutionalConstraint.from_dict(item) for item in raw_constraints
            ),
        )


@dataclass(frozen=True, slots=True)
class ConstitutionalRequest:
    """Describes a complete constitutional request.

    A request aggregates the descriptive inputs of constitutional computation:
    an actor, a contemplated action, a context, the boundaries said to apply,
    any standalone constraints, and free-form metadata. It records *what is
    being asked*; it contains no answer. There is no decision, verdict,
    allowance, denial, or score — those do not exist yet.

    Constraints may appear in two descriptive places: grouped inside a
    ``ConstitutionalBoundary`` (via ``boundaries``) or listed directly on the
    request (via ``constraints``) when they do not belong to a named grouping.
    Both are purely descriptive.
    """

    identifier: str
    actor: ConstitutionalActor
    action: ConstitutionalAction
    context: ConstitutionalContext
    boundaries: Sequence[ConstitutionalBoundary] = ()
    constraints: Sequence[ConstitutionalConstraint] = ()
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identifier", _require_non_empty_str(self.identifier, "identifier")
        )
        if not isinstance(self.actor, ConstitutionalActor):
            raise TypeError(
                f"actor must be a ConstitutionalActor, "
                f"got {type(self.actor).__name__}"
            )
        if not isinstance(self.action, ConstitutionalAction):
            raise TypeError(
                f"action must be a ConstitutionalAction, "
                f"got {type(self.action).__name__}"
            )
        if not isinstance(self.context, ConstitutionalContext):
            raise TypeError(
                f"context must be a ConstitutionalContext, "
                f"got {type(self.context).__name__}"
            )
        object.__setattr__(
            self,
            "boundaries",
            _freeze_object_tuple(self.boundaries, ConstitutionalBoundary, "boundaries"),
        )
        object.__setattr__(
            self,
            "constraints",
            _freeze_object_tuple(
                self.constraints, ConstitutionalConstraint, "constraints"
            ),
        )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "actor": self.actor.to_dict(),
            "action": self.action.to_dict(),
            "context": self.context.to_dict(),
            "boundaries": [boundary.to_dict() for boundary in self.boundaries],
            "constraints": [constraint.to_dict() for constraint in self.constraints],
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstitutionalRequest:
        data = _require_mapping(data, cls.__name__)
        raw_boundaries = _require_sequence(
            data.get("boundaries", ()), f"{cls.__name__} 'boundaries'"
        )
        raw_constraints = _require_sequence(
            data.get("constraints", ()), f"{cls.__name__} 'constraints'"
        )
        return cls(
            identifier=_require_field(data, "identifier", cls.__name__),
            actor=ConstitutionalActor.from_dict(
                _require_field(data, "actor", cls.__name__)
            ),
            action=ConstitutionalAction.from_dict(
                _require_field(data, "action", cls.__name__)
            ),
            context=ConstitutionalContext.from_dict(
                _require_field(data, "context", cls.__name__)
            ),
            boundaries=tuple(
                ConstitutionalBoundary.from_dict(item) for item in raw_boundaries
            ),
            constraints=tuple(
                ConstitutionalConstraint.from_dict(item) for item in raw_constraints
            ),
            metadata=data.get("metadata", _EMPTY_STR_MAP),
        )
