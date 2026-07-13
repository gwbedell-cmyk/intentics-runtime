"""Private definition of the evaluation-record digest.

This module computes a **deterministic cryptographic digest** over the canonical
form of a :class:`ConstitutionalEvaluationRecord` (Sprint 16). It digests the
Sprint 18 canonical bytes, so the same record content always yields the same
digest — a stable *fingerprint* that future signing, attestation, and verifier
modules can refer to.

A digest is **only** a fingerprint. It is **not** proof of truth, **not** a
signature, **not** attestation, and **not** verification. It says "this is the
canonical content that was digested"; it makes no claim that the record is
authentic, authorized, untampered, or legitimate. Establishing those is the job of
later signing (integrity) and verifier (RFC-0004, legitimacy) layers, which will
*consume* this digest.

Algorithm and format. The digest uses **SHA-256** over the UTF-8 canonical bytes,
and the digest value is a **lowercase hex** string (64 characters). The algorithm
is fixed (not configurable) but recorded explicitly on the result, so a future
change of algorithm is a deliberate, self-describing act. The digest also records
the **canonicalization policy identifier** it was computed against, so a digest is
never ambiguous about which canonical form produced it.

The digest result adds nothing beyond the fingerprint: no signature, signer,
public key, attestation, verifier result, decision, aggregate verdict, summary,
count, or score. The digestor mutates nothing.

This is a private module. Consumers must import the digestor through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from intentics.runtime._internal.evaluation_record import (
    ConstitutionalEvaluationRecord,
)
from intentics.runtime._internal.record_canonicalization import (
    _CANONICALIZATION_ID,
    EvaluationRecordCanonicalizationError,
    EvaluationRecordCanonicalizer,
)
from intentics.runtime._internal.result import RuntimeErrorDetail
from intentics.runtime._internal.validation import _require_non_empty_str

# The digest algorithm this module implements (RFC-agnostic default; SHA-256).
_ALGORITHM = "sha-256"

# Error codes carried on an EvaluationRecordDigestError.detail.
_CODE_INVALID_RECORD = "invalid_record"
_CODE_CANONICALIZATION_FAILED = "canonicalization_failed"


class EvaluationRecordDigestError(Exception):
    """A structured error raised when a record cannot be digested.

    This covers an input that is not a :class:`ConstitutionalEvaluationRecord`, or
    a failure to obtain the canonical form to digest. The ``detail`` is a
    :class:`RuntimeErrorDetail`.
    """

    def __init__(
        self, code: str, message: str, details: Mapping[str, str] | None = None
    ) -> None:
        self.detail = RuntimeErrorDetail(
            code=code, message=message, details=details or {}
        )
        super().__init__(message)

    @property
    def code(self) -> str:
        return self.detail.code


@dataclass(frozen=True, slots=True)
class EvaluationRecordDigest:
    """A deterministic fingerprint of a canonical evaluation record.

    It carries the record's identity (``record_id`` / ``trace_id``), the digest
    ``algorithm`` and its lowercase-hex ``value``, and the ``canonicalization``
    policy identifier the value was computed against. It is a fingerprint and
    nothing more: no signature, signer, public key, attestation, verifier result,
    or any decision/aggregate surface.
    """

    record_id: str
    trace_id: str
    algorithm: str
    value: str
    canonicalization: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "record_id", _require_non_empty_str(self.record_id, "record_id")
        )
        object.__setattr__(
            self, "trace_id", _require_non_empty_str(self.trace_id, "trace_id")
        )
        object.__setattr__(
            self, "algorithm", _require_non_empty_str(self.algorithm, "algorithm")
        )
        object.__setattr__(self, "value", _require_non_empty_str(self.value, "value"))
        object.__setattr__(
            self,
            "canonicalization",
            _require_non_empty_str(self.canonicalization, "canonicalization"),
        )
        # The value is a lowercase hex fingerprint.
        if any(ch not in "0123456789abcdef" for ch in self.value):
            raise ValueError("digest value must be a lowercase hex string")

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_id": self.record_id,
            "trace_id": self.trace_id,
            "algorithm": self.algorithm,
            "value": self.value,
            "canonicalization": self.canonicalization,
        }


class EvaluationRecordDigestor:
    """Computes an :class:`EvaluationRecordDigest` for an evaluation record.

    It obtains the Sprint 18 canonical bytes and computes a SHA-256 digest over
    them. It holds no mutable state and is a pure function object; it mutates
    nothing and neither signs, attests, verifies, nor decides.
    """

    def __init__(self) -> None:
        self._canonicalizer = EvaluationRecordCanonicalizer()

    def digest(self, record: ConstitutionalEvaluationRecord) -> EvaluationRecordDigest:
        """Return the SHA-256 digest of ``record``'s canonical form.

        The same record content always yields the same digest. The record and
        everything it embeds are left unmodified.

        Raises:
            EvaluationRecordDigestError: if ``record`` is not a
                :class:`ConstitutionalEvaluationRecord`, or its canonical form
                cannot be produced.
        """
        if not isinstance(record, ConstitutionalEvaluationRecord):
            raise EvaluationRecordDigestError(
                _CODE_INVALID_RECORD,
                "record must be a ConstitutionalEvaluationRecord, "
                f"got {type(record).__name__}",
            )
        try:
            canonical = self._canonicalizer.canonicalize(record)
        except EvaluationRecordCanonicalizationError as exc:
            raise EvaluationRecordDigestError(
                _CODE_CANONICALIZATION_FAILED,
                f"could not canonicalize record for digest: {exc}",
                details={"cause": exc.code},
            ) from exc

        value = hashlib.sha256(canonical).hexdigest()
        return EvaluationRecordDigest(
            record_id=record.record_id,
            trace_id=record.trace_id,
            algorithm=_ALGORITHM,
            value=value,
            canonicalization=_CANONICALIZATION_ID,
        )
