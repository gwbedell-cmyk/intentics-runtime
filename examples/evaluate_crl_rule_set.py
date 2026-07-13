"""Example: evaluating a CRL rule set against one closed input (Sprint 15).

This builds a request, projects it into a closed RFC-0006 evaluation input, loads
several rules into a ``CRLRuleSet``, and evaluates the whole set — printing each
rule's per-rule verdict or structured error. It imports **only** from the public
Runtime API (``intentics.runtime``) and contains no constitutional logic of its
own.

Scope note
----------
This evaluates a *collection* of rules and preserves each rule's own result. It is
**not** a constitutional decision: there is no allow/deny/authorize outcome and no
aggregate verdict. A missing fact yields ``indeterminate`` (never a guess); a
malformed rule yields a structured error (never a verdict).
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
    CRLRule,
    CRLRuleSet,
    CRLRuleSetEvaluator,
    CRLValueType,
    EvaluationInputProjector,
)

_META = "nact.action_specification.metadata"


def _rule(rule_id: str, expression: CRLExpression) -> CRLRule:
    return CRLRule(
        crl_version="1", rule_id=rule_id, rule_version="1", expression=expression
    )


def main() -> None:
    """Project a request and evaluate a whole rule set against it."""
    request = (
        ConstitutionalRequestBuilder()
        .with_identifier("req-onboarding-001")
        .with_actor(ConstitutionalActor(identifier="alice"))
        .with_action(ConstitutionalAction(identifier="open-account"))
        .with_context(ConstitutionalContext(identifier="ctx-onboarding"))
        .with_metadata({"age": "21", "region": "EU"})
        .build()
    )
    evaluation_input = EvaluationInputProjector().project(request)

    rule_set = CRLRuleSet(
        [
            # granted: age >= 18 (age is present and numeric)
            _rule(
                "min-age",
                CRLExpression(
                    operator=CRLOperator.GREATER_THAN_OR_EQUAL,
                    field=f"{_META}.age",
                    value=CRLLiteral(CRLValueType.INTEGER, "18"),
                ),
            ),
            # not_granted: region == 'US' (region is 'EU')
            _rule(
                "us-only",
                CRLExpression(
                    operator=CRLOperator.EQUALS,
                    field=f"{_META}.region",
                    value=CRLLiteral(CRLValueType.STRING, "US"),
                ),
            ),
            # indeterminate: a fact that was never provided
            _rule(
                "kyc-passed",
                CRLExpression(
                    operator=CRLOperator.EQUALS,
                    field=f"{_META}.kyc",
                    value=CRLLiteral(CRLValueType.STRING, "passed"),
                ),
            ),
        ]
    )

    result = CRLRuleSetEvaluator().evaluate(rule_set, evaluation_input)

    print(f"trace_id: {result.trace_id}  ({len(result)} rules)")
    for outcome in result.outcomes:
        if outcome.succeeded and outcome.result is not None:
            print(f"  {outcome.rule_id:<12} -> {outcome.result.result.value}")
        elif outcome.error is not None:
            print(f"  {outcome.rule_id:<12} -> ERROR [{outcome.error.code}]")


if __name__ == "__main__":
    main()
