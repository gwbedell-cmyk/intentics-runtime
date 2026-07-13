"""Example: projecting a request into a closed evaluation input (RFC-0006).

This example builds an admitted request, admits some context observations, and
projects them into a closed ``ConstitutionalEvaluationInput`` — the ``nact`` /
``context`` object a *future* CRL evaluator will read. It imports **only** from
the public Runtime API (``intentics.runtime``) and contains no constitutional
logic of its own.

Sprint 12 note
--------------
Projection is *not* evaluation. The projector admits only explicit data, keeps
missing data missing (it is never guessed), and never mutates the request. The
resulting input holds no result and resolves no field reference; a future
evaluator will consume this closed object and produce granted / not_granted /
indeterminate. That evaluator does not exist yet.
"""

from __future__ import annotations

import json

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalRequestBuilder,
    EvaluationInputProjector,
)


def main() -> None:
    """Project an admitted request + observations into a closed input."""
    request = (
        ConstitutionalRequestBuilder()
        .with_identifier("req-eligibility-001")
        .with_actor(ConstitutionalActor(identifier="alice", attributes={"age": "21"}))
        .with_action(ConstitutionalAction(identifier="open-account"))
        .with_context(ConstitutionalContext(identifier="ctx-onboarding"))
        .with_metadata({"subject_age": "21"})
        .build()
    )

    # Only explicitly admitted observations enter the context namespace
    # (RFC-0006 §5). Anything not admitted here stays missing, not guessed.
    admitted_observations = {
        "verification_time": "2026-07-05T12:00:00Z",
        "evidence": {"kyc": True},
    }

    evaluation_input = EvaluationInputProjector().project(
        request, observations=admitted_observations
    )

    print(json.dumps(evaluation_input.to_dict(), indent=2))

    # context.evidence.aml was never admitted -> it is simply absent (missing),
    # which a future evaluator would resolve to indeterminate.
    print(f"\naml admitted? {'aml' in evaluation_input.context['evidence']}")


if __name__ == "__main__":
    main()
