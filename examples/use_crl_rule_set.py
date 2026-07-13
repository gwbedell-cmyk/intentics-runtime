"""Example: collecting loaded CRL rules through the public Runtime API.

This example loads two serialized CRL rules with the loader, holds them in a
``CRLRuleSet``, and looks them up by identifier. It imports **only** from the
public Runtime API (``intentics.runtime``) and contains no constitutional logic
of its own.

Sprint 11 note
--------------
A rule set is a *descriptive collection*, not an evaluator. It stores and
retrieves loaded rules keyed by ``rule_id``; it never checks a fact, inspects a
request, performs RFC-0006 input projection, or produces ``granted`` /
``not_granted`` / ``indeterminate``. Collecting rules is not acting on them, and
no CRL evaluator exists yet.
"""

from __future__ import annotations

from intentics.runtime import CRLRuleLoader, CRLRuleSet, DuplicateCRLRuleError


def _serialized(rule_id: str, field: str) -> dict[str, object]:
    return {
        "crl_version": "1",
        "rule_id": rule_id,
        "rule_version": "1",
        "expression": {"op": "exists", "field": field},
    }


def main() -> None:
    """Load rules and hold them in a set. Nothing is evaluated."""
    loader = CRLRuleLoader()
    rule_set = CRLRuleSet()
    rule_set.add(loader.load(_serialized("has-kyc", "evidence.kyc")))
    rule_set.add(loader.load(_serialized("has-consent", "evidence.consent")))

    print(f"rules held: {rule_set.identifiers()}")
    print(f"has-kyc present: {rule_set.contains('has-kyc')}")
    print(f"looked up: {rule_set.get('has-consent').rule_id}")

    # Rule identity is rule_id; re-adding the same id is rejected.
    try:
        rule_set.add(loader.load(_serialized("has-kyc", "evidence.other")))
    except DuplicateCRLRuleError as exc:
        print(f"rejected duplicate: {exc}")


if __name__ == "__main__":
    main()
