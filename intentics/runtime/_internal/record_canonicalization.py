"""Private definition of canonical evaluation-record serialization.

This module produces a **deterministic canonical form** of a
:class:`ConstitutionalEvaluationRecord` (Sprint 16): the same record content
always serializes to exactly the same bytes. It is the stable substrate that
future hashing, signing, attestation, and verifier modules will consume.

It is **only** that substrate. Canonicalization is **not** proof: it does not
hash, sign, attest, or verify anything, and it neither interprets nor decides.
It adds nothing to the record — no hash, signature, attestation, verifier result,
decision, aggregate verdict, summary, count, score, or allow/deny/authorize field.
It is a pure, faithful re-encoding of what the record already holds.

Canonical form. The output is **UTF-8 bytes of canonical JSON** built from the
record's own ``to_dict``:

* **object keys are sorted** (recursively), so key insertion order never affects
  the bytes;
* **stable, compact separators** (``","`` / ``":"``) with no whitespace;
* **UTF-8** output (``ensure_ascii=False``), so the bytes are a faithful text
  encoding rather than an ASCII-escaped one;
* **no NaN/Infinity** (``allow_nan=False``) — non-standard JSON tokens are
  rejected;
* **array order is preserved** — the per-rule ``outcomes`` list order is
  meaningful (rule insertion order, Sprint 15) and already deterministic, so it is
  kept as-is; only *object key* order is normalized.

Because every value a record serializes to is a string, ``null``, or a nested
object/array of those (there are no floats or integers), there are no
number-formatting ambiguities to resolve. The record's own structural validation
(Sprints 16-17) guarantees serializable content; the unserializable path here is a
defensive backstop that fails clearly rather than raising a raw ``TypeError``.

Timestamp / verdict discipline (unchanged). The record's operational
``created_at`` is preserved in the canonical form; the embedded CRL verdict
results carry no timestamp and gain none here.

This is a private module. Consumers must import the canonicalizer through the
public Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import json
from collections.abc import Mapping

from intentics.runtime._internal.evaluation_record import (
    ConstitutionalEvaluationRecord,
)
from intentics.runtime._internal.result import RuntimeErrorDetail

# A stable identifier for the canonical-JSON policy this module implements
# (sorted keys, compact separators, UTF-8, no NaN/Infinity, preserved array order).
# If that policy ever changes, this identifier MUST change so that digests or
# signatures computed over the old and new canonical forms are distinguishable.
_CANONICALIZATION_ID = "intentics-canonical-json/1"

# Error codes carried on an EvaluationRecordCanonicalizationError.detail.
_CODE_INVALID_RECORD = "invalid_record"
_CODE_UNSERIALIZABLE = "unserializable_record"


class EvaluationRecordCanonicalizationError(Exception):
    """A structured error raised when a record cannot be canonicalized.

    This covers an input that is not a :class:`ConstitutionalEvaluationRecord`, or
    a record whose content is not canonically serializable (an unserializable
    metadata value or unsupported nested value). The ``detail`` is a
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


class EvaluationRecordCanonicalizer:
    """Produces the deterministic canonical form of an evaluation record.

    See the module docstring for the canonical-JSON policy. The canonicalizer
    holds no state; it is a pure function object that mutates nothing.
    """

    def canonicalize(self, record: ConstitutionalEvaluationRecord) -> bytes:
        """Return the canonical UTF-8 JSON bytes of ``record``.

        The same record content always yields identical bytes. The record and
        everything it embeds are left unmodified.

        Raises:
            EvaluationRecordCanonicalizationError: if ``record`` is not a
                :class:`ConstitutionalEvaluationRecord`, or its content is not
                canonically serializable.
        """
        if not isinstance(record, ConstitutionalEvaluationRecord):
            raise EvaluationRecordCanonicalizationError(
                _CODE_INVALID_RECORD,
                "record must be a ConstitutionalEvaluationRecord, "
                f"got {type(record).__name__}",
            )
        data = record.to_dict()
        try:
            text = json.dumps(
                data,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            )
        except (TypeError, ValueError) as exc:
            raise EvaluationRecordCanonicalizationError(
                _CODE_UNSERIALIZABLE,
                f"record is not canonically serializable: {exc}",
            ) from None
        return text.encode("utf-8")
