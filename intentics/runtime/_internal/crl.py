"""Private definitions of the Constitutional Rule Language (CRL) object model.

This module provides a **typed, immutable, descriptive** representation of a CRL
rule, aligned with **RFC-0005**. It exists so the Runtime has a safe, explicit
structure for a rule *before* any evaluator is built. It represents a rule; it
does not run one.

A CRL rule object **decides nothing**. This module never parses text, compiles,
evaluates, verifies, executes, scores, judges, enforces, escalates, allows,
denies, grants, infers a missing fact, or inspects request data. Its only logic
is *structural* validation (RFC-0005 §10, §13, §17) and *explicit* dict-based
serialization matching RFC-0005 §21.

RFC-0005 result labels (``granted`` / ``not_granted`` / ``indeterminate``) are
represented structurally as :class:`CRLResultLabel` so the vocabulary exists in
the type system, but **nothing here produces one** — producing a result is
evaluation, which is out of scope for this sprint.

Design decisions where RFC-0005 leaves representation open (kept to the smallest
structurally useful option, per the sprint brief):

* ``crl_version`` / ``rule_id`` / ``rule_version`` are validated ``str`` fields,
  not dedicated wrapper types — RFC-0005 §11 treats them as strings.
* A single recursive :class:`CRLExpression` node represents both predicates and
  connectives (RFC-0005 §10), rather than a class hierarchy.
* ``metadata`` on a rule is a Runtime-level descriptive annotation, not part of
  RFC-0005's normative rule structure; it never affects meaning.

This is a private module. Consumers must import the CRL rule model through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from enum import Enum
from typing import Any

from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_object_tuple,
    _freeze_str_mapping,
    _require_field,
    _require_mapping,
    _require_non_empty_str,
)


class CRLOperator(Enum):
    """The operators defined by RFC-0005 §13. No others exist.

    Membership in this enum is exactly the RFC-0005 v1 operator set; an
    unrecognized operator name cannot be represented and fails clearly.
    """

    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    GREATER_THAN = "greater_than"
    GREATER_THAN_OR_EQUAL = "greater_than_or_equal"
    LESS_THAN = "less_than"
    LESS_THAN_OR_EQUAL = "less_than_or_equal"
    IN = "in"
    NOT_IN = "not_in"
    EXISTS = "exists"
    MISSING = "missing"
    ALL = "all"
    ANY = "any"
    NOT = "not"


class CRLValueType(Enum):
    """The four primitive value types of RFC-0005 §12."""

    STRING = "string"
    INTEGER = "integer"
    DECIMAL = "decimal"
    BOOLEAN = "boolean"


class CRLResultLabel(Enum):
    """The three result labels of RFC-0005 §15 — represented structurally only.

    These values exist so the vocabulary is typed, but **no code in this module
    produces one**. Producing a result is evaluation, which is out of scope: the
    rule model describes a rule, it does not adjudicate it.
    """

    GRANTED = "granted"
    NOT_GRANTED = "not_granted"
    INDETERMINATE = "indeterminate"


# Operator categories (RFC-0005 §13). Private: used only for structural checks.
_ORDERING_OPERATORS = frozenset(
    {
        CRLOperator.GREATER_THAN,
        CRLOperator.GREATER_THAN_OR_EQUAL,
        CRLOperator.LESS_THAN,
        CRLOperator.LESS_THAN_OR_EQUAL,
    }
)
_COMPARISON_OPERATORS = frozenset(
    {CRLOperator.EQUALS, CRLOperator.NOT_EQUALS} | set(_ORDERING_OPERATORS)
)
_MEMBERSHIP_OPERATORS = frozenset({CRLOperator.IN, CRLOperator.NOT_IN})
_PRESENCE_OPERATORS = frozenset({CRLOperator.EXISTS, CRLOperator.MISSING})
_PREDICATE_OPERATORS = frozenset(
    set(_COMPARISON_OPERATORS) | set(_MEMBERSHIP_OPERATORS) | set(_PRESENCE_OPERATORS)
)
_NARY_CONNECTIVES = frozenset({CRLOperator.ALL, CRLOperator.ANY})


def _parse_operator(value: object, context: str) -> CRLOperator:
    """Coerce a serialized operator name into a :class:`CRLOperator`."""
    if isinstance(value, CRLOperator):
        return value
    try:
        return CRLOperator(value)
    except ValueError:
        raise ValueError(
            f"{context} has an unrecognized CRL operator: {value!r}"
        ) from None


def _parse_value_type(value: object, context: str) -> CRLValueType:
    """Coerce a serialized value-type name into a :class:`CRLValueType`."""
    if isinstance(value, CRLValueType):
        return value
    try:
        return CRLValueType(value)
    except ValueError:
        raise ValueError(
            f"{context} has an unrecognized CRL value type: {value!r}"
        ) from None


@dataclass(frozen=True, slots=True)
class CRLLiteral:
    """A typed scalar literal (RFC-0005 §12, §21).

    ``value_type`` is one of the four primitives. ``value`` holds the literal in
    its RFC-0005 serialized form: a ``bool`` for ``boolean``; a ``str`` for
    ``string``, and — because integers and decimals are string-encoded to
    preserve exactness (RFC-0005 §21) — a ``str`` for ``integer``/``decimal`` as
    well. This model stores the literal descriptively; it does not parse or
    interpret its numeric value.
    """

    value_type: CRLValueType
    value: str | bool

    def __post_init__(self) -> None:
        if not isinstance(self.value_type, CRLValueType):
            raise TypeError(
                f"value_type must be a CRLValueType, "
                f"got {type(self.value_type).__name__}"
            )
        if self.value_type is CRLValueType.BOOLEAN:
            if not isinstance(self.value, bool):
                raise TypeError("a boolean literal's value must be a bool")
        else:
            if isinstance(self.value, bool) or not isinstance(self.value, str):
                raise TypeError(
                    f"a {self.value_type.value} literal's value must be a str"
                )
            if self.value_type is not CRLValueType.STRING and not self.value:
                raise ValueError(
                    f"a {self.value_type.value} literal must be a non-empty str"
                )

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.value_type.value, "literal": self.value}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CRLLiteral:
        data = _require_mapping(data, cls.__name__)
        return cls(
            value_type=_parse_value_type(
                _require_field(data, "type", cls.__name__), cls.__name__
            ),
            value=_require_field(data, "literal", cls.__name__),
        )


@dataclass(frozen=True, slots=True)
class CRLSetLiteral:
    """A set literal — the only operand allowed for ``in`` / ``not_in``.

    (RFC-0005 §12; a set may be empty, RFC-0005 v1.1 §12.) The model stores the
    member literals; it performs no membership test.
    """

    items: Sequence[CRLLiteral] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "items", _freeze_object_tuple(self.items, CRLLiteral, "items")
        )

    def to_dict(self) -> dict[str, Any]:
        return {"type": "set", "items": [item.to_dict() for item in self.items]}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CRLSetLiteral:
        data = _require_mapping(data, cls.__name__)
        raw_items = _require_field(data, "items", cls.__name__)
        if isinstance(raw_items, str) or not isinstance(raw_items, Sequence):
            raise TypeError(f"{cls.__name__} 'items' must be a sequence")
        return cls(items=tuple(CRLLiteral.from_dict(item) for item in raw_items))


@dataclass(frozen=True, slots=True)
class CRLFieldReference:
    """A reference, by path, to a field of the closed evaluation input.

    (RFC-0005 §9; the concrete path schema is RFC-0006.) This model stores the
    path string only. It never resolves the path, reads the input, or infers a
    missing fact.
    """

    path: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "path", _require_non_empty_str(self.path, "path"))

    def to_dict(self) -> dict[str, Any]:
        return {"field": self.path}


# An operand of a predicate: a literal, a set literal, or a field reference.
CRLOperand = CRLLiteral | CRLSetLiteral | CRLFieldReference
_OPERAND_TYPES = (CRLLiteral, CRLSetLiteral, CRLFieldReference)


def _operand_to_dict(operand: CRLOperand) -> dict[str, Any]:
    return operand.to_dict()


def _parse_operand(data: object, context: str) -> CRLOperand:
    """Read a predicate operand: a field reference, set literal, or literal."""
    data = _require_mapping(data, f"{context} operand")
    if "field" in data:
        return CRLFieldReference(path=_require_field(data, "field", context))
    if data.get("type") == "set":
        return CRLSetLiteral.from_dict(data)
    if "type" in data:
        return CRLLiteral.from_dict(data)
    raise ValueError(
        f"{context} operand must be a literal, set literal, or field reference"
    )


@dataclass(frozen=True, slots=True)
class CRLExpression:
    """One node of a CRL rule's expression tree (RFC-0005 §10).

    A node is either a **predicate** (a comparison/membership/presence operator
    over a subject ``field``, with an operand ``value`` where the operator takes
    one) or a **connective** (``all``/``any`` over ``operands``, or ``not`` over a
    single ``operand``). Exactly the members appropriate to the operator may be
    set; structural validation enforces this (RFC-0005 §10, §17). The node holds
    no result and computes nothing — it *describes* what a future evaluator would
    look at.
    """

    operator: CRLOperator
    field: str | None = None
    value: CRLOperand | None = None
    operands: Sequence[CRLExpression] = ()
    operand: CRLExpression | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.operator, CRLOperator):
            raise TypeError(
                f"operator must be a CRLOperator, got {type(self.operator).__name__}"
            )
        object.__setattr__(
            self,
            "operands",
            _freeze_object_tuple(self.operands, CRLExpression, "operands"),
        )
        if self.field is not None:
            object.__setattr__(
                self, "field", _require_non_empty_str(self.field, "field")
            )
        if self.value is not None and not isinstance(self.value, _OPERAND_TYPES):
            raise TypeError(
                "value must be a CRLLiteral, CRLSetLiteral, or CRLFieldReference, "
                f"got {type(self.value).__name__}"
            )
        if self.operand is not None and not isinstance(self.operand, CRLExpression):
            raise TypeError(
                f"operand must be a CRLExpression, got {type(self.operand).__name__}"
            )

        op = self.operator
        if op in _PREDICATE_OPERATORS:
            self._validate_predicate(op)
        elif op in _NARY_CONNECTIVES:
            self._validate_nary(op)
        else:  # CRLOperator.NOT
            self._validate_unary()

    def _validate_predicate(self, op: CRLOperator) -> None:
        if self.field is None:
            raise ValueError(f"operator '{op.value}' requires a 'field'")
        if self.operands:
            raise ValueError(f"operator '{op.value}' must not carry 'operands'")
        if self.operand is not None:
            raise ValueError(f"operator '{op.value}' must not carry an 'operand'")

        if op in _PRESENCE_OPERATORS:
            if self.value is not None:
                raise ValueError(f"operator '{op.value}' must not carry a 'value'")
            return

        if self.value is None:
            raise ValueError(f"operator '{op.value}' requires a 'value'")

        if op in _MEMBERSHIP_OPERATORS:
            if not isinstance(self.value, CRLSetLiteral):
                raise ValueError(
                    f"operator '{op.value}' requires a set-literal 'value'"
                )
            return

        # Comparison operator: operand is a scalar literal or a field reference.
        if isinstance(self.value, CRLSetLiteral):
            raise ValueError(
                f"operator '{op.value}' must not carry a set-literal 'value'"
            )
        if (
            op in _ORDERING_OPERATORS
            and isinstance(self.value, CRLLiteral)
            and self.value.value_type is CRLValueType.BOOLEAN
        ):
            raise ValueError(
                f"ordering operator '{op.value}' cannot compare a boolean literal"
            )

    def _validate_nary(self, op: CRLOperator) -> None:
        self._reject_predicate_members(op)
        if self.operand is not None:
            raise ValueError(f"operator '{op.value}' must not carry an 'operand'")
        if not self.operands:
            raise ValueError(f"operator '{op.value}' requires at least one operand")

    def _validate_unary(self) -> None:
        self._reject_predicate_members(CRLOperator.NOT)
        if self.operands:
            raise ValueError("operator 'not' must not carry 'operands'")
        if self.operand is None:
            raise ValueError("operator 'not' requires exactly one 'operand'")

    def _reject_predicate_members(self, op: CRLOperator) -> None:
        if self.field is not None:
            raise ValueError(f"operator '{op.value}' must not carry a 'field'")
        if self.value is not None:
            raise ValueError(f"operator '{op.value}' must not carry a 'value'")

    def to_dict(self) -> dict[str, Any]:
        op = self.operator
        if op in _NARY_CONNECTIVES:
            return {
                "op": op.value,
                "operands": [child.to_dict() for child in self.operands],
            }
        if op is CRLOperator.NOT:
            assert self.operand is not None  # guaranteed by validation
            return {"op": op.value, "operand": self.operand.to_dict()}
        data: dict[str, Any] = {"op": op.value, "field": self.field}
        if self.value is not None:
            data["value"] = _operand_to_dict(self.value)
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CRLExpression:
        data = _require_mapping(data, cls.__name__)
        op = _parse_operator(_require_field(data, "op", cls.__name__), cls.__name__)
        if op in _NARY_CONNECTIVES:
            raw = _require_field(data, "operands", cls.__name__)
            if isinstance(raw, str) or not isinstance(raw, Sequence):
                raise TypeError(f"{cls.__name__} 'operands' must be a sequence")
            return cls(
                operator=op,
                operands=tuple(cls.from_dict(child) for child in raw),
            )
        if op is CRLOperator.NOT:
            return cls(
                operator=op,
                operand=cls.from_dict(_require_field(data, "operand", cls.__name__)),
            )
        value: CRLOperand | None = None
        if "value" in data:
            value = _parse_operand(data["value"], cls.__name__)
        return cls(
            operator=op,
            field=_require_field(data, "field", cls.__name__),
            value=value,
        )


@dataclass(frozen=True, slots=True)
class CRLRule:
    """A CRL rule (RFC-0005 §10): a versioned, identified expression tree.

    The rule names the language version it is written in, its own identifier and
    content version, and the root :class:`CRLExpression`. It carries optional
    Runtime-level descriptive ``metadata`` (not part of RFC-0005's normative rule
    structure). The rule is descriptive only: it holds no result and exposes no
    method that evaluates, compiles, or decides anything.
    """

    crl_version: str
    rule_id: str
    rule_version: str
    expression: CRLExpression
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "crl_version", _require_non_empty_str(self.crl_version, "crl_version")
        )
        object.__setattr__(
            self, "rule_id", _require_non_empty_str(self.rule_id, "rule_id")
        )
        object.__setattr__(
            self,
            "rule_version",
            _require_non_empty_str(self.rule_version, "rule_version"),
        )
        if not isinstance(self.expression, CRLExpression):
            raise TypeError(
                f"expression must be a CRLExpression, "
                f"got {type(self.expression).__name__}"
            )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "crl_version": self.crl_version,
            "rule_id": self.rule_id,
            "rule_version": self.rule_version,
            "expression": self.expression.to_dict(),
        }
        if self.metadata:
            data["metadata"] = dict(self.metadata)
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CRLRule:
        data = _require_mapping(data, cls.__name__)
        return cls(
            crl_version=_require_field(data, "crl_version", cls.__name__),
            rule_id=_require_field(data, "rule_id", cls.__name__),
            rule_version=_require_field(data, "rule_version", cls.__name__),
            expression=CRLExpression.from_dict(
                _require_field(data, "expression", cls.__name__)
            ),
            metadata=data.get("metadata", _EMPTY_STR_MAP),
        )
