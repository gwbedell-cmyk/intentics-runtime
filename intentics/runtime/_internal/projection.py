"""Private definitions of the RFC-0006 evaluation input projection.

This module builds the **closed evaluation input** (RFC-0006): the single,
explicit object over which a *future* CRL evaluator will read facts by dotted
field reference (RFC-0005 §9). It converts an admitted
:class:`ConstitutionalRequest` and explicitly admitted context observations into
a :class:`ConstitutionalEvaluationInput` with the two RFC-0006 namespaces —
``nact`` and ``context``.

Projection is **not** evaluation. This module never compiles, evaluates,
verifies, executes, scores, judges, enforces, escalates, allows, denies, grants,
resolves a field reference, or returns ``granted`` / ``not_granted`` /
``indeterminate``. It constructs the closed input and nothing more.

The projection is **closed** (RFC-0006 EP-2): it makes no external call, reads no
application state, admits nothing the caller did not admit, infers nothing from
missing data, and never mutates the original request. Missing data stays missing
(RFC-0006 EP-5, §7.4): an admitted fact that is simply absent is *omitted* from
the input — not guessed, not defaulted, not encoded as null — so that a future
evaluator can honestly resolve it to ``UNKNOWN`` → indeterminate (RFC-0005 §14).

Scope note (honest partiality of the ``nact`` namespace). RFC-0006 §4.1 fixes
``nact.action_specification`` as the canonical ``ConstitutionalRequest.to_dict()``
object; this module populates exactly that. The remaining ``nact.*`` fields
(issuer, constitution reference, authority demand, timestamps, …) originate in an
NAct (RFC-0001), a type the Runtime has not implemented yet. Per doctrine they are
**not fabricated**: they are simply absent — i.e. *missing* — which is the correct
RFC-0006 §7.4 behaviour. When the NAct type exists, the projector will populate
them; until then they remain honestly missing.

This is a private module. Consumers must import these structures through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Any

from intentics.runtime._internal.model import ConstitutionalRequest
from intentics.runtime._internal.validation import (
    _EMPTY_STR_MAP,
    _freeze_str_mapping,
    _parse_datetime,
    _require_aware_datetime,
    _require_field,
    _require_mapping,
    _require_non_empty_str,
)

# The only context observations RFC-0006 §5 admits into the input.
_OBSERVATION_KEYS = frozenset({"verification_time", "testimony", "evidence"})


def _freeze_structure(value: object, field_name: str) -> Any:
    """Deep-freeze admitted data into immutable, JSON-shaped structures.

    Mappings become read-only proxies, sequences become tuples, and scalars pass
    through. ``None`` is rejected: RFC-0006 §7.1 has no null value — absence is
    represented by omission, never by null.
    """
    if isinstance(value, Mapping):
        frozen: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(
                    f"{field_name} keys must be str, got {type(key).__name__}"
                )
            frozen[key] = _freeze_structure(item, f"{field_name}.{key}")
        return MappingProxyType(frozen)
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_structure(item, f"{field_name}[]") for item in value)
    if isinstance(value, (str, int, float)):  # bool is a subclass of int
        return value
    if value is None:
        raise ValueError(
            f"{field_name} must not be null; RFC-0006 represents absence by "
            f"omission, not null"
        )
    raise TypeError(
        f"{field_name} must be a str, number, bool, mapping, or sequence, "
        f"got {type(value).__name__}"
    )


def _thaw_structure(value: Any) -> Any:
    """Convert frozen structures back into plain dict/list for serialization."""
    if isinstance(value, Mapping):
        return {key: _thaw_structure(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw_structure(item) for item in value]
    return value


@dataclass(frozen=True, slots=True)
class ConstitutionalEvaluationInput:
    """The closed evaluation input a future CRL evaluator will read (RFC-0006).

    It carries the two RFC-0006 namespaces — ``nact`` and ``context`` — as
    deeply-immutable mappings, plus descriptive provenance (the request
    identifier it was projected from, a trace identifier, a timezone-aware
    creation timestamp, and metadata). A field reference (RFC-0005 §9) reads only
    the ``nact`` / ``context`` namespaces; the provenance fields are *about* the
    projection and are not rule-addressable.

    The object holds no result and exposes no resolution or evaluation method. It
    describes the facts available to evaluation; it performs none.
    """

    nact: Mapping[str, Any]
    context: Mapping[str, Any]
    request_identifier: str
    trace_id: str
    created_at: datetime
    metadata: Mapping[str, str] = dataclass_field(
        default_factory=lambda: _EMPTY_STR_MAP
    )

    def __post_init__(self) -> None:
        if not isinstance(self.nact, Mapping):
            raise TypeError(f"nact must be a mapping, got {type(self.nact).__name__}")
        if not isinstance(self.context, Mapping):
            raise TypeError(
                f"context must be a mapping, got {type(self.context).__name__}"
            )
        object.__setattr__(self, "nact", _freeze_structure(dict(self.nact), "nact"))
        object.__setattr__(
            self, "context", _freeze_structure(dict(self.context), "context")
        )
        object.__setattr__(
            self,
            "request_identifier",
            _require_non_empty_str(self.request_identifier, "request_identifier"),
        )
        object.__setattr__(
            self, "trace_id", _require_non_empty_str(self.trace_id, "trace_id")
        )
        object.__setattr__(
            self, "created_at", _require_aware_datetime(self.created_at, "created_at")
        )
        object.__setattr__(
            self, "metadata", _freeze_str_mapping(self.metadata, "metadata")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "nact": _thaw_structure(self.nact),
            "context": _thaw_structure(self.context),
            "request_identifier": self.request_identifier,
            "trace_id": self.trace_id,
            "created_at": self.created_at.isoformat(),
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstitutionalEvaluationInput:
        data = _require_mapping(data, cls.__name__)
        return cls(
            nact=_require_field(data, "nact", cls.__name__),
            context=_require_field(data, "context", cls.__name__),
            request_identifier=_require_field(data, "request_identifier", cls.__name__),
            trace_id=_require_field(data, "trace_id", cls.__name__),
            created_at=_parse_datetime(
                _require_field(data, "created_at", cls.__name__), cls.__name__
            ),
            metadata=data.get("metadata", _EMPTY_STR_MAP),
        )


class EvaluationInputProjector:
    """Projects an admitted request + admitted observations into a closed input.

    Infrastructural construction only — see the module docstring. The projector
    admits explicit data into the RFC-0006 namespaces; it evaluates nothing,
    reads no external state, and infers nothing.
    """

    def project(
        self,
        request: ConstitutionalRequest,
        *,
        observations: Mapping[str, Any] | None = None,
        trace_id: str | None = None,
        created_at: datetime | None = None,
        metadata: Mapping[str, str] | None = None,
    ) -> ConstitutionalEvaluationInput:
        """Project ``request`` and admitted ``observations`` into a closed input.

        ``observations`` is the RFC-0006 §5 admitted context: an optional mapping
        with keys ``verification_time`` (RFC 3339 UTC string), ``testimony``, and
        ``evidence`` (open maps of ``<type> -> true`` presence markers). Anything
        absent stays absent (missing); nothing is inferred. Supplied
        ``trace_id`` / ``created_at`` / ``metadata`` are descriptive provenance.

        Raises:
            TypeError: if ``request`` is not a ConstitutionalRequest, or an
                argument has the wrong type.
            ValueError: if the observations structure or an identifier is invalid.
        """
        if not isinstance(request, ConstitutionalRequest):
            raise TypeError(
                f"request must be a ConstitutionalRequest, "
                f"got {type(request).__name__}"
            )

        # nact: only the grounded action_specification (RFC-0006 §4.1). All other
        # nact.* fields have no NAct source yet and are left honestly missing.
        # request.to_dict() returns fresh structures, so the request is not aliased
        # or mutated.
        nact: dict[str, Any] = {"action_specification": request.to_dict()}

        context = self._project_context(observations)

        resolved_trace = (
            _require_non_empty_str(trace_id, "trace_id")
            if trace_id is not None
            else request.identifier
        )
        resolved_created_at = (
            created_at if created_at is not None else datetime.now(timezone.utc)
        )

        return ConstitutionalEvaluationInput(
            nact=nact,
            context=context,
            request_identifier=request.identifier,
            trace_id=resolved_trace,
            created_at=resolved_created_at,
            metadata=metadata if metadata is not None else _EMPTY_STR_MAP,
        )

    def _project_context(
        self, observations: Mapping[str, Any] | None
    ) -> dict[str, Any]:
        context: dict[str, Any] = {}
        testimony: dict[str, bool] = {}
        evidence: dict[str, bool] = {}
        if observations is not None:
            observations = _require_mapping(observations, "observations")
            unknown = sorted(
                key for key in observations if key not in _OBSERVATION_KEYS
            )
            if unknown:
                raise ValueError(
                    f"admitted observations have unknown field(s): "
                    f"{', '.join(unknown)} (only verification_time, testimony, and "
                    f"evidence are admitted per RFC-0006 section 5)"
                )
            if "verification_time" in observations:
                context["verification_time"] = _require_non_empty_str(
                    observations["verification_time"], "verification_time"
                )
            testimony = self._presence_map(observations.get("testimony"), "testimony")
            evidence = self._presence_map(observations.get("evidence"), "evidence")
        # testimony/evidence are open maps that always exist; unlisted types are
        # missing keys within them (RFC-0006 §7.3), not a missing namespace.
        context["testimony"] = testimony
        context["evidence"] = evidence
        return context

    @staticmethod
    def _presence_map(value: object, field_name: str) -> dict[str, bool]:
        if value is None:
            return {}
        if not isinstance(value, Mapping):
            raise TypeError(
                f"observations '{field_name}' must be a mapping, "
                f"got {type(value).__name__}"
            )
        result: dict[str, bool] = {}
        for key, marker in value.items():
            if not isinstance(key, str) or not key:
                raise ValueError(
                    f"observations '{field_name}' keys must be non-empty str"
                )
            if marker is not True:
                raise ValueError(
                    f"observations '{field_name}.{key}' must be the presence marker "
                    f"true (RFC-0006 section 5); absence is expressed by omission"
                )
            result[key] = True
        return result
