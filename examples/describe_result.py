"""Example: building Runtime result envelopes through the public Runtime API.

This example constructs a success envelope and a failure envelope and
serializes both. It imports **only** from the public Runtime API
(``intentics.runtime``) and contains no constitutional logic of its own.

Sprint 4 note
-------------
The result envelope is *infrastructural*. Its status reports whether an
operation ran (``SUCCESS`` / ``FAILURE``) — it is **not** a constitutional
allow/deny verdict or a score. No Runtime operation exists yet to produce these
envelopes; this example simply illustrates their shape.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from intentics.runtime import (
    ResultStatus,
    RuntimeErrorDetail,
    RuntimeResult,
)


def build_success() -> RuntimeResult:
    """A success envelope carrying an opaque payload."""
    return RuntimeResult(
        status=ResultStatus.SUCCESS,
        trace_id="req-001",
        created_at=datetime.now(timezone.utc),
        payload={"detail": "operation completed"},
        metadata={"runtime": "example"},
    )


def build_failure() -> RuntimeResult:
    """A failure envelope carrying a structured error."""
    return RuntimeResult(
        status=ResultStatus.FAILURE,
        trace_id="req-002",
        created_at=datetime.now(timezone.utc),
        error=RuntimeErrorDetail(
            code="E_EXAMPLE",
            message="an example failure",
            details={"hint": "this is illustrative only"},
        ),
    )


def main() -> None:
    """Print a success and a failure envelope. No decision is made."""
    for result in (build_success(), build_failure()):
        print(json.dumps(result.to_dict(), indent=2))


if __name__ == "__main__":
    main()
