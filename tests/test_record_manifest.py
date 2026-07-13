"""Tests for the evaluation-record manifest (Sprint 20).

Everything here consumes the manifest through the **public** Runtime API
(``intentics.runtime``). The tests prove the Sprint 20 doctrine: a manifest is a
portable description of digest provenance, built consistently from a digest,
structurally validated, mutating nothing, carrying an operational timestamp — and
it is a description only (no signature / attestation / verifier / decision
surface).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest

import intentics
from intentics.runtime import (
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalEvaluationRecorder,
    ConstitutionalRequest,
    CRLExpression,
    CRLLiteral,
    CRLOperator,
    CRLRule,
    CRLRuleSet,
    CRLRuleSetEvaluator,
    CRLValueType,
    EvaluationInputProjector,
    EvaluationRecordDigestor,
    EvaluationRecordManifest,
    EvaluationRecordManifestBuilder,
)

_META = "nact.action_specification.metadata"
_NOW = datetime(2026, 7, 6, 12, 0, 0, tzinfo=timezone.utc)


def _digest(identifier: str = "req-1") -> Any:
    request = ConstitutionalRequest(
        identifier=identifier,
        actor=ConstitutionalActor(identifier="alice"),
        action=ConstitutionalAction(identifier="act"),
        context=ConstitutionalContext(identifier="ctx"),
        metadata={"region": "EU"},
    )
    inp = EvaluationInputProjector().project(request)
    rule_set = CRLRuleSet(
        [
            CRLRule(
                crl_version="1",
                rule_id="r1",
                rule_version="1",
                expression=CRLExpression(
                    operator=CRLOperator.EQUALS,
                    field=f"{_META}.region",
                    value=CRLLiteral(CRLValueType.STRING, "EU"),
                ),
            )
        ]
    )
    result = CRLRuleSetEvaluator().evaluate(rule_set, inp)
    record = ConstitutionalEvaluationRecorder().record(
        inp, result, record_id="rec-1", created_at=_NOW
    )
    return EvaluationRecordDigestor().digest(record)


def _manifest(**overrides: Any) -> EvaluationRecordManifest:
    digest = overrides.pop("digest", None) or _digest()
    kwargs: dict[str, Any] = {"manifest_id": "man-1", "created_at": _NOW}
    kwargs.update(overrides)
    return EvaluationRecordManifestBuilder().build(digest, **kwargs)


# ---------------------------------------------------------------------------
# Construction from a digest
# ---------------------------------------------------------------------------


def test_builds_a_valid_manifest_from_a_digest() -> None:
    digest = _digest()
    manifest = EvaluationRecordManifestBuilder().build(
        digest, manifest_id="man-1", created_at=_NOW
    )
    assert isinstance(manifest, EvaluationRecordManifest)
    assert manifest.manifest_id == "man-1"
    assert manifest.record_id == digest.record_id
    assert manifest.trace_id == digest.trace_id
    assert manifest.digest_algorithm == digest.algorithm
    assert manifest.digest_value == digest.value
    assert manifest.canonicalization == digest.canonicalization
    assert manifest.runtime_version == intentics.__version__
    assert manifest.created_at == _NOW
    assert dict(manifest.metadata) == {}


def test_optional_metadata_and_runtime_version_override() -> None:
    manifest = _manifest(metadata={"env": "test"}, runtime_version="9.9.9")
    assert dict(manifest.metadata) == {"env": "test"}
    assert manifest.runtime_version == "9.9.9"


def test_generates_timestamp_when_omitted() -> None:
    manifest = EvaluationRecordManifestBuilder().build(_digest(), manifest_id="m")
    assert manifest.created_at.tzinfo is not None


# ---------------------------------------------------------------------------
# Required fields and structural validation
# ---------------------------------------------------------------------------


def test_manifest_id_is_required() -> None:
    with pytest.raises(ValueError):
        _manifest(manifest_id="")


def test_naive_timestamp_is_rejected() -> None:
    with pytest.raises((TypeError, ValueError)):
        _manifest(created_at=datetime(2026, 7, 6, 12, 0, 0))


def test_metadata_rejects_non_string_values() -> None:
    with pytest.raises((TypeError, ValueError)):
        _manifest(metadata={"count": 3})


def test_direct_construction_rejects_non_hex_digest_value() -> None:
    with pytest.raises(ValueError):
        EvaluationRecordManifest(
            manifest_id="m",
            record_id="rec-1",
            trace_id="req-1",
            digest_algorithm="sha-256",
            digest_value="NOT-HEX",
            canonicalization="intentics-canonical-json/1",
            runtime_version="0.0.0",
            created_at=_NOW,
        )


def test_builder_rejects_non_digest() -> None:
    with pytest.raises(TypeError):
        EvaluationRecordManifestBuilder().build({"value": "x"}, manifest_id="m")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Digest consistency checks
# ---------------------------------------------------------------------------


def test_asserted_identity_matching_digest_succeeds() -> None:
    digest = _digest()
    manifest = EvaluationRecordManifestBuilder().build(
        digest,
        manifest_id="m",
        record_id=digest.record_id,
        trace_id=digest.trace_id,
        digest_algorithm=digest.algorithm,
        digest_value=digest.value,
    )
    assert manifest.digest_value == digest.value


def test_mismatched_record_id_fails_clearly() -> None:
    with pytest.raises(ValueError):
        _manifest(record_id="wrong-record")


def test_mismatched_trace_id_fails_clearly() -> None:
    with pytest.raises(ValueError):
        _manifest(trace_id="wrong-trace")


def test_mismatched_digest_algorithm_fails_clearly() -> None:
    with pytest.raises(ValueError):
        _manifest(digest_algorithm="sha-512")


def test_mismatched_digest_value_fails_clearly() -> None:
    with pytest.raises(ValueError):
        _manifest(digest_value="deadbeef")


# ---------------------------------------------------------------------------
# Purity — no mutation
# ---------------------------------------------------------------------------


def test_does_not_mutate_the_digest() -> None:
    digest = _digest()
    before = digest.to_dict()
    EvaluationRecordManifestBuilder().build(digest, manifest_id="m", created_at=_NOW)
    assert digest.to_dict() == before


def test_does_not_mutate_caller_metadata() -> None:
    caller_metadata = {"env": "test"}
    _manifest(metadata=caller_metadata)
    assert caller_metadata == {"env": "test"}


def test_manifest_is_frozen() -> None:
    manifest = _manifest()
    with pytest.raises((AttributeError, TypeError)):
        manifest.manifest_id = "changed"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------


def test_to_dict_serializes_all_fields() -> None:
    digest = _digest()
    data = _manifest(digest=digest, metadata={"env": "test"}).to_dict()
    assert data["manifest_id"] == "man-1"
    assert data["record_id"] == digest.record_id
    assert data["trace_id"] == digest.trace_id
    assert data["digest_algorithm"] == "sha-256"
    assert data["digest_value"] == digest.value
    assert data["canonicalization"] == "intentics-canonical-json/1"
    assert data["runtime_version"] == intentics.__version__
    assert data["created_at"] == _NOW.isoformat()
    assert data["metadata"] == {"env": "test"}


# ---------------------------------------------------------------------------
# Boundaries — description only, no signature/attestation/verifier/decision
# ---------------------------------------------------------------------------


def test_manifest_has_no_signature_or_key_fields() -> None:
    manifest = _manifest()
    for forbidden in (
        "signature",
        "signer",
        "public_key",
        "publickey",
        "private_key",
        "privatekey",
        "attestation",
        "verifier",
        "verification",
    ):
        assert not hasattr(manifest, forbidden)


def test_manifest_has_no_decision_or_aggregate_surface() -> None:
    manifest = _manifest()
    for forbidden in (
        "verdict",
        "decision",
        "summary",
        "counts",
        "score",
        "allowed",
        "denied",
        "authorize",
        "compliant",
        "legitimacy",
        "enforce",
        "escalate",
    ):
        assert not hasattr(manifest, forbidden)


def test_to_dict_adds_no_signature_or_decision_fields() -> None:
    data = _manifest().to_dict()
    for forbidden in (
        "signature",
        "signer",
        "public_key",
        "private_key",
        "attestation",
        "verifier",
        "verdict",
        "decision",
        "summary",
        "counts",
        "score",
    ):
        assert forbidden not in data
