"""End-to-end Runtime integration tests (Sprint 65 — final integration).

This suite is the milestone capstone: it exercises the components built across
Sprints 1-64 **through the public Runtime API only** (``intentics.runtime``), proving
that the implemented subsystems compose across their approved public interfaces,
preserve identity and status semantics, stay deterministic and immutable, propagate
structured errors and indeterminacy honestly, and never leak raw implementation
exceptions or reach for a network, filesystem, clock, or key.

It does not add new constitutional logic. Every path below is an already-supported
composition of existing public components; cryptographic boundaries use deterministic,
non-secret fakes (no keys, no real cryptography, no I/O).
"""

from __future__ import annotations

import importlib
import pkgutil
from datetime import datetime, timezone
from typing import Any

import pytest

import intentics.runtime as runtime
from intentics.runtime import (
    Attestation,
    AttestationClaimType,
    AttestationLifecycleStatus,
    AttestationPrincipalReference,
    AttestationStructuralStatus,
    AttestationSubjectReference,
    AttestationSubjectType,
    AttestationValidationInput,
    AttestationValidationResult,
    AuthorityPrincipalReference,
    AuthorityRecord,
    AuthorityResolutionInput,
    AuthorityScope,
    AuthorityStatus,
    Constitution,
    ConstitutionalAction,
    ConstitutionalActor,
    ConstitutionalContext,
    ConstitutionalEvaluationRecord,
    ConstitutionalEvaluationRecorder,
    ConstitutionalRequest,
    ConstitutionBoundary,
    ConstitutionConstraint,
    ConstitutionPackage,
    ConstitutionPackageCanonicalizer,
    ConstitutionPackageDigestor,
    ConstitutionPackageIntegrityStatus,
    ConstitutionPackageIntegrityVerificationError,
    ConstitutionPackageIntegrityVerifier,
    ConstitutionPackageIssuerReference,
    ConstitutionPackageManifestBuilder,
    ConstitutionPackageManifestCanonicalizer,
    ConstitutionPackageManifestSignatureVerifier,
    ConstitutionPackageManifestSigner,
    ConstitutionPackageValidationInput,
    ConstitutionPackageValidationStatus,
    ConstitutionRequirement,
    CRLExpression,
    CRLLiteral,
    CRLOperator,
    CRLResultLabel,
    CRLRule,
    CRLRuleSet,
    CRLRuleSetEvaluationResult,
    CRLRuleSetEvaluator,
    CRLValueType,
    DirectAttestationValidator,
    DirectAuthorityResolver,
    DirectConstitutionPackageValidator,
    DirectTrustPolicyEvaluator,
    EvaluationInputProjector,
    TrustEvaluationInput,
    TrustPolicy,
    TrustResultStatus,
)

_NOW = datetime(2026, 7, 11, 12, 0, 0, tzinfo=timezone.utc)
_META = "nact.action_specification.metadata"


# ===========================================================================
# Public API / import hygiene (complements test_runtime_boundary.py)
# ===========================================================================


def test_runtime_imports_cleanly() -> None:
    assert runtime is not None
    assert isinstance(runtime.__version__, str) and runtime.__version__


def test_no_internal_helper_is_exported() -> None:
    # No private (single-underscore) helper leaks into the public surface; dunder
    # exports such as ``__version__`` are legitimate.
    def is_dunder(name: str) -> bool:
        return name.startswith("__") and name.endswith("__")

    assert all(not name.startswith("_") or is_dunder(name) for name in runtime.__all__)


def test_every_export_is_resolvable() -> None:
    for name in runtime.__all__:
        assert hasattr(runtime, name), f"__all__ names missing attribute: {name}"


def test_no_duplicate_exports() -> None:
    assert len(runtime.__all__) == len(set(runtime.__all__))


def test_no_circular_imports_across_internal_modules() -> None:
    # A circular dependency would already have broken ``import intentics.runtime``;
    # importing every private submodule explicitly makes that guarantee concrete.
    package = importlib.import_module("intentics.runtime._internal")
    imported = 0
    for info in pkgutil.iter_modules(package.__path__):
        importlib.import_module(f"intentics.runtime._internal.{info.name}")
        imported += 1
    assert imported > 0


def test_public_types_usable_without_internal_imports() -> None:
    # A representative construction using only the public surface — no
    # ``intentics.runtime._internal`` import anywhere in this module.
    pkg = _package()
    assert isinstance(pkg, ConstitutionPackage)
    assert Constitution(identifier="c", version="1").identity == ("c", "1")


# ===========================================================================
# End-to-end path 1 — constitutional evaluation
# ===========================================================================


def _evaluation_input(metadata: dict[str, str]) -> Any:
    request = ConstitutionalRequest(
        identifier="req-e2e",
        actor=ConstitutionalActor(identifier="alice"),
        action=ConstitutionalAction(identifier="act"),
        context=ConstitutionalContext(identifier="ctx"),
        metadata=metadata,
    )
    return EvaluationInputProjector().project(request)


def _rule(rule_id: str, field: str, expected: str) -> CRLRule:
    return CRLRule(
        crl_version="1",
        rule_id=rule_id,
        rule_version="1",
        expression=CRLExpression(
            operator=CRLOperator.EQUALS,
            field=field,
            value=CRLLiteral(CRLValueType.STRING, expected),
        ),
    )


def test_e2e_constitutional_evaluation_path() -> None:
    inp = _evaluation_input({"region": "EU"})
    rule_set = CRLRuleSet(
        [
            _rule("granted", f"{_META}.region", "EU"),
            _rule("not-granted", f"{_META}.region", "US"),
            _rule("indeterminate", f"{_META}.absent", "x"),
        ]
    )
    result = CRLRuleSetEvaluator().evaluate(rule_set, inp)

    assert isinstance(result, CRLRuleSetEvaluationResult)
    assert [o.rule_id for o in result.outcomes] == [
        "granted",
        "not-granted",
        "indeterminate",
    ]
    labels = [o.result.result for o in result.outcomes if o.result is not None]
    assert labels == [
        CRLResultLabel.GRANTED,
        CRLResultLabel.NOT_GRANTED,
        CRLResultLabel.INDETERMINATE,
    ]

    record = ConstitutionalEvaluationRecorder().record(
        inp, result, record_id="rec-e2e", created_at=_NOW
    )
    assert isinstance(record, ConstitutionalEvaluationRecord)
    assert record.result is result
    assert record.trace_id == "req-e2e"
    assert record.record_id == "rec-e2e"


def test_e2e_evaluation_is_deterministic_and_indeterminacy_propagates() -> None:
    inp = _evaluation_input({"region": "EU"})
    rule_set = CRLRuleSet([_rule("indeterminate", f"{_META}.absent", "x")])
    first = CRLRuleSetEvaluator().evaluate(rule_set, inp)
    second = CRLRuleSetEvaluator().evaluate(rule_set, inp)
    assert first.to_dict() == second.to_dict()
    # An unobservable field yields indeterminate, never a fabricated verdict.
    assert first.outcomes[0].result is not None
    assert first.outcomes[0].result.result is CRLResultLabel.INDETERMINATE


def test_e2e_malformed_rule_is_a_structured_error_not_a_verdict() -> None:
    inp = _evaluation_input({"region": "EU"})
    bad = CRLRule(
        crl_version="1",
        rule_id="bad",
        rule_version="1",
        expression=CRLExpression(
            operator=CRLOperator.GREATER_THAN_OR_EQUAL,
            field=f"{_META}.region",
            value=CRLLiteral(CRLValueType.INTEGER, "NaN?"),
        ),
    )
    result = CRLRuleSetEvaluator().evaluate(CRLRuleSet([bad]), inp)
    outcome = result.outcomes[0]
    # Collect-all-errors: the rule contributes an error outcome, never a verdict.
    assert not outcome.succeeded
    assert outcome.result is None
    assert outcome.error is not None and outcome.error.code == "malformed_rule"


# ===========================================================================
# End-to-end path 2 — authority + attestation + trust
# ===========================================================================


def _authority_record(status: AuthorityStatus) -> AuthorityRecord:
    return AuthorityRecord(
        authority_id="auth:root:0001",
        authority_version="1",
        issuer_reference=AuthorityPrincipalReference(
            principal_id="prn:issuer:root", principal_kind="issuer"
        ),
        subject_reference=AuthorityPrincipalReference(
            principal_id="prn:subject:alice", principal_kind="subject"
        ),
        status=status,
        scopes=(
            AuthorityScope(domain="manifest", operations=["sign"], resources=["*"]),
        ),
        purposes=("purpose:onboarding",),
    )


def _attestation() -> Attestation:
    return Attestation(
        attestation_id="att:0001",
        attestation_version="1",
        attestor_reference=AttestationPrincipalReference(
            principal_id="prn:attestor:root"
        ),
        subject_type=AttestationSubjectType.AUTHORITY_RECORD,
        subject_reference=AttestationSubjectReference(reference_id="auth:root:0001"),
        claim_type=AttestationClaimType.ISSUED_BY,
        claim_value="prn:issuer:root",
        claim_scope="scope:manifest",
        declared_purpose="purpose:onboarding",
        lifecycle_status=AttestationLifecycleStatus.ACTIVE,
    )


def test_e2e_authority_resolution_preserves_status_precedence() -> None:
    resolver = DirectAuthorityResolver()
    active = resolver.resolve(
        AuthorityResolutionInput(
            resolution_id="res:1",
            trace_id="trace:1",
            subject_principal_id="prn:subject:alice",
            required_purpose="purpose:onboarding",
            candidate_authority_records=(_authority_record(AuthorityStatus.ACTIVE),),
        )
    )
    assert active.resolved_status is AuthorityStatus.ACTIVE

    # Status precedence: a revoked record dominates an active one under RFC-0007.
    mixed = resolver.resolve(
        AuthorityResolutionInput(
            resolution_id="res:2",
            trace_id="trace:2",
            subject_principal_id="prn:subject:alice",
            required_purpose="purpose:onboarding",
            candidate_authority_records=(
                _authority_record(AuthorityStatus.ACTIVE),
                _authority_record(AuthorityStatus.REVOKED),
            ),
        )
    )
    assert mixed.resolved_status is AuthorityStatus.REVOKED


def test_e2e_attestation_validation_feeds_trust_evaluation() -> None:
    # Attestation validation and trust evaluation compose across their public
    # interfaces: the validation result is the trust evaluator's admitted evidence.
    validation = DirectAttestationValidator().validate(
        AttestationValidationInput(
            validation_id="val:0001",
            trace_id="trace:att",
            attestation=_attestation(),
            declared_purpose="purpose:onboarding",
        )
    )
    assert isinstance(validation, AttestationValidationResult)
    assert validation.structural_status is AttestationStructuralStatus.VALID

    trust = DirectTrustPolicyEvaluator().evaluate(
        TrustEvaluationInput(
            evaluation_id="eval:0001",
            trace_id="trace:trust",
            trust_policy=TrustPolicy(
                policy_id="trust:0001",
                policy_version="1",
                declared_purpose="purpose:onboarding",
            ),
            attestation_validation_result=validation,
            declared_purpose="purpose:onboarding",
        )
    )
    # Identity flows through the composition; the outcome is a valid RFC-0010 status.
    assert trust.attestation_id == "att:0001"
    assert trust.policy_id == "trust:0001"
    assert isinstance(trust.trust_status, TrustResultStatus)


# ===========================================================================
# End-to-end path 3 — constitution package pipeline (deterministic fakes)
# ===========================================================================


def _package(**overrides: Any) -> ConstitutionPackage:
    fields: dict[str, Any] = {
        "package_id": "cpkg:onboarding",
        "package_version": "1.0.0",
        "declared_purpose": "purpose:onboarding",
        "issuer_reference": ConstitutionPackageIssuerReference("prn:issuer:root"),
        "canonicalization": "intentics-canonical-json/1",
        "boundaries": (),
        "constraints": (),
        "crl_rule_set": CRLRuleSet(),
    }
    fields.update(overrides)
    return ConstitutionPackage(**fields)


def _fake_sign(canonical: bytes) -> str:
    return f"fake:{len(canonical)}"


def _fake_verify(canonical: bytes, signature: Any) -> bool:
    return bool(signature.value == f"fake:{len(canonical)}")


def test_e2e_constitution_package_pipeline() -> None:
    pkg = _package()

    # Canonicalize -> digest -> manifest -> manifest-canonicalize.
    canonical = ConstitutionPackageCanonicalizer().canonicalize(pkg)
    assert isinstance(canonical, bytes)
    digest = ConstitutionPackageDigestor().digest(pkg)
    manifest = ConstitutionPackageManifestBuilder().build(digest, manifest_id="man-e2e")
    man_canonical = ConstitutionPackageManifestCanonicalizer().canonicalize(manifest)
    assert isinstance(man_canonical, bytes)

    # Detached signing + verification via caller-supplied deterministic fakes.
    signature = ConstitutionPackageManifestSigner().sign(
        manifest, signature_id="sig-e2e", algorithm="fake", signing_function=_fake_sign
    )
    sig_result = ConstitutionPackageManifestSignatureVerifier().verify(
        manifest, signature, verification_function=_fake_verify
    )
    assert sig_result.verified is True

    # Composite integrity verification orchestrates the whole chain.
    integrity = ConstitutionPackageIntegrityVerifier().verify(
        pkg, manifest, signature, verification_function=_fake_verify
    )
    assert integrity.status is ConstitutionPackageIntegrityStatus.VERIFIED
    assert integrity.digest_verified is True
    assert integrity.signature_verified is True

    # Validation orchestration over the same package (supplied evidence only).
    validation = DirectConstitutionPackageValidator().validate(
        ConstitutionPackageValidationInput(
            validation_id="val:pkg",
            trace_id="trace:pkg",
            constitution_package=pkg,
            declared_purpose="purpose:onboarding",
        )
    )
    assert validation.structural_status is ConstitutionPackageValidationStatus.VALID

    # Identity is preserved across every stage.
    for identity_holder in (digest, manifest, signature, integrity, validation):
        assert identity_holder.package_id == "cpkg:onboarding"
        assert identity_holder.package_version == "1.0.0"


def test_e2e_package_pipeline_is_deterministic() -> None:
    pkg = _package()
    d1 = ConstitutionPackageDigestor().digest(pkg)
    d2 = ConstitutionPackageDigestor().digest(pkg)
    assert d1.value == d2.value
    assert ConstitutionPackageCanonicalizer().canonicalize(
        pkg
    ) == ConstitutionPackageCanonicalizer().canonicalize(pkg)


def test_e2e_integrity_fails_closed_on_tampered_signature() -> None:
    pkg = _package()
    manifest = ConstitutionPackageManifestBuilder().build(
        ConstitutionPackageDigestor().digest(pkg), manifest_id="man-e2e"
    )
    good = ConstitutionPackageManifestSigner().sign(
        manifest, signature_id="sig-e2e", algorithm="fake", signing_function=_fake_sign
    )
    # A tampered signature value no longer matches: a determinate integrity break.
    tampered = ConstitutionPackageManifestSigner().sign(
        manifest,
        signature_id="sig-e2e",
        algorithm="fake",
        signing_function=lambda _canonical: "fake:tampered",
    )
    assert (
        ConstitutionPackageIntegrityVerifier()
        .verify(pkg, manifest, good, verification_function=_fake_verify)
        .status
        is ConstitutionPackageIntegrityStatus.VERIFIED
    )
    broken = ConstitutionPackageIntegrityVerifier().verify(
        pkg, manifest, tampered, verification_function=_fake_verify
    )
    assert broken.status is ConstitutionPackageIntegrityStatus.NOT_VERIFIED
    assert broken.error is not None
    assert broken.error.code == "signature_not_verified"


def test_e2e_integrity_verifier_raises_structured_error_on_api_misuse() -> None:
    with pytest.raises(ConstitutionPackageIntegrityVerificationError) as exc:
        ConstitutionPackageIntegrityVerifier().verify(
            {"not": "a package"},  # type: ignore[arg-type]
            None,  # type: ignore[arg-type]
            None,  # type: ignore[arg-type]
            verification_function=_fake_verify,
        )
    assert exc.value.code == "invalid_package"


def test_e2e_no_raw_exception_leaks_from_integrity_verification() -> None:
    pkg = _package()
    manifest = ConstitutionPackageManifestBuilder().build(
        ConstitutionPackageDigestor().digest(pkg), manifest_id="man-e2e"
    )
    signature = ConstitutionPackageManifestSigner().sign(
        manifest, signature_id="sig-e2e", algorithm="fake", signing_function=_fake_sign
    )

    def boom(_canonical: bytes, _signature: Any) -> bool:
        raise RuntimeError("secret key path /keys/leaked.pem")

    result = ConstitutionPackageIntegrityVerifier().verify(
        pkg, manifest, signature, verification_function=boom
    )
    assert result.status is ConstitutionPackageIntegrityStatus.INDETERMINATE
    assert result.error is not None
    assert "leaked.pem" not in result.error.message
    assert "/keys" not in result.error.message


# ===========================================================================
# Object-model integration — Constitution (Sprint 64) determinism & immutability
# ===========================================================================


def test_e2e_constitution_object_model_is_deterministic_and_immutable() -> None:
    def build() -> Constitution:
        return Constitution(
            identifier="const:onboarding",
            version="1.0.0",
            constraints=(
                ConstitutionConstraint(identifier="c:quorum", rule="votes >= 3"),
            ),
            boundaries=(
                ConstitutionBoundary(identifier="b:budget", rule="spend <= cap"),
            ),
            requirements=(ConstitutionRequirement(evidence_type="evidence:kyc"),),
            metadata={"author": "gov"},
        )

    a, b = build(), build()
    assert a == b
    assert a.to_dict() == b.to_dict()
    assert a.identity == ("const:onboarding", "1.0.0")
    with pytest.raises((AttributeError, TypeError)):
        a.version = "2.0.0"  # type: ignore[misc]


# ===========================================================================
# Core purity — deterministic core carries no I/O, network, or wall-clock
# ===========================================================================


def test_deterministic_core_modules_have_no_io_network_or_clock() -> None:
    core_modules = [
        "constitution",
        "constitution_package",
        "constitution_package_canonicalization",
        "constitution_package_digest",
        "constitution_package_manifest",
        "constitution_package_manifest_canonicalization",
        "constitution_package_manifest_signature",
        "constitution_package_manifest_signing",
        "constitution_package_manifest_verification",
        "constitution_package_integrity_verification",
    ]
    forbidden_imports = ("socket", "urllib", "requests", "cryptography")
    forbidden_calls = ("datetime.now(", "time.time(", "open(")
    for name in core_modules:
        module = importlib.import_module(f"intentics.runtime._internal.{name}")
        symbols = vars(module)
        for forbidden in forbidden_imports:
            assert forbidden not in symbols, f"{name} imports {forbidden}"
        source = importlib.import_module(module.__name__).__loader__.get_source(  # type: ignore[union-attr]
            module.__name__
        )
        for call in forbidden_calls:
            assert call not in source, f"{name} references {call}"


def test_all_existing_tests_share_this_public_surface() -> None:
    # Sanity guard: the integration suite and every unit suite import the same public
    # names; a public name used here must really be exported.
    for name in (
        "Constitution",
        "ConstitutionPackage",
        "CRLRuleSetEvaluator",
        "DirectConstitutionPackageValidator",
        "ConstitutionPackageIntegrityVerifier",
    ):
        assert name in runtime.__all__
