"""Example: describing an evaluation plan through the public Runtime API.

This example builds a request, then constructs an evaluation plan that lists —
in order — the steps a future evaluation *would* take, and serializes it. It
imports **only** from the public Runtime API (``intentics.runtime``) and
contains no constitutional logic of its own.

Sprint 8 note
-------------
An evaluation plan is *descriptive*. It records the intended order of a future
constraint evaluation; it performs none of it. Listing and ordering steps is not
the same as judging the constraints they name. No evaluation, and no outcome,
exists in the Runtime yet.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalConstraint,
    ConstitutionalContext,
    ConstitutionalEvaluationPlan,
    ConstitutionalEvaluationStep,
    ConstitutionalRequestBuilder,
)


def main() -> None:
    """Describe an ordered evaluation plan. No constraint is ever evaluated."""
    constraints = (
        ConstitutionalConstraint(identifier="no-friday-prod"),
        ConstitutionalConstraint(identifier="two-person-rule"),
    )

    request = (
        ConstitutionalRequestBuilder()
        .with_identifier("req-001")
        .with_actor(ConstitutionalActor(identifier="alice"))
        .with_action(ConstitutionalAction(identifier="deploy-service"))
        .with_context(ConstitutionalContext(identifier="ctx-prod"))
        .add_constraint(constraints[0])
        .add_constraint(constraints[1])
        .build()
    )

    # One ordered step per constraint the plan intends to consider later.
    steps = tuple(
        ConstitutionalEvaluationStep(
            identifier=f"step-{index}",
            constraint_identifier=constraint.identifier,
        )
        for index, constraint in enumerate(constraints)
    )

    plan = ConstitutionalEvaluationPlan(
        identifier="plan-001",
        trace_id=request.identifier,
        request_identifier=request.identifier,
        created_at=datetime.now(timezone.utc),
        steps=steps,
        metadata={"category": "change-management"},
    )

    print(json.dumps(plan.to_dict(), indent=2))


if __name__ == "__main__":
    main()
