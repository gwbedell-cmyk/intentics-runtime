"""Private definition of the CRL primitive evaluator.

This module evaluates a **single** :class:`CRLRule` against a **closed**
:class:`ConstitutionalEvaluationInput` (RFC-0006) and returns exactly one of the
three RFC-0005 rule results — ``granted`` / ``not_granted`` / ``indeterminate``.
It is the first module in the Runtime that performs actual CRL evaluation.

Scope (Sprints 13-14). This evaluator implements the ten **primitive predicate**
operators of RFC-0005 §13 — ``equals``, ``not_equals``, the four ordering
operators, ``in``, ``not_in``, ``exists``, ``missing`` — plus the **connectives**
``all`` / ``any`` / ``not`` (RFC-0005 §16), which compose child expressions inside
one rule. This is **single-rule** evaluation only: it is **not** a rule-set
evaluation, a constitution evaluation, a verifier, or an allow/deny decision.

Composition semantics (RFC-0005 §16) are **UNKNOWN-absorbing** — a deliberately
stronger stance than classical Kleene logic: any child ``UNKNOWN`` forces the
connective to ``UNKNOWN`` (so ``any(TRUE, UNKNOWN) = UNKNOWN``, vector T24), which
is what makes *indeterminate* dominate *not_granted* dominate *granted*.

Faithfulness to RFC-0005:

- **Three-valued logic** (§15). A predicate yields TRUE / FALSE / UNKNOWN;
  UNKNOWN maps to ``indeterminate``. Internally UNKNOWN is ``None`` (a Python
  ``bool | None``).
- **Missing is never guessed** (§14). A comparison/membership predicate over a
  missing field yields UNKNOWN. ``exists`` / ``missing`` are the sole totals:
  they decide presence and are never UNKNOWN.
- **Type mismatch → indeterminate, not coercion** (§17 runtime backstop). Because
  RFC-0006 open-map values are untyped, a field value that does not conform to the
  operand's declared type is a runtime type mismatch → UNKNOWN. The **literal's
  declared type** drives interpretation; values are never silently coerced.
- **Malformed rule / unsupported operator → structured error, never a verdict**
  (§17). Malformation is never ``not_granted``.
- **Purity** (§18). Evaluation is a pure function of ``(rule, input)``: it mutates
  nothing, reads no clock (the result carries no timestamp), performs no I/O, and
  uses no randomness.

This is a private module. Consumers must import the evaluator through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from intentics.runtime._internal.crl import (
    _MEMBERSHIP_OPERATORS,
    _NARY_CONNECTIVES,
    _ORDERING_OPERATORS,
    _PRESENCE_OPERATORS,
    CRLExpression,
    CRLFieldReference,
    CRLLiteral,
    CRLOperator,
    CRLResultLabel,
    CRLRule,
    CRLSetLiteral,
    CRLValueType,
)
from intentics.runtime._internal.projection import ConstitutionalEvaluationInput
from intentics.runtime._internal.result import RuntimeErrorDetail
from intentics.runtime._internal.validation import _require_non_empty_str

# The CRL language version this evaluator implements (RFC-0005 §11).
_SUPPORTED_CRL_VERSION = "1"

# Error codes carried on a CRLEvaluationError.detail.
_CODE_UNSUPPORTED = "unsupported"
_CODE_MALFORMED = "malformed_rule"
_CODE_UNSUPPORTED_VERSION = "unsupported_crl_version"

# A three-valued logic value is represented as ``bool | None`` where None is
# UNKNOWN. The root value maps to a CRL result label (RFC-0005 §15).
_LABEL_BY_TRUTH = {
    True: CRLResultLabel.GRANTED,
    False: CRLResultLabel.NOT_GRANTED,
    None: CRLResultLabel.INDETERMINATE,
}


class CRLEvaluationError(Exception):
    """A structured error raised when a rule cannot be evaluated.

    This covers a malformed rule or an operator not supported by this evaluator.
    Per RFC-0005 §17 such a condition is **never** a verdict: it is an error, not
    ``not_granted``. The ``detail`` is a :class:`RuntimeErrorDetail`.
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


@dataclass(frozen=True, slots=True)
class CRLEvaluationResult:
    """The result of evaluating one CRL rule against one closed input.

    It carries the CRL result state (RFC-0005 §15), the rule's identity, the
    trace identifier of the input it was evaluated against, and an optional
    human-readable ``reason`` (populated for ``indeterminate`` to record why —
    a missing field or a type mismatch). It carries **no timestamp**: evaluation
    is a pure function and reads no clock (RFC-0005 §18).

    This is a single-rule CRL result, not an operational status and not a
    constitutional decision.
    """

    result: CRLResultLabel
    rule_id: str
    rule_version: str
    trace_id: str
    reason: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.result, CRLResultLabel):
            raise TypeError(
                f"result must be a CRLResultLabel, got {type(self.result).__name__}"
            )
        object.__setattr__(
            self, "rule_id", _require_non_empty_str(self.rule_id, "rule_id")
        )
        object.__setattr__(
            self,
            "rule_version",
            _require_non_empty_str(self.rule_version, "rule_version"),
        )
        object.__setattr__(
            self, "trace_id", _require_non_empty_str(self.trace_id, "trace_id")
        )
        if self.reason is not None and not isinstance(self.reason, str):
            raise TypeError(
                f"reason must be a str or None, got {type(self.reason).__name__}"
            )

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "result": self.result.value,
            "rule_id": self.rule_id,
            "rule_version": self.rule_version,
            "trace_id": self.trace_id,
        }
        if self.reason is not None:
            data["reason"] = self.reason
        return data


# A predicate result: a three-valued truth and an optional reason (for UNKNOWN).
_Outcome = tuple[bool | None, "str | None"]


class CRLPrimitiveEvaluator:
    """Evaluates a single CRL rule against a closed evaluation input.

    See the module docstring for scope and the RFC-0005 semantics it implements.
    The evaluator holds no state; it is a pure function object.
    """

    def evaluate(
        self, rule: CRLRule, evaluation_input: ConstitutionalEvaluationInput
    ) -> CRLEvaluationResult:
        """Evaluate ``rule`` against ``evaluation_input``.

        Returns a :class:`CRLEvaluationResult` with a ``granted`` /
        ``not_granted`` / ``indeterminate`` state. Raises
        :class:`CRLEvaluationError` if the rule is malformed or uses an operator
        this evaluator does not support (a connective, or an unknown op).
        """
        if not isinstance(rule, CRLRule):
            raise TypeError(f"rule must be a CRLRule, got {type(rule).__name__}")
        if not isinstance(evaluation_input, ConstitutionalEvaluationInput):
            raise TypeError(
                "evaluation_input must be a ConstitutionalEvaluationInput, "
                f"got {type(evaluation_input).__name__}"
            )
        # No silent version substitution (RFC-0005 §11).
        if rule.crl_version != _SUPPORTED_CRL_VERSION:
            raise CRLEvaluationError(
                _CODE_UNSUPPORTED_VERSION,
                f"crl_version {rule.crl_version!r} is not supported; this evaluator "
                f"implements CRL v{_SUPPORTED_CRL_VERSION}",
            )

        truth, reason = self._eval_expression(rule.expression, evaluation_input)
        return CRLEvaluationResult(
            result=_LABEL_BY_TRUTH[truth],
            rule_id=rule.rule_id,
            rule_version=rule.rule_version,
            trace_id=evaluation_input.trace_id,
            reason=reason if truth is None else None,
        )

    # -- expression dispatch ------------------------------------------------

    def _eval_expression(
        self, expr: CRLExpression, inp: ConstitutionalEvaluationInput
    ) -> _Outcome:
        op = expr.operator
        if op in _NARY_CONNECTIVES:
            return self._eval_nary(op, expr, inp)
        if op is CRLOperator.NOT:
            return self._eval_not(expr, inp)
        if op in _PRESENCE_OPERATORS:
            return self._eval_presence(op, expr, inp)
        if op in _MEMBERSHIP_OPERATORS:
            return self._eval_membership(op, expr, inp)
        return self._eval_comparison(op, expr, inp)

    # -- composition (RFC-0005 §16, UNKNOWN absorbing) ----------------------

    def _eval_nary(
        self, op: CRLOperator, expr: CRLExpression, inp: ConstitutionalEvaluationInput
    ) -> _Outcome:
        operands = expr.operands
        if not operands:  # defensive; the model rejects an empty operand list
            raise CRLEvaluationError(
                _CODE_MALFORMED, f"{op.value!r} requires at least one operand"
            )
        truths: list[bool | None] = []
        unknown_reason: str | None = None
        for child in operands:
            truth, reason = self._eval_expression(child, inp)
            truths.append(truth)
            if truth is None and unknown_reason is None:
                unknown_reason = reason
        # UNKNOWN is absorbing in every connective (RFC-0005 §16): any child
        # UNKNOWN forces UNKNOWN, so a determinate operand never overrides it.
        if None in truths:
            return (None, unknown_reason or "a child expression is indeterminate")
        if op is CRLOperator.ALL:
            return (all(truths), None)  # conjunction over determinate children
        return (any(truths), None)  # ANY: disjunction over determinate children

    def _eval_not(
        self, expr: CRLExpression, inp: ConstitutionalEvaluationInput
    ) -> _Outcome:
        child = expr.operand
        if child is None:  # defensive; the model requires exactly one operand
            raise CRLEvaluationError(
                _CODE_MALFORMED, "'not' requires exactly one operand"
            )
        truth, reason = self._eval_expression(child, inp)
        # not(UNKNOWN) = UNKNOWN (RFC-0005 §16); reason preserved for UNKNOWN.
        return (_negate(truth), reason if truth is None else None)

    def _eval_presence(
        self, op: CRLOperator, expr: CRLExpression, inp: ConstitutionalEvaluationInput
    ) -> _Outcome:
        present, _ = self._resolve(inp, self._field(expr))
        # exists: TRUE iff present. missing: TRUE iff absent. Never UNKNOWN (§14).
        value = present if op is CRLOperator.EXISTS else not present
        return (value, None)

    def _eval_comparison(
        self, op: CRLOperator, expr: CRLExpression, inp: ConstitutionalEvaluationInput
    ) -> _Outcome:
        field_path = self._field(expr)
        present, field_value = self._resolve(inp, field_path)
        if not present:
            return (None, f"field {field_path!r} is missing")

        operand = expr.value
        if isinstance(operand, CRLFieldReference):
            return self._eval_field_to_field(op, field_value, operand, inp)
        if isinstance(operand, CRLLiteral):
            if op in _ORDERING_OPERATORS:
                truth = self._order(op, field_value, operand)
            else:  # equals / not_equals
                eq = self._typed_equal(field_value, operand)
                truth = eq if op is CRLOperator.EQUALS else _negate(eq)
            return self._determinate_or_type_mismatch(truth, field_path)
        raise CRLEvaluationError(
            _CODE_MALFORMED,
            f"comparison operand must be a literal or a field reference, "
            f"got {type(operand).__name__}",
        )

    def _eval_field_to_field(
        self,
        op: CRLOperator,
        field_value: object,
        operand: CRLFieldReference,
        inp: ConstitutionalEvaluationInput,
    ) -> _Outcome:
        if op in _ORDERING_OPERATORS:
            # Field-to-field ordering has no declared type to fix numeric vs.
            # string ordering; rather than guess (which could silently give wrong
            # results for numeric strings), it is deferred.
            raise CRLEvaluationError(
                _CODE_UNSUPPORTED,
                "a field-reference operand on an ordering operator is not "
                "supported by the primitive evaluator (deferred)",
            )
        present, other = self._resolve(inp, operand.path)
        if not present:
            return (None, f"operand field {operand.path!r} is missing")
        eq = _raw_equal(field_value, other)
        truth = eq if op is CRLOperator.EQUALS else _negate(eq)
        return self._determinate_or_type_mismatch(truth, operand.path)

    def _eval_membership(
        self, op: CRLOperator, expr: CRLExpression, inp: ConstitutionalEvaluationInput
    ) -> _Outcome:
        field_path = self._field(expr)
        present, field_value = self._resolve(inp, field_path)
        if not present:
            return (None, f"field {field_path!r} is missing")
        set_literal = expr.value
        if not isinstance(set_literal, CRLSetLiteral):
            raise CRLEvaluationError(
                _CODE_MALFORMED,
                f"{op.value!r} operand must be a set literal, "
                f"got {type(set_literal).__name__}",
            )
        # in ≡ any(equals(field, item)); a matched item wins over a type mismatch.
        found_unknown = False
        for item in set_literal.items:
            eq = self._typed_equal(field_value, item)
            if eq is True:
                in_value: bool | None = True
                break
            if eq is None:
                found_unknown = True
        else:
            in_value = None if found_unknown else False

        truth = in_value if op is CRLOperator.IN else _negate(in_value)
        if truth is None:
            return (
                None,
                f"field {field_path!r} value is not comparable (type mismatch)",
            )
        return (truth, None)

    def _determinate_or_type_mismatch(
        self, truth: bool | None, field_path: str
    ) -> _Outcome:
        if truth is None:
            return (
                None,
                f"field {field_path!r} value is not comparable (type mismatch)",
            )
        return (truth, None)

    # -- typed comparison helpers ------------------------------------------

    def _typed_equal(self, field_value: object, literal: CRLLiteral) -> bool | None:
        """Three-valued equality of an input value against a typed literal."""
        value_type = literal.value_type
        if value_type is CRLValueType.STRING:
            if _is_str(field_value):
                return field_value == literal.value
            return None
        if value_type is CRLValueType.BOOLEAN:
            if isinstance(field_value, bool):
                return field_value == literal.value
            return None
        # numeric (integer / decimal): the literal declares the numeric domain.
        literal_decimal = self._literal_decimal(literal)
        field_decimal = _to_decimal(field_value)
        if field_decimal is None:
            return None
        return literal_decimal == field_decimal

    def _order(
        self, op: CRLOperator, field_value: object, literal: CRLLiteral
    ) -> bool | None:
        value_type = literal.value_type
        if value_type is CRLValueType.BOOLEAN:
            # Ordering over boolean is malformed (§13); the model rejects this at
            # construction, so this is a defensive backstop.
            raise CRLEvaluationError(
                _CODE_MALFORMED, "ordering operators are not defined over boolean"
            )
        if value_type is CRLValueType.STRING:
            if _is_str(field_value):
                return _apply_order(op, field_value, literal.value)
            return None
        literal_decimal = self._literal_decimal(literal)
        field_decimal = _to_decimal(field_value)
        if field_decimal is None:
            return None
        return _apply_order(op, field_decimal, literal_decimal)

    def _literal_decimal(self, literal: CRLLiteral) -> Decimal:
        """Parse a numeric literal to an exact Decimal, or raise (malformed rule)."""
        raw = literal.value
        try:
            parsed = Decimal(raw)
        except (InvalidOperation, ValueError, TypeError):
            raise CRLEvaluationError(
                _CODE_MALFORMED,
                f"{literal.value_type.value} literal {raw!r} is not a valid number",
            ) from None
        if not parsed.is_finite():
            raise CRLEvaluationError(
                _CODE_MALFORMED,
                f"{literal.value_type.value} literal {raw!r} is not a finite number",
            )
        return parsed

    # -- path resolution ----------------------------------------------------

    def _resolve(
        self, inp: ConstitutionalEvaluationInput, path: str
    ) -> tuple[bool, object]:
        """Resolve a dotted path against the nact/context namespaces.

        Returns ``(present, value)``. A path that does not resolve to a present,
        non-null value is *missing* — the fail-safe direction (→ UNKNOWN for
        value operators). Full RFC-0006 §7.4 out-of-schema *rejection* is deferred
        to a future constitution/rule validation layer.
        """
        parts = path.split(".")
        root = parts[0]
        if root == "nact":
            current: object = inp.nact
        elif root == "context":
            current = inp.context
        else:
            return (False, None)
        for key in parts[1:]:
            if isinstance(current, Mapping) and key in current:
                current = current[key]
            else:
                return (False, None)
        if current is None:
            return (False, None)
        return (True, current)

    @staticmethod
    def _field(expr: CRLExpression) -> str:
        field = expr.field
        if field is None:  # pragma: no cover - model guarantees a predicate field
            raise CRLEvaluationError(
                _CODE_MALFORMED, f"operator {expr.operator.value!r} requires a field"
            )
        return field


def _negate(value: bool | None) -> bool | None:
    """Three-valued negation: not(UNKNOWN) = UNKNOWN (RFC-0005 §16)."""
    return None if value is None else not value


def _raw_equal(left: object, right: object) -> bool | None:
    """Equality of two untyped input values (field-to-field).

    Same-typed scalars compare by value; differing or structured operands are a
    runtime type mismatch → UNKNOWN. No numeric interpretation is applied, because
    neither operand declares a type.
    """
    if isinstance(left, bool) or isinstance(right, bool):
        if isinstance(left, bool) and isinstance(right, bool):
            return left == right
        return None
    if _is_str(left) and _is_str(right):
        return left == right
    return None


def _apply_order(op: CRLOperator, left: Any, right: Any) -> bool:
    if op is CRLOperator.GREATER_THAN:
        return bool(left > right)
    if op is CRLOperator.GREATER_THAN_OR_EQUAL:
        return bool(left >= right)
    if op is CRLOperator.LESS_THAN:
        return bool(left < right)
    return bool(left <= right)  # LESS_THAN_OR_EQUAL


def _is_str(value: object) -> bool:
    # bool is not a str; kept explicit for clarity alongside the numeric guards.
    return isinstance(value, str)


def _to_decimal(value: object) -> Decimal | None:
    """Interpret an untyped input value as an exact Decimal, or None (mismatch).

    Accepts a string-encoded number or a plain int. Rejects bool, float (IEEE-754
    is prohibited, §12), non-finite values, and anything else → None (→ UNKNOWN).
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, str):
        try:
            parsed = Decimal(value)
        except (InvalidOperation, ValueError):
            return None
        return parsed if parsed.is_finite() else None
    return None
