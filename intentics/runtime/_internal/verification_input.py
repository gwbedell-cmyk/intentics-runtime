"""Private definition of the RFC-0004 VerificationInput object model.

This module defines the immutable aggregate of the materials supplied for **one**
future RFC-0004 verification attempt. RFC-0004 defines the verifier as the two-argument
function ``verify(NAct, LegitimacyContext) -> VerificationResult`` (Sec. 3, INV-1); per
the CTO Option-A ruling this input carries exactly those two arguments and nothing more.
The constitution the verifier evaluates is **not** a separate input: it is resolved from
the LegitimacyContext's ``trusted_constitutions`` by the NAct's
``constitution_reference`` (RFC-0004 Sec. 4 D3, RFC-0002 Sec. 4.2.4/5), which keeps the
verifier closed over exactly what the context admits (RFC-0002 OM-2, INV-9).

**Represent-only.** ``VerificationInput`` answers only "what materials have been
supplied for verification?" It stores the supplied ``NAct`` and ``LegitimacyContext``
verbatim and validates only that each is the correct domain type. It performs **no**
verification: it does not recompute the NAct ``id`` or issuer-key ``id``, verify the
signature, recompute a content address, resolve any reference, compare the NAct's
constitution reference to the context, evaluate any Constitution predicate or
requirement, derive a determination, or compute the ``mu``/``xi`` scores (all RFC-0004
Sec. 4-6, deferred to the future Verifier). Inconsistent or incomplete combinations
remain representable so the Verifier can later render structured findings; nothing here
is silently repaired, resolved, or reconciled.

**Independent artifacts.** The NAct and the LegitimacyContext are preserved as distinct
typed domain objects; there is no aggregate input status, validity, trust, authority, or
signature flag - those belong to the VerificationResult, which this sprint does not
build.

**Security.** A VerificationInput is declarative data only: it carries constitutional
artifacts (themselves immutable, JSON-shaped domain objects) and never executable
behavior. The ``n[act]`` authorizes code and never carries it, and neither does its
verification input.

This is a private module. Consumers must import this type through the public Runtime API
(``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from intentics.runtime._internal.legitimacy_context import LegitimacyContext
from intentics.runtime._internal.nact import NAct


@dataclass(frozen=True, slots=True)
class VerificationInput:
    """The immutable supplied input to one RFC-0004 verification attempt.

    Carries the ``nact`` under verification and the ``legitimacy_context`` (the observed
    constitutional reality) - the two arguments of ``verify(NAct, LegitimacyContext)``
    (RFC-0004 Sec. 3). Construction validates only that each field is the correct public
    domain type; it applies **no** cross-object or verification semantics (the NAct's
    constitution reference is resolved from the context's ``trusted_constitutions`` by
    the future Verifier, not here). It is descriptive: it holds the inputs and
    adjudicates nothing.
    """

    nact: NAct
    legitimacy_context: LegitimacyContext

    def __post_init__(self) -> None:
        if not isinstance(self.nact, NAct):
            raise TypeError(f"nact must be a NAct, got {type(self.nact).__name__}")
        if not isinstance(self.legitimacy_context, LegitimacyContext):
            raise TypeError(
                "legitimacy_context must be a LegitimacyContext, "
                f"got {type(self.legitimacy_context).__name__}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "nact": self.nact.to_dict(),
            "legitimacy_context": self.legitimacy_context.to_dict(),
        }
