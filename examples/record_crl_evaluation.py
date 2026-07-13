"""Example: recording a CRL rule-set evaluation run (Sprint 16).

This builds a request, projects it into a closed RFC-0006 input, evaluates a rule
set, and binds the whole run into a ``ConstitutionalEvaluationRecord`` — an
immutable audit record. It imports **only** from the public Runtime API
(``intentics.runtime``) and contains no constitutional logic of its own.

Scope note
----------
The record *preserves* what was evaluated and the per-rule outcomes; it makes no
constitutional decision. It has no aggregate verdict and no allow/deny surface.
The record carries an operational ``created_at`` (supplied by the caller); the
embedded CRL verdicts remain timestamp-free.
"""

from __future__ import annotations

import base64
from datetime import datetime, timezone

from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalEvaluationRecorder,
    ConstitutionalRequestBuilder,
    CRLExpression,
    CRLLiteral,
    CRLOperator,
    CRLRule,
    CRLRuleSet,
    CRLRuleSetEvaluator,
    CRLValueType,
    EvaluationInputProjector,
    EvaluationManifestCanonicalizer,
    EvaluationManifestSignature,
    EvaluationManifestSignatureVerifier,
    EvaluationManifestSigner,
    EvaluationRecordCanonicalizer,
    EvaluationRecordDigestor,
    EvaluationRecordManifestBuilder,
)

_META = "nact.action_specification.metadata"


def _rule(rule_id: str, field: str, value: str) -> CRLRule:
    return CRLRule(
        crl_version="1",
        rule_id=rule_id,
        rule_version="1",
        expression=CRLExpression(
            operator=CRLOperator.EQUALS,
            field=f"{_META}.{field}",
            value=CRLLiteral(CRLValueType.STRING, value),
        ),
    )


def main() -> None:
    """Evaluate a rule set and bind the run into an audit record."""
    request = (
        ConstitutionalRequestBuilder()
        .with_identifier("req-onboarding-77")
        .with_actor(ConstitutionalActor(identifier="alice"))
        .with_action(ConstitutionalAction(identifier="open-account"))
        .with_context(ConstitutionalContext(identifier="ctx-onboarding"))
        .with_metadata({"region": "EU"})
        .build()
    )
    evaluation_input = EvaluationInputProjector().project(request)

    rule_set = CRLRuleSet(
        [_rule("eu-region", "region", "EU"), _rule("us-region", "region", "US")]
    )
    result = CRLRuleSetEvaluator().evaluate(rule_set, evaluation_input)

    # The recorder is the controlled construction path: it derives the references
    # from the artifacts and enforces trace/result integrity. Here we supply an
    # explicit record id and (aware) timestamp for a reproducible record; both are
    # optional — the recorder mints a uuid4 / now(UTC) when omitted. The embedded
    # CRL result stays timestamp-free.
    record = ConstitutionalEvaluationRecorder().record(
        evaluation_input,
        result,
        record_id="audit-2026-07-06-0001",
        created_at=datetime(2026, 7, 6, 12, 0, 0, tzinfo=timezone.utc),
        rule_set_reference="onboarding-rules-v1",
        metadata={"channel": "web"},
    )

    print(f"record {record.record_id} @ {record.created_at.isoformat()}")
    print(f"  request: {record.request_identifier}  rules: {record.rule_set_reference}")
    for outcome in record.result.outcomes:
        if outcome.result is not None:
            state = outcome.result.result.value
        else:
            state = f"ERROR[{outcome.error.code}]"  # type: ignore[union-attr]
        print(f"  {outcome.rule_id:<12} -> {state}")

    # The deterministic canonical form: the stable substrate future hashing /
    # signing / verifier layers will consume. It is not a hash and not a proof.
    canonical = EvaluationRecordCanonicalizer().canonicalize(record)
    print(f"canonical bytes: {len(canonical)}")

    # A deterministic SHA-256 fingerprint over that canonical form. A digest is a
    # fingerprint only — not a signature, not attestation, not verification.
    digest = EvaluationRecordDigestor().digest(record)
    print(f"digest [{digest.algorithm}]: {digest.value}")

    # A portable manifest describing the digest provenance. A manifest is a
    # description only — not a signature, not attestation, not verification.
    manifest = EvaluationRecordManifestBuilder().build(
        digest, manifest_id="manifest-0001"
    )
    print(f"manifest {manifest.manifest_id} (runtime {manifest.runtime_version})")

    # The manifest's deterministic canonical form: the signature-ready payload
    # future signing / verifier layers will consume. It is not a signature.
    canonical_manifest = EvaluationManifestCanonicalizer().canonicalize(manifest)
    print(f"canonical manifest bytes: {len(canonical_manifest)}")

    # The signer canonicalizes the manifest and delegates signing to a
    # caller-supplied callable. Key material stays with the caller; the Runtime
    # never sees a key. The callable below is an illustrative stand-in — NOT real
    # cryptography — that a production caller would replace with an HSM/KMS/library.
    def demo_sign(payload: bytes) -> str:
        return base64.b64encode(b"demo-signature-over:" + payload[:12]).decode("ascii")

    signature = EvaluationManifestSigner().sign(
        manifest,
        algorithm="demo-illustrative",
        signing_function=demo_sign,
        signature_id="signature-0001",
        public_key_reference="key-2026-01",
    )
    print(
        f"signature {signature.signature_id} [{signature.algorithm}]: {signature.value}"
    )

    # The verifier re-canonicalizes the manifest, checks the signature binds to it,
    # and delegates the cryptographic check to a caller-supplied callable. Here the
    # callable recomputes the illustrative signature and compares — NOT real
    # cryptography. Key material would stay with the caller in a real deployment.
    def demo_verify(payload: bytes, sig: EvaluationManifestSignature) -> bool:
        return sig.value == demo_sign(payload)

    verification = EvaluationManifestSignatureVerifier().verify(
        manifest, signature, verification_function=demo_verify
    )
    print(f"verification {verification.signature_id}: verified={verification.verified}")


if __name__ == "__main__":
    main()
