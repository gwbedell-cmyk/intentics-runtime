"""Private definition of the constitutional constraint registry.

This module provides **infrastructural storage only**. The registry holds
:class:`ConstitutionalConstraint` objects and lets callers register, retrieve,
list, and test for the existence of them by identifier.

The registry NEVER evaluates, applies, scores, judges, enforces, verifies,
compiles, executes, or escalates constraints. It does not understand what a
constraint *means* — only that it is a named, immutable object to be held and
looked up. Storing a constraint is not the same as acting on it, and this module
never acts on one.

This is a private module. Consumers must import the registry through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from intentics.runtime._internal.model import ConstitutionalConstraint


class ConstraintRegistryError(Exception):
    """Base class for all constraint-registry errors.

    Consumers may catch this to handle any registry failure, or catch the more
    specific subclasses below.
    """


class DuplicateConstraintError(ConstraintRegistryError):
    """Raised when registering an identifier that is already registered.

    The offending identifier is available as :attr:`identifier`.
    """

    def __init__(self, identifier: str) -> None:
        self.identifier = identifier
        super().__init__(
            f"a constraint with identifier {identifier!r} is already registered"
        )


class ConstraintNotFoundError(ConstraintRegistryError):
    """Raised when looking up an identifier that is not registered.

    The requested identifier is available as :attr:`identifier`.
    """

    def __init__(self, identifier: str) -> None:
        self.identifier = identifier
        super().__init__(f"no constraint is registered with identifier {identifier!r}")


class ConstitutionalConstraintRegistry:
    """A typed, in-memory registry of :class:`ConstitutionalConstraint` objects.

    Infrastructural storage only — see the module docstring. The registry
    preserves registration order, rejects duplicate identifiers, and is
    append-only (there is intentionally no removal). It performs no evaluation
    of the constraints it holds.
    """

    def __init__(self, constraints: Iterable[ConstitutionalConstraint] = ()) -> None:
        self._constraints: dict[str, ConstitutionalConstraint] = {}
        for constraint in constraints:
            self.register(constraint)

    def register(self, constraint: ConstitutionalConstraint) -> None:
        """Register ``constraint`` under its own identifier.

        Raises:
            TypeError: if ``constraint`` is not a ConstitutionalConstraint.
            DuplicateConstraintError: if its identifier is already registered.
        """
        if not isinstance(constraint, ConstitutionalConstraint):
            raise TypeError(
                f"constraint must be a ConstitutionalConstraint, "
                f"got {type(constraint).__name__}"
            )
        identifier = constraint.identifier
        if identifier in self._constraints:
            raise DuplicateConstraintError(identifier)
        self._constraints[identifier] = constraint

    def get(self, identifier: str) -> ConstitutionalConstraint:
        """Return the constraint registered under ``identifier``.

        Raises:
            TypeError: if ``identifier`` is not a str.
            ConstraintNotFoundError: if no such constraint is registered.
        """
        self._require_str_identifier(identifier)
        try:
            return self._constraints[identifier]
        except KeyError:
            raise ConstraintNotFoundError(identifier) from None

    def contains(self, identifier: str) -> bool:
        """Return whether a constraint is registered under ``identifier``.

        Raises:
            TypeError: if ``identifier`` is not a str.
        """
        self._require_str_identifier(identifier)
        return identifier in self._constraints

    def identifiers(self) -> tuple[str, ...]:
        """Return the registered identifiers, in registration order."""
        return tuple(self._constraints)

    def constraints(self) -> tuple[ConstitutionalConstraint, ...]:
        """Return the registered constraints, in registration order."""
        return tuple(self._constraints.values())

    @staticmethod
    def _require_str_identifier(identifier: object) -> None:
        if not isinstance(identifier, str):
            raise TypeError(
                f"identifier must be a str, got {type(identifier).__name__}"
            )

    def __contains__(self, identifier: object) -> bool:
        return isinstance(identifier, str) and identifier in self._constraints

    def __iter__(self) -> Iterator[ConstitutionalConstraint]:
        return iter(self._constraints.values())

    def __len__(self) -> int:
        return len(self._constraints)
