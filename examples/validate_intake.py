"""Example: running intake validation through the public Runtime API.

This example builds a request, runs it through the intake validator, and prints
the resulting envelope. It imports **only** from the public Runtime API
(``intentics.runtime``) and contains no constitutional logic of its own.

Sprint 7 note
-------------
Intake validation is a *structural* gate. A ``SUCCESS`` result means the request
is well-formed enough to enter future processing; a ``FAILURE`` result means it
is not structurally admissible. Neither is a constitutional decision — every
result records ``constitutional_decision = not_performed``, and no evaluation of
constraints takes place.
"""

from __future__ import annotations

import json

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalIntakeValidator,
    ConstitutionalRequestBuilder,
    ResultStatus,
)


def main() -> None:
    """Validate a well-formed request; no request is ever evaluated."""
    request = (
        ConstitutionalRequestBuilder()
        .with_identifier("req-001")
        .with_actor(ConstitutionalActor(identifier="alice"))
        .with_action(ConstitutionalAction(identifier="deploy-service"))
        .with_context(ConstitutionalContext(identifier="ctx-prod"))
        .build()
    )

    result = ConstitutionalIntakeValidator().validate(request)

    print(f"status: {result.status.value}")
    print(f"intake_valid: {result.metadata['intake_valid']}")
    print(f"constitutional_decision: {result.metadata['constitutional_decision']}")
    print(json.dumps(result.to_dict(), indent=2))

    # The status reports structural admissibility only — not a verdict.
    if result.status is ResultStatus.SUCCESS:
        print("The request is structurally admissible (not yet evaluated).")


if __name__ == "__main__":
    main()
