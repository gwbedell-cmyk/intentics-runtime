"""Private definition of the CRL rule loader.

The loader is the **admission path** for serialized Constitutional Rule Language
(CRL) rule documents (RFC-0005). It converts explicit serialized rule data — a
Python mapping, or optionally a JSON string — into a typed :class:`CRLRule`
(Sprint 9), validating structure and rejecting anything unrecognized.

Loading a rule is **not** evaluating a rule. The loader never compiles,
evaluates, verifies, executes, scores, judges, enforces, escalates, allows,
denies, grants, or decides. It admits well-formed rule *data* into the typed
model and nothing more; the returned object is descriptive.

Error behaviour is *structured*: any failure raises :class:`CRLRuleLoadError`,
which carries a :class:`RuntimeErrorDetail` (a machine-readable ``code`` and a
precise human-readable ``message``). The loader reuses that structured-error
value but deliberately does **not** wrap successful loads in a ``RuntimeResult``
envelope — the load result *is* a ``CRLRule``, so an envelope would be
unnecessary ceremony.

Unknown-field policy: **reject** (RFC-0005 §17 — "an unrecognized or extraneous
member ... MUST NOT be silently ignored"). Rejection is operator-aware and
recursive, so it also catches *misplaced* known keys (e.g. ``operands`` on a
predicate) that construction alone would silently drop.

This is a private module. Consumers must import the loader through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence

from intentics.runtime._internal.crl import (
    _COMPARISON_OPERATORS,
    _MEMBERSHIP_OPERATORS,
    _NARY_CONNECTIVES,
    _PRESENCE_OPERATORS,
    CRLOperator,
    CRLRule,
)
from intentics.runtime._internal.result import RuntimeErrorDetail

# Machine-readable error codes carried on a CRLRuleLoadError.detail.
_CODE_NOT_A_MAPPING = "not_a_mapping"
_CODE_MALFORMED_JSON = "malformed_json"
_CODE_UNKNOWN_FIELD = "unknown_field"
_CODE_MISSING_FIELD = "missing_field"
_CODE_INVALID_RULE = "invalid_rule"

# Recognized keys at each structural level (RFC-0005 §10, §21).
_RULE_KEYS = frozenset(
    {"crl_version", "rule_id", "rule_version", "expression", "metadata"}
)
_REQUIRED_RULE_KEYS = ("crl_version", "rule_id", "rule_version", "expression")
_LITERAL_KEYS = frozenset({"type", "literal"})
_SET_KEYS = frozenset({"type", "items"})
_FIELD_REF_KEYS = frozenset({"field"})


class CRLRuleLoadError(Exception):
    """A structured error raised when serialized CRL rule data cannot be loaded.

    The ``detail`` is a :class:`RuntimeErrorDetail` carrying a machine-readable
    ``code`` and a precise ``message``. This is a loading/admission failure — it
    says the *data* is not a well-formed CRL rule; it is never a constitutional
    verdict.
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


class CRLRuleLoader:
    """Loads serialized CRL rule data into typed :class:`CRLRule` objects.

    The loader validates structure (required fields, recognized operators,
    well-formed operands and metadata) and rejects unknown or misplaced fields
    (RFC-0005 §17), then delegates construction to the Sprint 9 model. It admits
    data into the model; it evaluates nothing.
    """

    def load(self, data: object) -> CRLRule:
        """Load a serialized rule mapping into a :class:`CRLRule`.

        Raises :class:`CRLRuleLoadError` (structured) if the data is not a
        well-formed CRL rule.
        """
        mapping = self._require_mapping(data, "rule")
        self._reject_unknown_keys(mapping, _RULE_KEYS, "rule")
        self._require_present(mapping)
        expression = mapping.get("expression")
        if isinstance(expression, Mapping):
            self._reject_unknown_expression_keys(expression)
        try:
            return CRLRule.from_dict(mapping)
        except (ValueError, TypeError) as exc:
            raise CRLRuleLoadError(_CODE_INVALID_RULE, str(exc)) from exc

    def load_json(self, text: str) -> CRLRule:
        """Parse a JSON string and load it as a CRL rule.

        Malformed JSON raises :class:`CRLRuleLoadError` with the
        ``malformed_json`` code; otherwise this delegates to :meth:`load`.
        """
        if not isinstance(text, str):
            raise CRLRuleLoadError(
                _CODE_NOT_A_MAPPING,
                f"CRL rule JSON must be a str, got {type(text).__name__}",
            )
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise CRLRuleLoadError(
                _CODE_MALFORMED_JSON, f"malformed JSON: {exc}"
            ) from exc
        return self.load(data)

    # -- structural checks --------------------------------------------------

    def _require_mapping(self, data: object, context: str) -> Mapping[str, object]:
        if not isinstance(data, Mapping):
            raise CRLRuleLoadError(
                _CODE_NOT_A_MAPPING,
                f"CRL {context} data must be a mapping, got {type(data).__name__}",
            )
        return data

    def _require_present(self, data: Mapping[str, object]) -> None:
        missing = [key for key in _REQUIRED_RULE_KEYS if key not in data]
        if missing:
            raise CRLRuleLoadError(
                _CODE_MISSING_FIELD,
                f"CRL rule is missing required field(s): {', '.join(missing)}",
                {"missing": ",".join(missing)},
            )

    def _reject_unknown_keys(
        self, data: Mapping[str, object], allowed: frozenset[str], context: str
    ) -> None:
        unknown = sorted(key for key in data if key not in allowed)
        if unknown:
            raise CRLRuleLoadError(
                _CODE_UNKNOWN_FIELD,
                f"CRL {context} has unknown field(s): {', '.join(unknown)} "
                f"(RFC-0005 section 17 rejects unrecognized members)",
                {"unknown": ",".join(unknown)},
            )

    def _reject_unknown_expression_keys(self, data: Mapping[str, object]) -> None:
        op_value = data.get("op")
        if not isinstance(op_value, str):
            return  # let CRLRule.from_dict raise the precise error
        try:
            op = CRLOperator(op_value)
        except ValueError:
            return  # unrecognized operator: from_dict raises the precise error
        self._reject_unknown_keys(data, self._allowed_expression_keys(op), "expression")

        value = data.get("value")
        if isinstance(value, Mapping):
            self._reject_unknown_operand_keys(value)
        operands = data.get("operands")
        if isinstance(operands, Sequence) and not isinstance(operands, str):
            for child in operands:
                if isinstance(child, Mapping):
                    self._reject_unknown_expression_keys(child)
        operand = data.get("operand")
        if isinstance(operand, Mapping):
            self._reject_unknown_expression_keys(operand)

    def _allowed_expression_keys(self, op: CRLOperator) -> frozenset[str]:
        if op in _PRESENCE_OPERATORS:
            return frozenset({"op", "field"})
        if op in _COMPARISON_OPERATORS or op in _MEMBERSHIP_OPERATORS:
            return frozenset({"op", "field", "value"})
        if op in _NARY_CONNECTIVES:
            return frozenset({"op", "operands"})
        return frozenset({"op", "operand"})  # CRLOperator.NOT

    def _reject_unknown_operand_keys(self, data: Mapping[str, object]) -> None:
        if "field" in data:
            self._reject_unknown_keys(data, _FIELD_REF_KEYS, "field reference")
            return
        if data.get("type") == "set":
            self._reject_unknown_keys(data, _SET_KEYS, "set literal")
            items = data.get("items")
            if isinstance(items, Sequence) and not isinstance(items, str):
                for item in items:
                    if isinstance(item, Mapping):
                        self._reject_unknown_keys(item, _LITERAL_KEYS, "literal")
            return
        if "type" in data:
            self._reject_unknown_keys(data, _LITERAL_KEYS, "literal")
