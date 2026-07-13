"""Tests for canonical evaluation-manifest serialization (Sprint 21).

Everything here consumes the canonicalizer through the **public** Runtime API
(``intentics.runtime``). The tests prove the Sprint 21 doctrine: the canonical
manifest form is deterministic (sorted object keys, stable separators, UTF-8),
equivalent manifests serialize identically, metadata ordering is irrelevant, the
manifest's operational timestamp is preserved, nothing is mutated, and no
signature/attestation/verifier/decision surface is added.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

import pytest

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
    EvaluationManifestCanonicalizationError,
    EvaluationManifestCanonicalizer,
    EvaluationRecordDigestor,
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


def _manifest(
    *,
    identifier: str = "req-1",
    manifest_id: str = "man-1",
    created_at: datetime = _NOW,
    runtime_version: str = "0.0.0",
    metadata: dict[str, str] | None = None,
) -> Any:
    return EvaluationRecordManifestBuilder().build(
        _digest(identifier=identifier),
        manifest_id=manifest_id,
        created_at=created_at,
        runtime_version=runtime_version,
        metadata=metadata,
    )


def _canon(manifest: Any) -> bytes:
    return EvaluationManifestCanonicalizer().canonicalize(manifest)


# ---------------------------------------------------------------------------
# Basic canonicalization
# ---------------------------------------------------------------------------


def test_canonicalizes_a_valid_manifest_to_bytes() -> None:
    manifest = _manifest()
    out = _canon(manifest)
    assert isinstance(out, bytes)
    assert json.loads(out.decode("utf-8")) == manifest.to_dict()


def test_output_is_valid_utf8_json() -> None:
    out = _canon(_manifest(metadata={"note": "café ☕"}))
    assert json.loads(out.decode("utf-8"))["metadata"]["note"] == "café ☕"


# ---------------------------------------------------------------------------
# Determinism and canonical policy
# ---------------------------------------------------------------------------


def test_deterministic_across_repeated_calls() -> None:
    manifest = _manifest()
    assert _canon(manifest) == _canon(manifest)


def test_object_keys_are_sorted() -> None:
    out = _canon(_manifest(metadata={"z": "1", "a": "2"}))
    reference = json.dumps(
        json.loads(out.decode("utf-8")),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    assert out == reference


def test_no_whitespace_separators() -> None:
    out = _canon(_manifest()).decode("utf-8")
    assert ", " not in out
    assert '": ' not in out


def test_equivalent_manifests_produce_identical_output() -> None:
    assert _canon(_manifest()) == _canon(_manifest())


def test_different_manifest_content_produces_different_output() -> None:
    assert _canon(_manifest(manifest_id="man-1")) != _canon(
        _manifest(manifest_id="man-2")
    )


def test_metadata_ordering_does_not_affect_output() -> None:
    a = _manifest(metadata={"a": "1", "b": "2", "c": "3"})
    b = _manifest(metadata={"c": "3", "b": "2", "a": "1"})
    assert _canon(a) == _canon(b)


# ---------------------------------------------------------------------------
# Timestamp handling
# ---------------------------------------------------------------------------


def test_timestamp_is_preserved_in_canonical_form() -> None:
    data = json.loads(_canon(_manifest(created_at=_NOW)).decode("utf-8"))
    assert data["created_at"] == _NOW.isoformat()


def test_manifests_differing_only_by_timestamp_differ() -> None:
    later = datetime(2026, 7, 6, 13, 0, 0, tzinfo=timezone.utc)
    assert _canon(_manifest(created_at=_NOW)) != _canon(_manifest(created_at=later))


# ---------------------------------------------------------------------------
# Structured errors
# ---------------------------------------------------------------------------


def test_invalid_manifest_input_fails_clearly() -> None:
    with pytest.raises(EvaluationManifestCanonicalizationError) as exc:
        EvaluationManifestCanonicalizer().canonicalize({"not": "a manifest"})  # type: ignore[arg-type]
    assert exc.value.code == "invalid_manifest"


def test_unserializable_metadata_fails_clearly() -> None:
    manifest = _manifest()
    object.__setattr__(manifest, "metadata", {"bad": object()})
    with pytest.raises(EvaluationManifestCanonicalizationError) as exc:
        EvaluationManifestCanonicalizer().canonicalize(manifest)
    assert exc.value.code == "unserializable_manifest"


def test_error_carries_structured_detail() -> None:
    try:
        EvaluationManifestCanonicalizer().canonicalize(None)  # type: ignore[arg-type]
    except EvaluationManifestCanonicalizationError as exc:
        assert exc.detail.code == "invalid_manifest"
        assert exc.detail.message
    else:  # pragma: no cover
        pytest.fail("expected EvaluationManifestCanonicalizationError")


# ---------------------------------------------------------------------------
# Purity — no mutation
# ---------------------------------------------------------------------------


def test_does_not_mutate_the_manifest() -> None:
    manifest = _manifest(metadata={"env": "test"})
    before = manifest.to_dict()
    _canon(manifest)
    assert manifest.to_dict() == before


def test_does_not_mutate_metadata_mapping() -> None:
    manifest = _manifest(metadata={"env": "test"})
    _canon(manifest)
    assert dict(manifest.metadata) == {"env": "test"}


# ---------------------------------------------------------------------------
# Boundaries — no signature/attestation/verifier/decision surface
# ---------------------------------------------------------------------------


def test_canonical_output_adds_no_signature_or_decision_fields() -> None:
    text = _canon(_manifest()).decode("utf-8")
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
        "allowed",
        "denied",
        "authorize",
        "compliant",
        "legitimacy",
        "enforce",
        "escalate",
    ):
        assert forbidden not in text


def test_canonicalizer_has_no_sign_or_verify_surface() -> None:
    canon = EvaluationManifestCanonicalizer()
    for forbidden in (
        "sign",
        "attest",
        "verify",
        "persist",
        "save",
        "decide",
        "interpret",
        "evaluate",
    ):
        assert not hasattr(canon, forbidden)
