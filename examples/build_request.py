"""Example: building a ConstitutionalRequest through the public Runtime API.

This example uses the request builder to assemble a request from an actor, an
action, a context, a boundary, a standalone constraint, and metadata, then
serializes it. It imports **only** from the public Runtime API
(``intentics.runtime``) and contains no constitutional logic of its own.

Sprint 6 note
-------------
The builder is *infrastructural construction*. Building a request describes
"who would do what, in what context, under which boundaries and constraints" —
it does not, and cannot, decide whether the request is permitted. No evaluation
behaviour exists in the Runtime yet.
"""

from __future__ import annotations

import json

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionalContext,
    ConstitutionalRequestBuilder,
)


def main() -> None:
    """Build and serialize a request. No request is ever evaluated."""
    request = (
        ConstitutionalRequestBuilder()
        .with_identifier("req-001")
        .with_actor(ConstitutionalActor(identifier="alice", roles=("operator",)))
        .with_action(
            ConstitutionalAction(
                identifier="deploy-service",
                description="Deploy the billing service",
            )
        )
        .with_context(ConstitutionalContext(identifier="ctx-prod"))
        .add_boundary(
            ConstitutionalBoundary(
                identifier="change-window",
                description="Permitted change window",
                constraints=(
                    ConstitutionalConstraint(
                        identifier="no-friday-prod",
                        description="No production changes on Fridays",
                    ),
                ),
            )
        )
        .add_constraint(
            ConstitutionalConstraint(
                identifier="two-person-rule",
                description="Changes require a second approver",
            )
        )
        .with_metadata({"origin": "example-app"})
        .build()
    )

    print(json.dumps(request.to_dict(), indent=2))


if __name__ == "__main__":
    main()
