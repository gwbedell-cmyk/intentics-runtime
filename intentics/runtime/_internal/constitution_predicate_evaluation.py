"""Private definition of Constitution predicate evaluation.

This module implements the narrow, deterministic, fail-closed layer that evaluates a
**single** RFC-0003 predicate-bearing Constitution component — a
`ConstitutionConstraint` or a `ConstitutionBoundary` — against a supplied closed
evaluation input, by reusing the existing pipeline end to end:

    Constitution rule-bearing object
        -> Sprint 69 Constitution rule binder (opaque JSON string -> CRLRule)
        -> existing RFC-0005 CRL evaluator (CRLRule x closed input -> result)
        -> immutable Constitution predicate-evaluation outcome

It answers exactly one question:

    What is the CRL evaluation outcome of this one Constitution constraint or boundary
    against the supplied evaluation facts?

It never answers whether the whole Constitution is satisfied, whether any requirement
is satisfied, whether an NAct is legitimate, whether execution may proceed, what the
final RFC-0004 verdict is, or what μ/ξ are. It aggregates nothing and derives no
verdict.

**Requirements are not predicate-bearing.** Per the CTO Decision-C1 / Sprint-70 ruling
and RFC-0003 §3.4, a `ConstitutionRequirement` is a presence/integrity obligation with
no `rule` field; it (and any other unsupported type) is **rejected before binding** with
a structured `unsupported_rule_kind` error — never bound, never CRL-evaluated. A
requirement's obligation belongs to a separate, future RFC-0004-aligned component.

**Weight is inert here.** A constraint/boundary weight is representation metadata
reserved for a future RFC-0004 μ/ξ scoring layer; this evaluator carries it verbatim and
**never** multiplies, ranks, normalizes, aggregates, or lets it affect the CRL result.

**Status vocabulary is reused, not reinvented.** A successful evaluation carries the
exact RFC-0005 `CRLResultLabel` (`granted` / `not_granted` / `indeterminate`); a binding
or CRL failure is carried as a *structured error*, never silently mapped to
`not_granted` or to `indeterminate`. Binding a rule is not evaluating it, and a binding
failure is never a legitimate negative rule result.

**Security.** A Constitution rule is declarative data. The only path is opaque JSON ->
Sprint 69 binder -> fixed CRL domain object -> existing CRL evaluator -> immutable
result: no `eval`/`exec`, dynamic import, object deserialization, template, or
network/filesystem access, and no second JSON-parsing path (the binder is the sole one).

This is a private module. Consumers must import these types through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from intentics.runtime._internal.constitution import (
    ConstitutionBoundary,
    ConstitutionConstraint,
    ConstitutionWeight,
)
from intentics.runtime._internal.constitution_rule_binding import (
    ConstitutionRuleBinder,
    ConstitutionRuleBindingError,
)
from intentics.runtime._internal.crl import CRLResultLabel
from intentics.runtime._internal.evaluator import (
    CRLEvaluationError,
    CRLPrimitiveEvaluator,
)
from intentics.runtime._internal.projection import ConstitutionalEvaluationInput
from intentics.runtime._internal.result import RuntimeErrorDetail

# Machine-readable error codes carried on a ConstitutionPredicateEvaluationError or on
# an outcome's structured error. They preserve the required distinctions: an
# unsupported rule-bearing kind; an invalid evaluation input; a rule that failed to
# bind; a bound
# rule the CRL evaluator rejected; and an unexpected internal evaluation failure.
_CODE_UNSUPPORTED_RULE_KIND = "unsupported_rule_kind"
_CODE_INVALID_EVALUATION_INPUT = "invalid_evaluation_input"
_CODE_RULE_BINDING_FAILED = "rule_binding_failed"
_CODE_CRL_EVALUATION_FAILED = "crl_evaluation_failed"
_CODE_RULE_EVALUATION_FAILED = "rule_evaluation_failed"


class ConstitutionPredicateKind(Enum):
    """The closed set of RFC-0003 predicate-bearing Constitution components.

    Exactly the two components that carry an opaque CRL rule string. A
    ``ConstitutionRequirement`` is deliberately **not** a member: it is a
    presence/integrity obligation (RFC-0003 §3.4), not a predicate.
    """

    CONSTRAINT = "constraint"
    BOUNDARY = "boundary"


class ConstitutionPredicateEvaluationError(Exception):
    """A structured error raised before evaluation can begin.

    Covers an unsupported rule-bearing kind (e.g. a ``ConstitutionRequirement`` or any
    non-predicate object) and an invalid evaluation input. Per-rule binding and CRL
    failures are **not** raised — they are returned as a structured outcome. The
    ``detail`` is a :class:`RuntimeErrorDetail`.
    """

    def __init__(
        self, code: str, message: str, details: dict[str, str] | None = None
    ) -> None:
        self.detail = RuntimeErrorDetail(
            code=code, message=message, details=details or {}
        )
        super().__init__(message)

    @property
    def code(self) -> str:
        return self.detail.code


@dataclass(frozen=True, slots=True)
class ConstitutionPredicateEvaluationOutcome:
    """The immutable outcome of evaluating one constraint or boundary predicate.

    It preserves which semantic ``kind`` was evaluated, the component's ``identifier``,
    and the component's inert ``weight``. On success it carries the RFC-0005 CRL
    ``result`` (and an optional ``reason`` for ``indeterminate``); on a binding or CRL
    failure it carries a structured ``error`` instead. Exactly one of ``result`` /
    ``error`` is set. This is a **single-predicate** CRL outcome: it is not a
    Constitution-wide status, an NAct legitimacy verdict, or a μ/ξ score.
    """

    kind: ConstitutionPredicateKind
    identifier: str
    weight: ConstitutionWeight
    result: CRLResultLabel | None = None
    reason: str | None = None
    error: RuntimeErrorDetail | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.kind, ConstitutionPredicateKind):
            raise TypeError(
                f"kind must be a ConstitutionPredicateKind, "
                f"got {type(self.kind).__name__}"
            )
        if not isinstance(self.identifier, str) or not self.identifier:
            raise ValueError("identifier must be a non-empty str")
        if not isinstance(self.weight, ConstitutionWeight):
            raise TypeError(
                "weight must be a ConstitutionWeight, "
                f"got {type(self.weight).__name__}"
            )
        if self.result is not None and not isinstance(self.result, CRLResultLabel):
            raise TypeError(
                f"result must be a CRLResultLabel or None, "
                f"got {type(self.result).__name__}"
            )
        if self.error is not None and not isinstance(self.error, RuntimeErrorDetail):
            raise TypeError(
                f"error must be a RuntimeErrorDetail or None, "
                f"got {type(self.error).__name__}"
            )
        if (self.result is None) == (self.error is None):
            raise ValueError(
                "exactly one of 'result' or 'error' must be set on an outcome"
            )
        if self.reason is not None and not isinstance(self.reason, str):
            raise TypeError(
                f"reason must be a str or None, got {type(self.reason).__name__}"
            )
        if self.reason is not None and self.error is not None:
            raise ValueError("a failed outcome must not carry a CRL 'reason'")

    @property
    def evaluated(self) -> bool:
        """True iff the predicate was bound and CRL-evaluated (no binding/CRL error)."""
        return self.error is None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "kind": self.kind.value,
            "identifier": self.identifier,
            "weight": self.weight.to_dict(),
        }
        if self.result is not None:
            data["result"] = self.result.value
        if self.reason is not None:
            data["reason"] = self.reason
        if self.error is not None:
            data["error"] = self.error.to_dict()
        return data


class ConstitutionPredicateEvaluator:
    """Evaluates one Constitution constraint or boundary predicate.

    A pure function object: it holds no mutable state, reads no clock, opens no file,
    touches no network, mutates no Constitution or CRL object, and returns equal
    outcomes for equal inputs. It reuses the Sprint 69 binder and the existing CRL
    evaluator; it invents no CRL semantics and derives no aggregate verdict.
    """

    def __init__(self) -> None:
        # Both collaborators are stateless; shared instances keep evaluation pure.
        self._binder = ConstitutionRuleBinder()
        self._evaluator = CRLPrimitiveEvaluator()

    def evaluate(
        self,
        predicate: ConstitutionConstraint | ConstitutionBoundary,
        evaluation_input: ConstitutionalEvaluationInput,
    ) -> ConstitutionPredicateEvaluationOutcome:
        """Evaluate a constraint or boundary predicate against ``evaluation_input``.

        Raises :class:`ConstitutionPredicateEvaluationError` for an unsupported
        rule-bearing kind (e.g. a ``ConstitutionRequirement``) or an invalid evaluation
        input — before any binding. A binding or CRL failure is **returned** as a
        structured :class:`ConstitutionPredicateEvaluationOutcome`, never raised.
        """
        kind = self._kind_of(predicate)
        self._require_evaluation_input(evaluation_input)
        identifier: str = predicate.identifier
        weight: ConstitutionWeight = predicate.weight

        try:
            crl_rule = self._binder.bind(predicate.rule)
        except ConstitutionRuleBindingError as exc:
            return self._failure(
                kind, identifier, weight, _CODE_RULE_BINDING_FAILED, exc
            )

        try:
            crl_result = self._evaluator.evaluate(crl_rule, evaluation_input)
        except CRLEvaluationError as exc:
            return self._failure(
                kind, identifier, weight, _CODE_CRL_EVALUATION_FAILED, exc
            )
        except Exception:  # defensive: never leak an internal evaluator exception
            return ConstitutionPredicateEvaluationOutcome(
                kind=kind,
                identifier=identifier,
                weight=weight,
                error=RuntimeErrorDetail(
                    code=_CODE_RULE_EVALUATION_FAILED,
                    message="the Constitution predicate could not be evaluated",
                ),
            )

        return ConstitutionPredicateEvaluationOutcome(
            kind=kind,
            identifier=identifier,
            weight=weight,
            result=crl_result.result,
            reason=crl_result.reason,
        )

    # -- helpers ------------------------------------------------------------

    def _kind_of(self, predicate: object) -> ConstitutionPredicateKind:
        # Closed, explicit dispatch; anything else fails closed. Note constraints are
        # checked before the requirement/other branch, and requirements are rejected
        # without touching a rule, the binder, or the CRL evaluator.
        if isinstance(predicate, ConstitutionConstraint):
            return ConstitutionPredicateKind.CONSTRAINT
        if isinstance(predicate, ConstitutionBoundary):
            return ConstitutionPredicateKind.BOUNDARY
        raise ConstitutionPredicateEvaluationError(
            _CODE_UNSUPPORTED_RULE_KIND,
            "predicate evaluation supports only a ConstitutionConstraint or "
            "ConstitutionBoundary; a ConstitutionRequirement is a presence/integrity "
            "obligation (RFC-0003 §3.4) with no CRL rule and is not evaluated here, "
            f"got {type(predicate).__name__}",
        )

    def _require_evaluation_input(self, evaluation_input: object) -> None:
        if not isinstance(evaluation_input, ConstitutionalEvaluationInput):
            raise ConstitutionPredicateEvaluationError(
                _CODE_INVALID_EVALUATION_INPUT,
                "evaluation_input must be a ConstitutionalEvaluationInput, "
                f"got {type(evaluation_input).__name__}",
            )

    def _failure(
        self,
        kind: ConstitutionPredicateKind,
        identifier: str,
        weight: ConstitutionWeight,
        code: str,
        cause: ConstitutionRuleBindingError | CRLEvaluationError,
    ) -> ConstitutionPredicateEvaluationOutcome:
        message = (
            "binding the Constitution rule to a CRL rule failed"
            if code == _CODE_RULE_BINDING_FAILED
            else "evaluating the bound CRL rule failed"
        )
        return ConstitutionPredicateEvaluationOutcome(
            kind=kind,
            identifier=identifier,
            weight=weight,
            error=RuntimeErrorDetail(
                code=code, message=message, details={"cause": cause.code}
            ),
        )
