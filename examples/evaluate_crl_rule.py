"""Example: evaluating a single CRL rule against a closed input (RFC-0005).

This example builds a request, projects it into a closed RFC-0006 evaluation
input, and evaluates a single primitive CRL rule against it. It imports **only**
from the public Runtime API (``intentics.runtime``) and contains no
constitutional logic of its own.

Scope note
----------
This evaluates *one rule* and returns one of granted / not_granted /
indeterminate. It is not an allow/deny decision, not a rule-set evaluation, and
not a constitution evaluation. A missing fact yields indeterminate (never a
guess); a type mismatch yields indeterminate (never a silent coercion). Sprint 14
adds the connectives ``all`` / ``any`` / ``not`` for composing an expression tree
*within one rule* — still not a rule-set or a decision.
"""

from __future__ import annotations

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalRequestBuilder,
    CRLExpression,
    CRLLiteral,
    CRLOperator,
    CRLPrimitiveEvaluator,
    CRLRule,
    CRLValueType,
    EvaluationInputProjector,
)


def main() -> None:
    """Project a request and evaluate one primitive rule against it."""
    request = (
        ConstitutionalRequestBuilder()
        .with_identifier("req-eligibility-001")
        .with_actor(ConstitutionalActor(identifier="alice"))
        .with_action(ConstitutionalAction(identifier="open-account"))
        .with_context(ConstitutionalContext(identifier="ctx-onboarding"))
        .with_metadata({"age": "21"})
        .build()
    )

    evaluation_input = EvaluationInputProjector().project(request)

    # "age >= 18" over the admitted, string-encoded age fact.
    rule = CRLRule(
        crl_version="1",
        rule_id="min-age",
        rule_version="1",
        expression=CRLExpression(
            operator=CRLOperator.GREATER_THAN_OR_EQUAL,
            field="nact.action_specification.metadata.age",
            value=CRLLiteral(CRLValueType.INTEGER, "18"),
        ),
    )

    result = CRLPrimitiveEvaluator().evaluate(rule, evaluation_input)
    print(f"age=21  -> {result.result.value}")

    # The same rule when the fact is absent: indeterminate, never a guess.
    empty_input = EvaluationInputProjector().project(
        ConstitutionalRequestBuilder()
        .with_identifier("req-eligibility-002")
        .with_actor(ConstitutionalActor(identifier="bob"))
        .with_action(ConstitutionalAction(identifier="open-account"))
        .with_context(ConstitutionalContext(identifier="ctx-onboarding"))
        .build()
    )
    missing = CRLPrimitiveEvaluator().evaluate(rule, empty_input)
    print(f"age missing -> {missing.result.value}  ({missing.reason})")

    # Sprint 14: compose within one rule — "age >= 18 AND region == 'EU'".
    composed_input = EvaluationInputProjector().project(
        ConstitutionalRequestBuilder()
        .with_identifier("req-eligibility-003")
        .with_actor(ConstitutionalActor(identifier="carol"))
        .with_action(ConstitutionalAction(identifier="open-account"))
        .with_context(ConstitutionalContext(identifier="ctx-onboarding"))
        .with_metadata({"age": "21", "region": "EU"})
        .build()
    )
    composed_rule = CRLRule(
        crl_version="1",
        rule_id="eligible",
        rule_version="1",
        expression=CRLExpression(
            operator=CRLOperator.ALL,
            operands=[
                rule.expression,
                CRLExpression(
                    operator=CRLOperator.EQUALS,
                    field="nact.action_specification.metadata.region",
                    value=CRLLiteral(CRLValueType.STRING, "EU"),
                ),
            ],
        ),
    )
    composed = CRLPrimitiveEvaluator().evaluate(composed_rule, composed_input)
    print(f"all(age>=18, region=='EU') -> {composed.result.value}")


if __name__ == "__main__":
    main()
