"""Example: representing a CRL rule through the public Runtime API.

This example builds a typed Constitutional Rule Language rule (RFC-0005) — an
expression tree over a subject field — and serializes it. It imports **only**
from the public Runtime API (``intentics.runtime``) and contains no
constitutional logic of its own.

Sprint 9 note
-------------
A CRL rule object is a *representation*, not an evaluator. This example
constructs a rule such as "age >= 18 AND KYC evidence exists"; it never checks
any age, never inspects any request, and never produces ``granted`` /
``not_granted`` / ``indeterminate``. Representing a rule is not the same as
evaluating it, and no CRL evaluator exists in the Runtime yet.
"""

from __future__ import annotations

import json

from intentics.runtime import (
    CRLExpression,
    CRLLiteral,
    CRLOperator,
    CRLRule,
    CRLValueType,
)


def main() -> None:
    """Represent a CRL rule. No fact is ever evaluated."""
    expression = CRLExpression(
        operator=CRLOperator.ALL,
        operands=[
            CRLExpression(
                operator=CRLOperator.GREATER_THAN_OR_EQUAL,
                field="action.subject.age",
                value=CRLLiteral(CRLValueType.INTEGER, "18"),
            ),
            CRLExpression(operator=CRLOperator.EXISTS, field="evidence.kyc"),
        ],
    )

    rule = CRLRule(
        crl_version="1",
        rule_id="eligible-adult-kyc",
        rule_version="1",
        expression=expression,
        metadata={"category": "eligibility"},
    )

    print(json.dumps(rule.to_dict(), indent=2))


if __name__ == "__main__":
    main()
