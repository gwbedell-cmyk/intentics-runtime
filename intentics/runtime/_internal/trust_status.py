"""Private definition of the canonical RFC-0010 trust-status vocabulary.

This module holds the **single canonical trust-status type** for the whole Runtime:
:class:`TrustResultStatus`. It is a foundational vocabulary - a small, dependency-free
enum that both the **trust layer** (trust policy, trust evaluation result, trust
result status combination, direct trust policy evaluator) and the **attestation
layer** (:class:`AttestationValidationResult`, :class:`DirectAttestationValidator`)
depend on, so that there is exactly one definition of ``trusted`` / ``not_trusted`` /
``indeterminate`` across the Runtime.

**Why it lives here (Sprint 48).** Sprint 39 introduced an attestation-scoped
``AttestationTrustStatus`` placeholder before the RFC-0010 trust module existed;
Sprint 41 introduced ``TrustResultStatus`` as the canonical trust-layer vocabulary,
and unification of the two was deliberately deferred until the RFC-0010 trust
evaluator surface (Sprints 45-47) was clear. Sprint 48 resolves that duplication:
``TrustResultStatus`` is extracted here as the one canonical type, and
``AttestationTrustStatus`` is retained only as a **compatibility alias** to it (see
:mod:`intentics.runtime._internal.attestation_validation_result`). Extracting the
vocabulary to this foundational module keeps the attestation layer from depending on
the trust-policy module merely to name a status.

**Representation, never computation.** This module only *names* the outcomes. Nothing
here computes trust, applies the RFC-0010 precedence (``not_trusted > indeterminate >
trusted``), combines statuses, resolves an anchor, validates an attestation, verifies
a signature, resolves authority, evaluates a package, or makes any decision. ``trusted``
is not authorization and ``not_trusted`` is not an enforcement denial.

This is a private module. Consumers must import :class:`TrustResultStatus` through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from enum import Enum


class TrustResultStatus(Enum):
    """The canonical RFC-0010 trust result vocabulary - **represented, never computed**.

    ``trusted`` / ``not_trusted`` are the determinate trust outcomes;
    ``indeterminate`` means trust could not be determined (never that it is trusted or
    not_trusted). RFC-0010 defines the precedence ``not_trusted > indeterminate >
    trusted``; that precedence is applied only by the trust result status combination
    helpers, never by this enum.

    This is the **single canonical trust-status type** used across the Runtime - by the
    trust layer (trust policy / evaluation result / combination / evaluator) and by the
    attestation layer (attestation validation result / validator). The Sprint 39
    ``AttestationTrustStatus`` name is retained only as a compatibility alias to this
    enum.
    """

    TRUSTED = "trusted"
    NOT_TRUSTED = "not_trusted"
    INDETERMINATE = "indeterminate"
