"""Private definition of the CRL rule set evaluator.

This module evaluates a **whole** :class:`CRLRuleSet` (Sprint 11) against a
**single** closed :class:`ConstitutionalEvaluationInput` (RFC-0006, Sprint 12) and
returns a structured collection of **per-rule** results. Each rule is evaluated by
the existing single-rule evaluator (:class:`CRLPrimitiveEvaluator`, Sprints 13-14),
so every rule keeps its own RFC-0005 verdict — ``granted`` / ``not_granted`` /
``indeterminate`` — or its own structured error.

Scope (Sprint 15). This is a *collection* evaluation, not a *constitution*
evaluation. It runs each rule and preserves the per-rule results; it does **not**
combine them. In particular it does **not**:

* aggregate the per-rule verdicts into a single answer;
* decide whether the request is allowed, denied, authorized, compliant,
  enforceable, or legitimate;
* score, escalate, verify, or enforce anything.

Combining rule results across a constitution's structure (RFC-0003) into a
decision is a later, separately-reviewed layer. Evaluating a set of rules is not
deciding anything about them.

Policies (documented and tested):

* **Collect-all-errors.** Every rule in the set is evaluated. A rule that raises
  :class:`CRLEvaluationError` (malformed, unsupported operator, unsupported
  ``crl_version``) contributes an **error outcome** — its structured
  :class:`RuntimeErrorDetail` — and evaluation continues with the remaining rules.
  A malformed or unsupported rule is **never** converted into ``indeterminate``
  (RFC-0005 §17): an error is not a verdict.
* **Order.** Outcomes are returned in the rule set's insertion/listing order
  (:meth:`CRLRuleSet.rules`). RFC-0005/0006 impose no evaluation order on an
  unordered set of independent rules, so the storage order is preserved for a
  deterministic, predictable result.
* **Empty set.** An empty rule set yields a result with an empty outcome
  collection — not an error. There is nothing malformed about having no rules.
* **Purity / no timestamp.** Like the single-rule result, the rule-set result
  carries **no timestamp**: evaluation is a pure function of ``(rule_set, input)``
  (RFC-0005 §18). It reads no clock, performs no I/O, uses no randomness, and
  mutates neither the rule set, the rules, nor the input.

This is a private module. Consumers must import the rule-set evaluator through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from intentics.runtime._internal.crl import CRLRule
from intentics.runtime._internal.crl_rule_set import CRLRuleSet
from intentics.runtime._internal.evaluator import (
    CRLEvaluationError,
    CRLEvaluationResult,
    CRLPrimitiveEvaluator,
)
from intentics.runtime._internal.projection import ConstitutionalEvaluationInput
from intentics.runtime._internal.result import RuntimeErrorDetail
from intentics.runtime._internal.validation import _require_non_empty_str


@dataclass(frozen=True, slots=True)
class CRLRuleEvaluationOutcome:
    """The outcome of evaluating one rule within a rule set.

    Exactly one of ``result`` / ``error`` is set, mirroring the success/failure
    discipline of the Runtime result envelope:

    * ``result`` — the rule's :class:`CRLEvaluationResult` (its RFC-0005 verdict),
      present when evaluation succeeded; or
    * ``error`` — a structured :class:`RuntimeErrorDetail`, present when the rule
      was malformed or used an unsupported operator/version.

    The rule's ``rule_id`` and ``rule_version`` are carried here directly so that
    a rule's identity is available even in the error case (where there is no
    verdict to read it from). An error outcome is **not** a verdict: a malformed
    rule is never ``indeterminate`` (RFC-0005 §17).
    """

    rule_id: str
    rule_version: str
    result: CRLEvaluationResult | None = None
    error: RuntimeErrorDetail | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "rule_id", _require_non_empty_str(self.rule_id, "rule_id")
        )
        object.__setattr__(
            self,
            "rule_version",
            _require_non_empty_str(self.rule_version, "rule_version"),
        )
        if (self.result is None) == (self.error is None):
            raise ValueError("an outcome must carry exactly one of result / error")
        if self.result is not None:
            if not isinstance(self.result, CRLEvaluationResult):
                raise TypeError(
                    "result must be a CRLEvaluationResult, "
                    f"got {type(self.result).__name__}"
                )
            if (
                self.result.rule_id != self.rule_id
                or self.result.rule_version != self.rule_version
            ):
                raise ValueError(
                    "result identity must match the outcome's rule_id/rule_version"
                )
        if self.error is not None and not isinstance(self.error, RuntimeErrorDetail):
            raise TypeError(
                f"error must be a RuntimeErrorDetail, got {type(self.error).__name__}"
            )

    @property
    def succeeded(self) -> bool:
        """Whether the rule was evaluated to a verdict (as opposed to an error)."""
        return self.result is not None

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "rule_version": self.rule_version,
            "result": None if self.result is None else self.result.to_dict(),
            "error": None if self.error is None else self.error.to_dict(),
        }


@dataclass(frozen=True, slots=True)
class CRLRuleSetEvaluationResult:
    """The result of evaluating a whole rule set against one closed input.

    It carries the trace identifier of the input and the ordered per-rule
    outcomes. It carries **no timestamp** and **no aggregate verdict**: it is a
    faithful collection of independent per-rule results, not a constitutional
    decision over them.
    """

    trace_id: str
    outcomes: tuple[CRLRuleEvaluationOutcome, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "trace_id", _require_non_empty_str(self.trace_id, "trace_id")
        )
        outcomes = tuple(self.outcomes)
        for outcome in outcomes:
            if not isinstance(outcome, CRLRuleEvaluationOutcome):
                raise TypeError(
                    "every outcome must be a CRLRuleEvaluationOutcome, "
                    f"got {type(outcome).__name__}"
                )
        object.__setattr__(self, "outcomes", outcomes)

    def __len__(self) -> int:
        return len(self.outcomes)

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "outcomes": [outcome.to_dict() for outcome in self.outcomes],
        }


class CRLRuleSetEvaluator:
    """Evaluates a :class:`CRLRuleSet` against one closed evaluation input.

    Runs the existing single-rule :class:`CRLPrimitiveEvaluator` over each rule in
    the set, in insertion order, collecting a per-rule verdict or structured error
    (collect-all-errors). It aggregates nothing and decides nothing — see the
    module docstring. The evaluator holds no mutable state; it is a pure function
    object.
    """

    def __init__(self) -> None:
        self._rule_evaluator = CRLPrimitiveEvaluator()

    def evaluate(
        self,
        rule_set: CRLRuleSet,
        evaluation_input: ConstitutionalEvaluationInput,
    ) -> CRLRuleSetEvaluationResult:
        """Evaluate every rule in ``rule_set`` against ``evaluation_input``.

        Returns a :class:`CRLRuleSetEvaluationResult` whose ``outcomes`` preserve
        the set's insertion order. A rule that cannot be evaluated contributes an
        error outcome; the remaining rules are still evaluated. The rule set, the
        rules, and the input are never mutated.
        """
        if not isinstance(rule_set, CRLRuleSet):
            raise TypeError(
                f"rule_set must be a CRLRuleSet, got {type(rule_set).__name__}"
            )
        if not isinstance(evaluation_input, ConstitutionalEvaluationInput):
            raise TypeError(
                "evaluation_input must be a ConstitutionalEvaluationInput, "
                f"got {type(evaluation_input).__name__}"
            )

        outcomes = tuple(
            self._evaluate_one(rule, evaluation_input) for rule in rule_set.rules()
        )
        return CRLRuleSetEvaluationResult(
            trace_id=evaluation_input.trace_id, outcomes=outcomes
        )

    def _evaluate_one(
        self, rule: CRLRule, evaluation_input: ConstitutionalEvaluationInput
    ) -> CRLRuleEvaluationOutcome:
        try:
            result = self._rule_evaluator.evaluate(rule, evaluation_input)
        except CRLEvaluationError as exc:
            # Collect the structured error; never convert it into a verdict.
            return CRLRuleEvaluationOutcome(
                rule_id=rule.rule_id,
                rule_version=rule.rule_version,
                error=exc.detail,
            )
        return CRLRuleEvaluationOutcome(
            rule_id=rule.rule_id, rule_version=rule.rule_version, result=result
        )
