"""Tests for the CRL rule set (Sprint 11).

Everything here consumes the rule set through the **public** Runtime API
(``intentics.runtime``). The tests prove that loaded ``CRLRule`` objects can be
added, deduplicated, retrieved, listed, and checked for existence, that invalid
use fails with clear structured errors, and that the set is descriptive only — it
evaluates and decides nothing.
"""

from __future__ import annotations

from typing import Any

import pytest

from intentics.runtime import (
    CRLExpression,
    CRLLiteral,
    CRLOperator,
    CRLRule,
    CRLRuleNotFoundError,
    CRLRuleSet,
    CRLRuleSetError,
    CRLValueType,
    DuplicateCRLRuleError,
)


def _rule(rule_id: str = "min-age", rule_version: str = "1") -> CRLRule:
    return CRLRule(
        crl_version="1",
        rule_id=rule_id,
        rule_version=rule_version,
        expression=CRLExpression(
            operator=CRLOperator.GREATER_THAN_OR_EQUAL,
            field="action.subject.age",
            value=CRLLiteral(CRLValueType.INTEGER, "18"),
        ),
    )


# ---------------------------------------------------------------------------
# Adding and retrieving
# ---------------------------------------------------------------------------


def test_add_and_get_single_rule() -> None:
    rule_set = CRLRuleSet()
    rule = _rule()
    rule_set.add(rule)
    assert rule_set.get("min-age") is rule
    assert len(rule_set) == 1


def test_add_multiple_via_add_all() -> None:
    rule_set = CRLRuleSet()
    rule_set.add_all([_rule("a"), _rule("b"), _rule("c")])
    assert rule_set.identifiers() == ("a", "b", "c")


def test_constructor_seeds_rules() -> None:
    rule_set = CRLRuleSet([_rule("a"), _rule("b")])
    assert len(rule_set) == 2
    assert set(rule_set.identifiers()) == {"a", "b"}


def test_list_all_rules_preserves_insertion_order() -> None:
    rules = [_rule("x"), _rule("y"), _rule("z")]
    rule_set = CRLRuleSet(rules)
    assert rule_set.rules() == tuple(rules)


def test_iteration_and_len() -> None:
    rule_set = CRLRuleSet([_rule("a"), _rule("b")])
    assert [rule.rule_id for rule in rule_set] == ["a", "b"]
    assert len(rule_set) == 2


# ---------------------------------------------------------------------------
# Existence checks
# ---------------------------------------------------------------------------


def test_contains_method() -> None:
    rule_set = CRLRuleSet([_rule("a")])
    assert rule_set.contains("a") is True
    assert rule_set.contains("b") is False


def test_contains_operator() -> None:
    rule_set = CRLRuleSet([_rule("a")])
    assert "a" in rule_set
    assert "b" not in rule_set
    assert 123 not in rule_set  # non-str never contained, and does not raise


# ---------------------------------------------------------------------------
# Rule identity policy: rule_id (RFC-0005 §11)
# ---------------------------------------------------------------------------


def test_duplicate_rule_id_is_rejected() -> None:
    rule_set = CRLRuleSet([_rule("min-age")])
    with pytest.raises(DuplicateCRLRuleError) as exc:
        rule_set.add(_rule("min-age"))
    assert exc.value.rule_id == "min-age"


def test_duplicate_rule_id_rejected_regardless_of_version() -> None:
    # Identity is rule_id only; a different rule_version is still a duplicate.
    rule_set = CRLRuleSet([_rule("min-age", rule_version="1")])
    with pytest.raises(DuplicateCRLRuleError):
        rule_set.add(_rule("min-age", rule_version="2"))


def test_same_expression_different_rule_id_coexists() -> None:
    rule_set = CRLRuleSet([_rule("a"), _rule("b")])
    assert len(rule_set) == 2


def test_stored_rule_retains_its_version() -> None:
    # Version is carried on the rule (descriptive), just not an identity axis.
    rule_set = CRLRuleSet([_rule("min-age", rule_version="7")])
    assert rule_set.get("min-age").rule_version == "7"


# ---------------------------------------------------------------------------
# Structured error behavior
# ---------------------------------------------------------------------------


def test_missing_lookup_fails_clearly() -> None:
    rule_set = CRLRuleSet()
    with pytest.raises(CRLRuleNotFoundError) as exc:
        rule_set.get("absent")
    assert exc.value.rule_id == "absent"


def test_add_rejects_non_rule() -> None:
    rule_set = CRLRuleSet()
    with pytest.raises(TypeError, match="rule must be a CRLRule"):
        _construct_add(rule_set, "not-a-rule")


def test_get_rejects_non_str_identifier() -> None:
    rule_set = CRLRuleSet([_rule("a")])
    with pytest.raises(TypeError, match="rule_id must be a str"):
        rule_set.get(123)  # type: ignore[arg-type]


def test_contains_rejects_non_str_identifier() -> None:
    rule_set = CRLRuleSet()
    with pytest.raises(TypeError, match="rule_id must be a str"):
        rule_set.contains(123)  # type: ignore[arg-type]


def test_error_subclasses_share_a_base() -> None:
    assert issubclass(DuplicateCRLRuleError, CRLRuleSetError)
    assert issubclass(CRLRuleNotFoundError, CRLRuleSetError)


def test_add_all_is_sequential_not_transactional() -> None:
    # The first rule is added before the duplicate second one raises.
    rule_set = CRLRuleSet()
    with pytest.raises(DuplicateCRLRuleError):
        rule_set.add_all([_rule("a"), _rule("a")])
    assert rule_set.contains("a")
    assert len(rule_set) == 1


def _construct_add(rule_set: CRLRuleSet, value: Any) -> None:
    rule_set.add(value)


# ---------------------------------------------------------------------------
# The rule set is descriptive: it evaluates and decides nothing
# ---------------------------------------------------------------------------

FORBIDDEN_METHOD_NAMES = {
    "compile",
    "evaluate",
    "verify",
    "project",
    "execute",
    "score",
    "judge",
    "enforce",
    "escalate",
    "allow",
    "deny",
    "grant",
    "decide",
    "apply",
}


def test_rule_set_exposes_only_storage_methods() -> None:
    public_callables = {
        name
        for name in dir(CRLRuleSet)
        if not name.startswith("_") and callable(getattr(CRLRuleSet, name))
    }
    assert public_callables == {
        "add",
        "add_all",
        "get",
        "contains",
        "identifiers",
        "rules",
    }
    assert public_callables.isdisjoint(FORBIDDEN_METHOD_NAMES)


def test_rule_set_holds_descriptive_rules_only() -> None:
    rule_set = CRLRuleSet([_rule("a")])
    stored = rule_set.get("a")
    assert isinstance(stored, CRLRule)
    assert not hasattr(stored, "result")
    assert not hasattr(rule_set, "evaluate")
