"""Example: registering and looking up constraints through the public API.

This example builds a constraint registry, registers a couple of constraints,
looks one up, lists what is registered, and shows the clear errors raised for
duplicate registration and missing lookups. It imports **only** from the public
Runtime API (``intentics.runtime``) and contains no constitutional logic of its
own.

Sprint 5 note
-------------
The registry is *infrastructural storage*. It holds constraints and finds them
by identifier; it never evaluates, applies, or enforces them. No Runtime module
that understands what a constraint *means* exists yet.
"""

from __future__ import annotations

from intentics.runtime import (
    ConstitutionalConstraint,
    ConstitutionalConstraintRegistry,
    ConstraintNotFoundError,
    DuplicateConstraintError,
)


def main() -> None:
    """Store and retrieve constraints. No constraint is ever evaluated."""
    registry = ConstitutionalConstraintRegistry()
    registry.register(
        ConstitutionalConstraint(
            identifier="no-friday-prod",
            description="No production changes on Fridays",
        )
    )
    registry.register(
        ConstitutionalConstraint(
            identifier="two-person-rule",
            description="Changes require a second approver",
        )
    )

    print(f"registered identifiers: {registry.identifiers()}")
    print(f"contains 'two-person-rule': {registry.contains('two-person-rule')}")
    print(f"lookup: {registry.get('no-friday-prod').description!r}")

    # Duplicate registration fails clearly.
    try:
        registry.register(ConstitutionalConstraint(identifier="no-friday-prod"))
    except DuplicateConstraintError as error:
        print(f"duplicate rejected: {error}")

    # Missing lookups fail clearly.
    try:
        registry.get("does-not-exist")
    except ConstraintNotFoundError as error:
        print(f"missing rejected: {error}")


if __name__ == "__main__":
    main()
