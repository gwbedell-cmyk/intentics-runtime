"""Private definition of the constitutional request builder.

This module provides **infrastructural construction only**. The builder offers a
controlled, validated path for assembling a :class:`ConstitutionalRequest` from
its parts, so that applications do not hand-assemble requests in inconsistent
ways.

Building a request is **not** the same as evaluating one. The builder NEVER
evaluates, applies, scores, judges, enforces, verifies, compiles, executes, or
escalates anything. It produces a descriptive request object and stops. It adds
no meaning to the parts it assembles beyond checking that they are structurally
well-formed.

This is a private module. Consumers must import the builder through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping

from intentics.runtime._internal.model import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionalContext,
    ConstitutionalRequest,
)
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_str_mapping,
    _require_non_empty_str,
)


class ConstitutionalRequestBuilder:
    """A minimal, fluent builder for :class:`ConstitutionalRequest` objects.

    Infrastructural construction only — see the module docstring. Chain the
    ``with_*`` and ``add_*`` methods (each returns the builder), then call
    :meth:`build`:

    >>> request = (
    ...     ConstitutionalRequestBuilder()
    ...     .with_actor(actor)
    ...     .with_action(action)
    ...     .with_context(context)
    ...     .build()
    ... )

    ``actor``, ``action`` and ``context`` are required; :meth:`build` raises if
    any is missing. A trace/request identifier is optional — if none is set, one
    is generated. The builder does not evaluate the request it constructs.
    """

    def __init__(self) -> None:
        self._actor: ConstitutionalActor | None = None
        self._action: ConstitutionalAction | None = None
        self._context: ConstitutionalContext | None = None
        self._identifier: str | None = None
        self._boundaries: list[ConstitutionalBoundary] = []
        self._constraints: list[ConstitutionalConstraint] = []
        self._metadata: Mapping[str, str] = _EMPTY_STR_MAP

    def with_actor(self, actor: ConstitutionalActor) -> ConstitutionalRequestBuilder:
        """Set the (required) actor. Raises TypeError on a wrong type."""
        if not isinstance(actor, ConstitutionalActor):
            raise TypeError(
                f"actor must be a ConstitutionalActor, got {type(actor).__name__}"
            )
        self._actor = actor
        return self

    def with_action(self, action: ConstitutionalAction) -> ConstitutionalRequestBuilder:
        """Set the (required) action. Raises TypeError on a wrong type."""
        if not isinstance(action, ConstitutionalAction):
            raise TypeError(
                f"action must be a ConstitutionalAction, got {type(action).__name__}"
            )
        self._action = action
        return self

    def with_context(
        self, context: ConstitutionalContext
    ) -> ConstitutionalRequestBuilder:
        """Set the (required) context. Raises TypeError on a wrong type."""
        if not isinstance(context, ConstitutionalContext):
            raise TypeError(
                f"context must be a ConstitutionalContext, "
                f"got {type(context).__name__}"
            )
        self._context = context
        return self

    def with_identifier(self, identifier: str) -> ConstitutionalRequestBuilder:
        """Set the optional trace/request identifier (must be a non-empty str)."""
        self._identifier = _require_non_empty_str(identifier, "identifier")
        return self

    def add_boundary(
        self, boundary: ConstitutionalBoundary
    ) -> ConstitutionalRequestBuilder:
        """Attach a boundary. Raises TypeError on a wrong type."""
        if not isinstance(boundary, ConstitutionalBoundary):
            raise TypeError(
                f"boundary must be a ConstitutionalBoundary, "
                f"got {type(boundary).__name__}"
            )
        self._boundaries.append(boundary)
        return self

    def add_constraint(
        self, constraint: ConstitutionalConstraint
    ) -> ConstitutionalRequestBuilder:
        """Attach a standalone constraint. Raises TypeError on a wrong type."""
        if not isinstance(constraint, ConstitutionalConstraint):
            raise TypeError(
                f"constraint must be a ConstitutionalConstraint, "
                f"got {type(constraint).__name__}"
            )
        self._constraints.append(constraint)
        return self

    def with_metadata(
        self, metadata: Mapping[str, str]
    ) -> ConstitutionalRequestBuilder:
        """Set the optional metadata (a str-to-str mapping)."""
        self._metadata = _freeze_str_mapping(metadata, "metadata")
        return self

    def build(self) -> ConstitutionalRequest:
        """Assemble the :class:`ConstitutionalRequest`.

        Raises:
            ValueError: if the actor, action, or context has not been set.
        """
        if self._actor is None:
            raise ValueError("actor is required")
        if self._action is None:
            raise ValueError("action is required")
        if self._context is None:
            raise ValueError("context is required")
        identifier = (
            self._identifier if self._identifier is not None else str(uuid.uuid4())
        )
        return ConstitutionalRequest(
            identifier=identifier,
            actor=self._actor,
            action=self._action,
            context=self._context,
            boundaries=tuple(self._boundaries),
            constraints=tuple(self._constraints),
            metadata=self._metadata,
        )
