"""Private definition of the RFC-0003 §4.4 Constitution-wide verdict composition.

This module implements the narrow, deterministic, fail-closed layer that composes a
**Constitution-wide verdict** from *already-produced* per-component outcomes, exactly
as specified by RFC-0003 §4.4. It contributes two things:

1. ``ConstitutionRequirementOutcome`` — the immutable outcome model for a single
   RFC-0003 §3.4 requirement, carrying the closed three-valued vocabulary
   *met* / *unmet* / *indeterminate* and the responsible requirement identifier.
   It is a **data model only**: this module never evaluates a requirement, never
   resolves or integrity-checks an observation, and never decides *met* / *unmet* /
   *indeterminate* itself. Producing these outcomes is the job of a future
   requirement evaluator (deferred pending the opaque testimony/evidence reference
   and integrity grammar — RFC-0003 OQ-3 and the pending RFC-0002 amendment).

2. ``ConstitutionVerdictComposer`` — a pure fold over a supplied set of constraint
   outcomes, boundary outcomes, and requirement outcomes, producing a
   ``ConstitutionVerdict`` under the normative precedence
   **indeterminate ► not_granted ► granted** (RFC-0003 §4.4).

It answers exactly one question:

    Given the outcomes of the demand-referenced constraints and boundaries plus the
    constitution's requirements, what is the Constitution-wide verdict, and which
    components are responsible for any non-granted result?

**Pure composition over already-supplied outcomes.** The caller is responsible for
having already selected the constraints and boundaries *named by the NAct's
authority_demand* (RFC-0003 §4.4) and for having evaluated every supplied component;
this composer selects nothing, evaluates nothing, and reads no NAct, Constitution, or
LegitimacyContext. It merely folds the outcomes it is handed.

**Precedence is normative and total (RFC-0003 §4.4).** With the referenced components
being the supplied constraints + boundaries + all requirements:

1. if **any** component is *indeterminate* → the verdict is **indeterminate**;
2. else if **any** constraint is *violated*, **any** boundary is *exceeded*, or
   **any** requirement is *unmet* → the verdict is **not_granted**;
3. else (every constraint *satisfied*, every boundary *within*, every requirement
   *met*) → the verdict is **granted**.

Indeterminacy dominates so an unobservable fact is never silently resolved in favour
of a grant. An **empty** referenced set composes to a **vacuous grant** (§4.4). Every
non-granted verdict carries the identifiers of the responsible components, so the
verifier can report reasons; a granted verdict carries none.

**Weight is inert here.** A component's weight is reserved for a future RFC-0004 μ/ξ
scoring layer; this composer never reads, multiplies, ranks, normalizes, or lets it
affect the verdict.

**Fail closed, never invent semantics.** A supplied constraint/boundary outcome that
carries a structured evaluation *error* rather than a CRL result has no §4.4 status;
§4.4 defines no composition rule for an un-evaluated component, and the doctrine
forbids mapping a binding/CRL failure to *not_granted* or *indeterminate*. Such an
input is therefore **rejected** with a structured error, never folded. This is a
single-Constitution verdict on one demand: it renders no verifier determination,
computes no μ/ξ, and closes no RFC arc.

This is a private module. Consumers must import these types through the public Runtime
API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any

from intentics.runtime._internal.constitution_predicate_evaluation import (
    ConstitutionPredicateEvaluationOutcome,
    ConstitutionPredicateKind,
)
from intentics.runtime._internal.crl import CRLResultLabel
from intentics.runtime._internal.result import RuntimeErrorDetail

# Machine-readable error codes carried on a ConstitutionVerdictCompositionError. They
# preserve the required distinctions: an argument of the wrong type; a predicate outcome
# supplied under the wrong component group (a boundary outcome in the constraints list,
# or vice versa); and a predicate outcome that carries a structured error instead of an
# evaluated CRL result and so has no RFC-0003 §4.4 status to compose.
_CODE_INVALID_COMPONENT_OUTCOME = "invalid_component_outcome"
_CODE_MISLABELED_COMPONENT = "mislabeled_component"
_CODE_UNEVALUATED_COMPONENT = "unevaluated_component"

# The RFC-0003 §4.4 / §4.3 status word attached to a responsible-component finding. Only
# non-positive statuses ever appear in a finding (findings are the *reasons* for a
# non-granted verdict): a violated constraint, an exceeded boundary, an unmet
# requirement, or an indeterminate component of any kind.
_STATUS_VIOLATED = "violated"
_STATUS_EXCEEDED = "exceeded"
_STATUS_UNMET = "unmet"
_STATUS_INDETERMINATE = "indeterminate"
_NEGATIVE_STATUSES = frozenset({_STATUS_VIOLATED, _STATUS_EXCEEDED, _STATUS_UNMET})
_FINDING_STATUSES = _NEGATIVE_STATUSES | {_STATUS_INDETERMINATE}


class ConstitutionRequirementStatus(Enum):
    """The closed three-valued outcome vocabulary of an RFC-0003 §3.4 requirement.

    Per RFC-0003 §4.3: *met* (an admitted observation of the required type is present
    and integrity-valid), *unmet* (the context is authoritative and no integral
    observation is present), or *indeterminate* (the context cannot decide). This is a
    typed vocabulary only; this module produces no member — deciding a requirement's
    status is a future evaluator's job.
    """

    MET = "met"
    UNMET = "unmet"
    INDETERMINATE = "indeterminate"


class ConstitutionComponentKind(Enum):
    """The closed set of RFC-0003 component families a verdict is composed from.

    Distinct from the closed ``ConstitutionPredicateKind`` (``constraint`` /
    ``boundary``): the verdict layer additionally ranges over ``requirement`` — a
    presence/integrity obligation that is deliberately **not** a predicate. This enum
    exists so a responsible-component finding can name *which* family it came from; it
    does not widen ``ConstitutionPredicateKind``.
    """

    CONSTRAINT = "constraint"
    BOUNDARY = "boundary"
    REQUIREMENT = "requirement"


class ConstitutionVerdictLabel(Enum):
    """The three Constitution-wide verdict labels of RFC-0003 §4.4.

    A Constitution-wide verdict on one authority demand — a distinct semantic layer
    from a single predicate's ``CRLResultLabel``. Per §4.5 it *orients* toward (but
    never renders) a verifier determination: *indeterminate* → unverifiable,
    *not_granted* → invalid, *granted* → the demand condition of valid.
    """

    GRANTED = "granted"
    NOT_GRANTED = "not_granted"
    INDETERMINATE = "indeterminate"


class ConstitutionVerdictCompositionError(Exception):
    """A structured, fail-closed error raised when the supplied outcomes cannot compose.

    Covers a wrong-typed argument, a predicate outcome supplied under the wrong
    component group, and a predicate outcome carrying a structured evaluation error
    (which has no RFC-0003 §4.4 status). The ``detail`` is a
    :class:`RuntimeErrorDetail`.
    """

    def __init__(
        self, code: str, message: str, details: dict[str, str] | None = None
    ) -> None:
        self.detail = RuntimeErrorDetail(
            code=code, message=message, details=details or {}
        )
        super().__init__(message)

    @property
    def code(self) -> str:
        return self.detail.code


@dataclass(frozen=True, slots=True)
class ConstitutionRequirementOutcome:
    """The immutable outcome of evaluating one RFC-0003 §3.4 requirement.

    Carries the requirement's ``identifier`` (its opaque target type token, RFC-0003
    §3.4 / OQ-3), the closed three-valued ``status`` (*met* / *unmet* / *indeterminate*,
    RFC-0003 §4.3), and an optional human-readable ``reason``. It is a data carrier:
    constructing one asserts nothing about how the status was reached — no observation
    is resolved or integrity-checked here.
    """

    identifier: str
    status: ConstitutionRequirementStatus
    reason: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.identifier, str) or not self.identifier:
            raise ValueError("identifier must be a non-empty str")
        if not isinstance(self.status, ConstitutionRequirementStatus):
            raise TypeError(
                "status must be a ConstitutionRequirementStatus, "
                f"got {type(self.status).__name__}"
            )
        if self.reason is not None and not isinstance(self.reason, str):
            raise TypeError(
                f"reason must be a str or None, got {type(self.reason).__name__}"
            )

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "identifier": self.identifier,
            "status": self.status.value,
        }
        if self.reason is not None:
            data["reason"] = self.reason
        return data


@dataclass(frozen=True, slots=True)
class ConstitutionVerdictFinding:
    """One responsible-component finding attached to a non-granted verdict.

    Names the component family (``kind``), the component ``identifier``, and the
    RFC-0003 §4.4/§4.3 ``status`` word that made it responsible — a *violated*
    constraint, an *exceeded* boundary, an *unmet* requirement, or an *indeterminate*
    component. Only non-positive statuses ever appear here; a satisfied/within/met
    component is never a finding.
    """

    kind: ConstitutionComponentKind
    identifier: str
    status: str

    def __post_init__(self) -> None:
        if not isinstance(self.kind, ConstitutionComponentKind):
            raise TypeError(
                "kind must be a ConstitutionComponentKind, "
                f"got {type(self.kind).__name__}"
            )
        if not isinstance(self.identifier, str) or not self.identifier:
            raise ValueError("identifier must be a non-empty str")
        if self.status not in _FINDING_STATUSES:
            raise ValueError(
                "status must be one of "
                f"{sorted(_FINDING_STATUSES)}, got {self.status!r}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "identifier": self.identifier,
            "status": self.status,
        }


@dataclass(frozen=True, slots=True)
class ConstitutionVerdict:
    """The immutable Constitution-wide verdict on one authority demand (RFC-0003 §4.4).

    Carries the ``verdict`` label and, for any non-granted verdict, the deterministic
    tuple of responsible-component ``findings``. Per §4.4 a granted verdict carries no
    findings and every non-granted verdict MUST carry at least one; an indeterminate
    verdict's findings are exactly the indeterminate components and a not_granted
    verdict's are exactly the violated/exceeded/unmet ones.
    """

    verdict: ConstitutionVerdictLabel
    findings: tuple[ConstitutionVerdictFinding, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.verdict, ConstitutionVerdictLabel):
            raise TypeError(
                "verdict must be a ConstitutionVerdictLabel, "
                f"got {type(self.verdict).__name__}"
            )
        findings = tuple(self.findings)
        object.__setattr__(self, "findings", findings)
        if any(not isinstance(f, ConstitutionVerdictFinding) for f in findings):
            raise TypeError("every finding must be a ConstitutionVerdictFinding")
        if self.verdict is ConstitutionVerdictLabel.GRANTED:
            if findings:
                raise ValueError("a granted verdict must carry no findings")
        elif not findings:
            raise ValueError("a non-granted verdict must carry at least one finding")
        if self.verdict is ConstitutionVerdictLabel.INDETERMINATE and any(
            f.status != _STATUS_INDETERMINATE for f in findings
        ):
            raise ValueError(
                "an indeterminate verdict's findings must all be indeterminate"
            )
        if self.verdict is ConstitutionVerdictLabel.NOT_GRANTED and any(
            f.status not in _NEGATIVE_STATUSES for f in findings
        ):
            raise ValueError(
                "a not_granted verdict's findings must all be "
                "violated/exceeded/unmet"
            )

    @property
    def granted(self) -> bool:
        """True iff the Constitution-wide verdict is a grant."""
        return self.verdict is ConstitutionVerdictLabel.GRANTED

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict.value,
            "findings": [f.to_dict() for f in self.findings],
        }


# The §4.4/§4.3 negative status word for a not_granted constraint vs boundary. A met
# vocabulary is per-kind: a constraint is *violated*, a boundary is *exceeded*.
_NEGATIVE_STATUS_BY_KIND = {
    ConstitutionComponentKind.CONSTRAINT: _STATUS_VIOLATED,
    ConstitutionComponentKind.BOUNDARY: _STATUS_EXCEEDED,
}


class ConstitutionVerdictComposer:
    """Composes a Constitution-wide verdict from already-produced component outcomes.

    A pure function object: it holds no state, reads no clock, opens no file, touches no
    network, mutates no argument, selects no component, evaluates nothing, and returns
    an equal verdict for equal inputs. It folds the supplied outcomes under the RFC-0003
    §4.4 precedence and nothing more.
    """

    __slots__ = ()

    def compose(
        self,
        *,
        constraints: Sequence[ConstitutionPredicateEvaluationOutcome] = (),
        boundaries: Sequence[ConstitutionPredicateEvaluationOutcome] = (),
        requirements: Sequence[ConstitutionRequirementOutcome] = (),
    ) -> ConstitutionVerdict:
        """Compose the verdict of the demand-referenced components (RFC-0003 §4.4).

        ``constraints`` and ``boundaries`` are the outcomes of the constraints and
        boundaries *already selected* by the NAct's authority_demand; ``requirements``
        are the outcomes of all the constitution's requirements. Any omitted group
        defaults to empty; all three empty composes to a vacuous grant.

        Raises :class:`ConstitutionVerdictCompositionError` (fail closed) if an argument
        is wrong-typed, a predicate outcome is supplied under the wrong group, or a
        predicate outcome carries a structured evaluation error (which has no §4.4
        status). It never raises for a legitimately indeterminate or negative component.
        """
        # Derive a (kind, identifier, lattice-status) triple per component, in the fixed
        # group order constraints -> boundaries -> requirements, preserving supplied
        # order within each group. Determinism of the findings order follows from this.
        indeterminate: list[ConstitutionVerdictFinding] = []
        negative: list[ConstitutionVerdictFinding] = []

        for outcome in constraints:
            self._classify_predicate(
                outcome, ConstitutionComponentKind.CONSTRAINT, indeterminate, negative
            )
        for outcome in boundaries:
            self._classify_predicate(
                outcome, ConstitutionComponentKind.BOUNDARY, indeterminate, negative
            )
        for req in requirements:
            self._classify_requirement(req, indeterminate, negative)

        # Precedence: indeterminate dominates, then not_granted, else a (possibly
        # vacuous) grant. Findings are exactly the components at the deciding tier.
        if indeterminate:
            return ConstitutionVerdict(
                verdict=ConstitutionVerdictLabel.INDETERMINATE,
                findings=tuple(indeterminate),
            )
        if negative:
            return ConstitutionVerdict(
                verdict=ConstitutionVerdictLabel.NOT_GRANTED,
                findings=tuple(negative),
            )
        return ConstitutionVerdict(verdict=ConstitutionVerdictLabel.GRANTED)

    # -- helpers ------------------------------------------------------------

    def _classify_predicate(
        self,
        outcome: object,
        expected_kind: ConstitutionComponentKind,
        indeterminate: list[ConstitutionVerdictFinding],
        negative: list[ConstitutionVerdictFinding],
    ) -> None:
        if not isinstance(outcome, ConstitutionPredicateEvaluationOutcome):
            raise ConstitutionVerdictCompositionError(
                _CODE_INVALID_COMPONENT_OUTCOME,
                f"each {expected_kind.value} outcome must be a "
                "ConstitutionPredicateEvaluationOutcome, "
                f"got {type(outcome).__name__}",
            )
        actual_kind = self._predicate_kind(outcome.kind)
        if actual_kind is not expected_kind:
            raise ConstitutionVerdictCompositionError(
                _CODE_MISLABELED_COMPONENT,
                f"a {actual_kind.value} outcome was supplied under "
                f"{expected_kind.value}s",
                {"identifier": outcome.identifier},
            )
        if outcome.result is None:
            # A binding/CRL failure has no RFC-0003 §4.4 status; refuse to invent one.
            raise ConstitutionVerdictCompositionError(
                _CODE_UNEVALUATED_COMPONENT,
                f"the {expected_kind.value} outcome carries a structured error, not an "
                "evaluated CRL result, and has no RFC-0003 §4.4 status to compose",
                {"identifier": outcome.identifier},
            )
        if outcome.result is CRLResultLabel.GRANTED:
            return  # satisfied / within: positive, contributes no finding
        if outcome.result is CRLResultLabel.INDETERMINATE:
            indeterminate.append(
                ConstitutionVerdictFinding(
                    kind=expected_kind,
                    identifier=outcome.identifier,
                    status=_STATUS_INDETERMINATE,
                )
            )
            return
        # CRLResultLabel.NOT_GRANTED: violated (constraint) / exceeded (boundary)
        negative.append(
            ConstitutionVerdictFinding(
                kind=expected_kind,
                identifier=outcome.identifier,
                status=_NEGATIVE_STATUS_BY_KIND[expected_kind],
            )
        )

    def _classify_requirement(
        self,
        outcome: object,
        indeterminate: list[ConstitutionVerdictFinding],
        negative: list[ConstitutionVerdictFinding],
    ) -> None:
        if not isinstance(outcome, ConstitutionRequirementOutcome):
            raise ConstitutionVerdictCompositionError(
                _CODE_INVALID_COMPONENT_OUTCOME,
                "each requirement outcome must be a ConstitutionRequirementOutcome, "
                f"got {type(outcome).__name__}",
            )
        if outcome.status is ConstitutionRequirementStatus.MET:
            return  # positive, contributes no finding
        if outcome.status is ConstitutionRequirementStatus.INDETERMINATE:
            indeterminate.append(
                ConstitutionVerdictFinding(
                    kind=ConstitutionComponentKind.REQUIREMENT,
                    identifier=outcome.identifier,
                    status=_STATUS_INDETERMINATE,
                )
            )
            return
        # ConstitutionRequirementStatus.UNMET
        negative.append(
            ConstitutionVerdictFinding(
                kind=ConstitutionComponentKind.REQUIREMENT,
                identifier=outcome.identifier,
                status=_STATUS_UNMET,
            )
        )

    @staticmethod
    def _predicate_kind(
        kind: ConstitutionPredicateKind,
    ) -> ConstitutionComponentKind:
        # The closed predicate kinds map one-to-one onto their component families.
        if kind is ConstitutionPredicateKind.CONSTRAINT:
            return ConstitutionComponentKind.CONSTRAINT
        return ConstitutionComponentKind.BOUNDARY
