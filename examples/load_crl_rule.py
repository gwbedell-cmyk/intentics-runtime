"""Example: loading a serialized CRL rule through the public Runtime API.

This example takes an explicit serialized CRL rule (a plain dict, as it might
arrive from a JSON document) and loads it into a typed ``CRLRule`` using the
loader. It imports **only** from the public Runtime API (``intentics.runtime``)
and contains no constitutional logic of its own.

Sprint 10 note
--------------
Loading a rule is *not* evaluating a rule. The loader admits well-formed rule
*data* into the typed model and rejects anything unrecognized (RFC-0005 §17); it
never checks a fact, never inspects a request, and never produces ``granted`` /
``not_granted`` / ``indeterminate``. The result is the descriptive Sprint 9
model, and no CRL evaluator exists yet.
"""

from __future__ import annotations

import json

from intentics.runtime import CRLRuleLoader, CRLRuleLoadError

SERIALIZED_RULE = {
    "crl_version": "1",
    "rule_id": "eligible-adult-kyc",
    "rule_version": "1",
    "expression": {
        "op": "all",
        "operands": [
            {
                "op": "greater_than_or_equal",
                "field": "action.subject.age",
                "value": {"type": "integer", "literal": "18"},
            },
            {"op": "exists", "field": "evidence.kyc"},
        ],
    },
    "metadata": {"category": "eligibility"},
}


def main() -> None:
    """Load serialized rule data into a typed CRLRule. Nothing is evaluated."""
    loader = CRLRuleLoader()

    rule = loader.load(SERIALIZED_RULE)
    print(json.dumps(rule.to_dict(), indent=2))

    # An unknown field is rejected with a clear, structured error (RFC-0005 §17).
    try:
        loader.load({**SERIALIZED_RULE, "priority": "high"})
    except CRLRuleLoadError as exc:
        print(f"\nrejected: [{exc.code}] {exc}")


if __name__ == "__main__":
    main()
