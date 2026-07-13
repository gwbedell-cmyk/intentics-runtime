"""Example: describing a constitutional request through the public Runtime API.

This example builds a :class:`ConstitutionalRequest` from the descriptive
object model and serializes it to a dict. It imports **only** from the public
Runtime API (``intentics.runtime``) and contains no constitutional logic of its
own.

Sprint 3 note
-------------
The object model is *descriptive*. Constructing a request here describes "who
would do what, in what context, under which boundaries" — it does not, and
cannot, decide whether the request is permitted. No such decision behaviour
exists in the Runtime yet.
"""

from __future__ import annotations

import json

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalBoundary,
    ConstitutionalConstraint,
    ConstitutionalContext,
    ConstitutionalRequest,
)


def build_example_request() -> ConstitutionalRequest:
    """Assemble a fully populated, purely descriptive request."""
    return ConstitutionalRequest(
        identifier="req-001",
        actor=ConstitutionalActor(
            identifier="alice",
            roles=("operator",),
            attributes={"team": "platform"},
        ),
        action=ConstitutionalAction(
            identifier="deploy-service",
            description="Deploy the billing service",
            parameters={"environment": "production"},
        ),
        context=ConstitutionalContext(
            identifier="ctx-friday-afternoon",
            attributes={"region": "eu-west-1"},
        ),
        boundaries=(
            ConstitutionalBoundary(
                identifier="change-window",
                description="Permitted change window",
                constraints=(
                    ConstitutionalConstraint(
                        identifier="no-friday-prod",
                        description="No production changes on Fridays",
                    ),
                ),
            ),
        ),
    )


def main() -> None:
    """Describe a request and print its serialized form. No decision is made."""
    request = build_example_request()
    print(json.dumps(request.to_dict(), indent=2))


if __name__ == "__main__":
    main()
