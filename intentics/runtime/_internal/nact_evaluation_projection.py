"""Private definition of the NAct -> RFC-0006 evaluation projection (Sprint 74c-1).

This module builds the **complete** RFC-0006 :class:`ConstitutionalEvaluationInput` a
constitution's constraint/boundary rules are evaluated against, from an
``(NAct, LegitimacyContext)`` pair. It supplies both RFC-0006 namespaces in full:

* the **``nact`` namespace** (RFC-0006 §4): every constitutional field of the NAct —
  ``id``, ``version``, ``issuer``, ``constitution_reference``, ``testimony_reference``,
  ``evidence_reference``, ``authority_demand``, ``action_specification``,
  ``creation_time``, ``expiration_time``, ``compiler_version`` — with ``signature`` and
  ``nonce`` **excluded** (RFC-0006 §6: authenticity and replay are the verifier's
  checks, not constitutional predicates);
* the **``context`` namespace** (RFC-0006 §5): the ``verification_time`` and the
  ``testimony`` / ``evidence`` **presence-by-type** open maps — a ``<type> -> true``
  marker is present iff the NAct references an artifact of that type whose content
  resolves in the context and is **integrity-valid** under the RFC-0012 ``ea1:`` content
  address (the "met" observation of RFC-0003 §4.3). Artifact **content is never
  exposed** (RFC-0006 EP-4); only presence-by-type is.

It differs from the Sprint 12 :class:`EvaluationInputProjector` (which projects a bare
``ConstitutionalRequest`` and populates only ``nact.action_specification``): this
projector is NAct-driven and RFC-0006-complete.

**Pure, non-adjudicating prerequisite.** It projects facts; it evaluates no rule, binds
nothing, verifies no signature, recognizes no issuer, renders no determination, and
computes no score. It reads **no clock**: the input's ``created_at`` is the context's
supplied ``verification_time`` (RFC-0004 INV-6), never a wall-clock reading. It mutates
neither the NAct nor the context. A non-integral or absent artifact yields *absence*
(no marker), never a fabricated presence (fail-closed, RFC-0002 INV-5).

This is a private module. Consumers must import through the public Runtime API
(``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from intentics.runtime._internal.epistemic_artifact_address import (
    EpistemicArtifactAddressError,
    EpistemicArtifactContentAddresser,
)
from intentics.runtime._internal.legitimacy_context import LegitimacyContext
from intentics.runtime._internal.nact import NAct, _parse_rfc3339_utc
from intentics.runtime._internal.projection import ConstitutionalEvaluationInput
from intentics.runtime._internal.result import RuntimeErrorDetail

# RFC-0006 §6: the two NAct fields excluded from the ``nact`` namespace. Authenticity
# (signature) and replay (nonce) are verifier checks, not constitutional predicates.
_NACT_NAMESPACE_EXCLUDED_FIELDS = ("signature", "nonce")

# Error code carried on an NActEvaluationProjectionError.detail (a wrong-typed argument;
# a caller programming error, never a projected fact).
_CODE_INVALID_PROJECTION_INPUT = "invalid_projection_input"

# The addresser is stateless; a shared instance keeps projection pure.
_ADDRESSER = EpistemicArtifactContentAddresser()


class NActEvaluationProjectionError(Exception):
    """A structured, fail-closed error raised on a wrong-typed projection argument.

    Covers an argument that is not an :class:`NAct` or not a :class:`LegitimacyContext`.
    The ``detail`` is a :class:`RuntimeErrorDetail`.
    """

    def __init__(
        self, code: str, message: str, details: Mapping[str, str] | None = None
    ) -> None:
        self.detail = RuntimeErrorDetail(
            code=code, message=message, details=details or {}
        )
        super().__init__(message)

    @property
    def code(self) -> str:
        return self.detail.code


class NActEvaluationInputProjector:
    """Projects ``(NAct, LegitimacyContext)`` into a complete RFC-0006 evaluation input.

    A pure function object: it holds no state, reads no clock, opens no file, touches no
    network, mutates no argument, and returns an equal input for equal content. It
    projects the two RFC-0006 namespaces and nothing more; it evaluates no rule and
    renders no determination.
    """

    __slots__ = ()

    def project(
        self, nact: NAct, context: LegitimacyContext
    ) -> ConstitutionalEvaluationInput:
        """Project ``nact`` and ``context`` into a complete RFC-0006 evaluation input.

        Raises:
            NActEvaluationProjectionError: if ``nact`` is not an :class:`NAct` or
                ``context`` is not a :class:`LegitimacyContext`.
        """
        if not isinstance(nact, NAct):
            raise NActEvaluationProjectionError(
                _CODE_INVALID_PROJECTION_INPUT,
                f"nact must be a NAct, got {type(nact).__name__}",
            )
        if not isinstance(context, LegitimacyContext):
            raise NActEvaluationProjectionError(
                _CODE_INVALID_PROJECTION_INPUT,
                f"context must be a LegitimacyContext, got {type(context).__name__}",
            )

        nact_namespace = self._project_nact(nact)
        context_namespace = self._project_context(nact, context)

        return ConstitutionalEvaluationInput(
            nact=nact_namespace,
            context=context_namespace,
            request_identifier=nact.id,
            trace_id=context.identifier,
            # RFC-0004 INV-6: the input's time is the observed verification_time,
            # never a clock reading. Parsed only to satisfy the aware-datetime
            # provenance field; the authoritative time string lives in
            # context.verification_time.
            created_at=_parse_rfc3339_utc(
                context.verification_time, "verification_time"
            ),
        )

    # -- helpers ------------------------------------------------------------

    def _project_nact(self, nact: NAct) -> dict[str, Any]:
        # RFC-0006 §4: the whole nact.* namespace, minus the §6 exclusions. to_dict()
        # returns fresh structures, so the NAct is neither aliased nor mutated.
        return {
            key: value
            for key, value in nact.to_dict().items()
            if key not in _NACT_NAMESPACE_EXCLUDED_FIELDS
        }

    def _project_context(
        self, nact: NAct, context: LegitimacyContext
    ) -> dict[str, Any]:
        # RFC-0006 §5: verification_time plus presence-by-type over integral artifacts.
        return {
            "verification_time": context.verification_time,
            "testimony": self._present_types(
                nact.testimony_reference, context.resolved_testimony
            ),
            "evidence": self._present_types(
                nact.evidence_reference, context.resolved_evidence
            ),
        }

    def _present_types(
        self, references: Any, collection: Mapping[str, Any]
    ) -> dict[str, bool]:
        # A type key is present iff some reference of that type resolves in the
        # collection to an integrity-valid artifact (RFC-0006 §5, RFC-0002 INV-5,
        # RFC-0012). A non-integral or absent artifact contributes no marker: absence is
        # never fabricated into presence. The map key is the reference's type verbatim.
        markers: dict[str, bool] = {}
        for reference in references:
            if reference.type in markers:
                continue  # already established present; nothing weakens a presence
            if self._is_integral(reference.hash, collection):
                markers[reference.type] = True
        return markers

    def _is_integral(self, address: str, collection: Mapping[str, Any]) -> bool:
        if address not in collection:
            return False
        artifact = collection[address]
        try:
            return _ADDRESSER.address(artifact) == address
        except EpistemicArtifactAddressError:
            # Uncanonicalizable artifact is not integrity-valid -> not present.
            return False
