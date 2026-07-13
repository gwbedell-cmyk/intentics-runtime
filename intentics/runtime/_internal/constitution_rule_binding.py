"""Private definition of the Constitution rule-to-CRL binding adapter.

This module implements the narrow, **fail-closed** adapter (RFC-0003 / RFC-0005)
that converts a Constitution-layer **opaque rule string** into an existing typed
:class:`CRLRule` object suitable for later evaluation. Per the CTO Decision-C1
ruling it binds only the two RFC-0003 component kinds that actually carry an opaque
CRL rule string — a ``ConstitutionConstraint.rule`` and a ``ConstitutionBoundary.rule``
(a ``ConstitutionRequirement`` is a presence/integrity obligation, RFC-0003 §3.4, and
carries no rule). The binder itself is field-agnostic: it takes a rule *string* and
answers exactly one question:

    Can this Constitution rule string be parsed and represented as a valid CRL rule?

It never answers whether the rule evaluates to true, whether a constraint/boundary is
satisfied, whether an NAct is legitimate, or whether execution may proceed. Binding a
rule is **not** evaluating a rule.

**Reuse, not reinvention.** The projection into the CRL model and its structural
validation are delegated verbatim to the Sprint 10 :class:`CRLRuleLoader` (which admits
a parsed mapping via :meth:`CRLRuleLoader.load`); this module invents no second CRL
schema, adds no operator/vocabulary/alias/coercion, and normalizes or repairs nothing.
Its only added responsibility is **strict JSON parsing**: the loader's own JSON path
uses a permissive ``json.loads`` that silently keeps the last of duplicate object keys
and accepts the non-standard ``NaN``/``Infinity`` tokens, so this binder parses with
duplicate-key, non-finite-token, and non-finite-float guards before delegating.

**Security invariant.** The rule string is declarative data only. Binding parses JSON
into fixed CRL domain objects through a closed, RFC-defined dispatch (the loader's
operator enum); it performs no dynamic import, reflection, ``eval``/``exec``, object
deserialization, template interpretation, or network/registry/filesystem/environment
access. An unknown discriminator fails closed.

Error behaviour is *structured*: any failure raises
:class:`ConstitutionRuleBindingError` carrying a :class:`RuntimeErrorDetail`, preserving
the distinction between malformed JSON, structurally unsupported JSON, valid JSON that
does not define a valid CRL rule, and an internal binding failure. Following the loader
convention, a successful bind returns the :class:`CRLRule` directly — no envelope.

This is a private module. Consumers must import the binder through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from typing import Any

from intentics.runtime._internal.crl import CRLRule
from intentics.runtime._internal.crl_loader import CRLRuleLoader, CRLRuleLoadError
from intentics.runtime._internal.result import RuntimeErrorDetail

# Machine-readable error codes carried on a ConstitutionRuleBindingError.detail.
# They preserve the four required buckets: input error; malformed JSON (with the
# duplicate-key sub-case); structurally unsupported JSON; valid JSON that is not a valid
# CRL rule; and an unexpected internal failure.
_CODE_INVALID_RULE = "invalid_rule"
_CODE_MALFORMED_RULE_JSON = "malformed_rule_json"
_CODE_DUPLICATE_JSON_KEY = "duplicate_json_key"
_CODE_UNSUPPORTED_RULE_SHAPE = "unsupported_rule_shape"
_CODE_INVALID_CRL_RULE = "invalid_crl_rule"
_CODE_RULE_BINDING_FAILED = "rule_binding_failed"

# Loader admission codes (RFC-0005 §17) mapped to binder codes. A non-mapping is a shape
# problem; every other admission failure means valid JSON that is not a valid CRL rule.
_LOADER_CODE_MAP = {
    "not_a_mapping": _CODE_UNSUPPORTED_RULE_SHAPE,
    "unknown_field": _CODE_INVALID_CRL_RULE,
    "missing_field": _CODE_INVALID_CRL_RULE,
    "invalid_rule": _CODE_INVALID_CRL_RULE,
    "malformed_json": _CODE_MALFORMED_RULE_JSON,
}


class ConstitutionRuleBindingError(Exception):
    """A structured error raised when a Constitution rule string cannot be bound.

    The ``detail`` is a :class:`RuntimeErrorDetail` carrying a machine-readable
    ``code`` and a precise ``message``. This is a *binding/admission* failure — it
    says the rule string is not a well-formed CRL rule; it is never a constitutional
    verdict, and it never reports that a rule evaluated to any result.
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


class _StrictJSONError(Exception):
    """Internal signal raised by the strict JSON hooks; never escapes this module."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """``object_pairs_hook`` that rejects duplicate keys in any JSON object."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _StrictJSONError(
                _CODE_DUPLICATE_JSON_KEY,
                f"the rule JSON contains a duplicate object key: {key!r}",
            )
        result[key] = value
    return result


def _reject_non_finite_token(token: str) -> float:
    """``parse_constant`` that rejects the non-standard NaN/Infinity JSON tokens."""
    raise _StrictJSONError(
        _CODE_MALFORMED_RULE_JSON,
        f"the rule JSON contains a non-finite number token ({token}); "
        "NaN and Infinity are not valid JSON",
    )


def _reject_non_finite_float(text: str) -> float:
    """``parse_float`` that rejects overflow floats (e.g. ``1e999`` -> inf)."""
    value = float(text)
    if not math.isfinite(value):
        raise _StrictJSONError(
            _CODE_MALFORMED_RULE_JSON,
            "the rule JSON contains a non-finite number; "
            "NaN and Infinity are not valid JSON",
        )
    return value


def _json_kind(value: object) -> str:
    """A stable, non-leaking name for a top-level JSON value that is not an object."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, str):
        return "string"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, list):
        return "array"
    return type(value).__name__


class ConstitutionRuleBinder:
    """Binds a Constitution opaque rule string to a typed :class:`CRLRule`.

    Deterministic and fail-closed: it holds no mutable state, reads no clock, opens no
    file, touches no network, preserves its input string, and returns equal results for
    equal inputs. It parses the rule string as strict JSON and delegates projection and
    structural validation to the existing :class:`CRLRuleLoader`; it evaluates nothing.
    """

    def __init__(self) -> None:
        # The loader is stateless; a single shared instance keeps binding pure.
        self._loader = CRLRuleLoader()

    def bind(self, rule: str) -> CRLRule:
        """Bind an opaque Constitution ``rule`` string to a :class:`CRLRule`.

        Raises :class:`ConstitutionRuleBindingError` (structured) if the rule is not a
        non-empty string, is not well-formed JSON, is not a JSON object, or does not
        define a valid CRL rule.
        """
        text = self._require_rule_string(rule)
        parsed = self._parse_strict_json(text)
        if not isinstance(parsed, Mapping):
            raise ConstitutionRuleBindingError(
                _CODE_UNSUPPORTED_RULE_SHAPE,
                "a Constitution rule must be a JSON object, "
                f"got a JSON {_json_kind(parsed)}",
            )
        return self._project(parsed)

    # -- steps --------------------------------------------------------------

    def _require_rule_string(self, rule: object) -> str:
        if not isinstance(rule, str):
            raise ConstitutionRuleBindingError(
                _CODE_INVALID_RULE,
                f"a Constitution rule must be a str, got {type(rule).__name__}",
            )
        if not rule.strip():
            raise ConstitutionRuleBindingError(
                _CODE_INVALID_RULE,
                "a Constitution rule must be a non-empty, non-whitespace string",
            )
        return rule

    def _parse_strict_json(self, text: str) -> object:
        try:
            return json.loads(
                text,
                object_pairs_hook=_reject_duplicate_keys,
                parse_constant=_reject_non_finite_token,
                parse_float=_reject_non_finite_float,
            )
        except _StrictJSONError as exc:
            raise ConstitutionRuleBindingError(exc.code, exc.message) from None
        except json.JSONDecodeError:
            raise ConstitutionRuleBindingError(
                _CODE_MALFORMED_RULE_JSON,
                "the Constitution rule string is not well-formed JSON",
            ) from None

    def _project(self, parsed: Mapping[str, Any]) -> CRLRule:
        try:
            return self._loader.load(parsed)
        except CRLRuleLoadError as exc:
            code = _LOADER_CODE_MAP.get(exc.code, _CODE_INVALID_CRL_RULE)
            message = (
                "the Constitution rule is valid JSON but does not define a valid "
                "CRL rule"
                if code == _CODE_INVALID_CRL_RULE
                else "the Constitution rule JSON is not a supported CRL rule shape"
            )
            raise ConstitutionRuleBindingError(
                code, message, {"cause": exc.code}
            ) from exc
        except Exception as exc:  # defensive: never leak an internal exception
            raise ConstitutionRuleBindingError(
                _CODE_RULE_BINDING_FAILED,
                "the Constitution rule could not be bound to a CRL rule",
            ) from exc
