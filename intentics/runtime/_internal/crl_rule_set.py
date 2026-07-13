"""Private definition of the CRL rule set.

This module provides **infrastructural storage only** for Constitutional Rule
Language (CRL) rules. A :class:`CRLRuleSet` holds loaded :class:`CRLRule` objects
(Sprint 9) and lets callers add, retrieve, list, and test for the existence of
them by rule identifier. It is the CRL-specific analogue of the constitutional
constraint registry.

The rule set NEVER evaluates, compiles, verifies, projects inputs, executes,
scores, judges, enforces, escalates, allows, denies, grants, or decides. It does
not understand what a rule *means* — only that it is a named, immutable object to
be held and looked up. In particular it never determines whether a rule would
return ``granted`` / ``not_granted`` / ``indeterminate``, never inspects a
``ConstitutionalRequest``, and never performs RFC-0006 input projection. A rule
set is not an evaluator; collecting rules is not acting on them.

Rule identity is ``rule_id`` (RFC-0005 §11): the set holds at most one rule per
``rule_id``, and adding a second rule with an already-present ``rule_id`` — of
any ``rule_version`` — is a duplicate. ``rule_version`` is a descriptive content
version carried on each rule, not a second identity axis; the set does not key,
resolve, or select by version. (Version-based *retrieval* is intentionally not
offered: the Sprint 9 model has no clean versioned-identity concept, so providing
it would invent policy this sprint must not.)

This is a private module. Consumers must import the rule set through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from intentics.runtime._internal.crl import CRLRule


class CRLRuleSetError(Exception):
    """Base class for all CRL rule-set errors.

    Consumers may catch this to handle any rule-set failure, or catch the more
    specific subclasses below.
    """


class DuplicateCRLRuleError(CRLRuleSetError):
    """Raised when adding a rule whose identifier is already present.

    The offending identifier is available as :attr:`rule_id`.
    """

    def __init__(self, rule_id: str) -> None:
        self.rule_id = rule_id
        super().__init__(f"a CRL rule with rule_id {rule_id!r} is already present")


class CRLRuleNotFoundError(CRLRuleSetError):
    """Raised when looking up an identifier that is not present.

    The requested identifier is available as :attr:`rule_id`.
    """

    def __init__(self, rule_id: str) -> None:
        self.rule_id = rule_id
        super().__init__(f"no CRL rule is present with rule_id {rule_id!r}")


class CRLRuleSet:
    """A typed, in-memory collection of :class:`CRLRule` objects.

    Infrastructural storage only — see the module docstring. The set preserves
    insertion order, rejects duplicate ``rule_id`` values, and is append-only
    (there is intentionally no removal). It performs no evaluation of the rules it
    holds.
    """

    def __init__(self, rules: Iterable[CRLRule] = ()) -> None:
        self._rules: dict[str, CRLRule] = {}
        self.add_all(rules)

    def add(self, rule: CRLRule) -> None:
        """Add ``rule`` under its own ``rule_id``.

        Raises:
            TypeError: if ``rule`` is not a CRLRule.
            DuplicateCRLRuleError: if its ``rule_id`` is already present.
        """
        if not isinstance(rule, CRLRule):
            raise TypeError(f"rule must be a CRLRule, got {type(rule).__name__}")
        rule_id = rule.rule_id
        if rule_id in self._rules:
            raise DuplicateCRLRuleError(rule_id)
        self._rules[rule_id] = rule

    def add_all(self, rules: Iterable[CRLRule]) -> None:
        """Add multiple rules, in iteration order.

        This is sequential, not transactional: rules preceding an invalid or
        duplicate one have already been added when the error is raised.

        Raises:
            TypeError: if ``rules`` is not iterable, or any item is not a CRLRule.
            DuplicateCRLRuleError: if any item's ``rule_id`` is already present.
        """
        for rule in rules:
            self.add(rule)

    def get(self, rule_id: str) -> CRLRule:
        """Return the rule stored under ``rule_id``.

        Raises:
            TypeError: if ``rule_id`` is not a str.
            CRLRuleNotFoundError: if no such rule is present.
        """
        self._require_str_rule_id(rule_id)
        try:
            return self._rules[rule_id]
        except KeyError:
            raise CRLRuleNotFoundError(rule_id) from None

    def contains(self, rule_id: str) -> bool:
        """Return whether a rule is present under ``rule_id``.

        Raises:
            TypeError: if ``rule_id`` is not a str.
        """
        self._require_str_rule_id(rule_id)
        return rule_id in self._rules

    def identifiers(self) -> tuple[str, ...]:
        """Return the present rule identifiers, in insertion order."""
        return tuple(self._rules)

    def rules(self) -> tuple[CRLRule, ...]:
        """Return the present rules, in insertion order."""
        return tuple(self._rules.values())

    @staticmethod
    def _require_str_rule_id(rule_id: object) -> None:
        if not isinstance(rule_id, str):
            raise TypeError(f"rule_id must be a str, got {type(rule_id).__name__}")

    def __contains__(self, rule_id: object) -> bool:
        return isinstance(rule_id, str) and rule_id in self._rules

    def __iter__(self) -> Iterator[CRLRule]:
        return iter(self._rules.values())

    def __len__(self) -> int:
        return len(self._rules)
