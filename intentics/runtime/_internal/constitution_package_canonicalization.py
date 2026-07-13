"""Private definition of canonical constitution-package serialization.

This module produces a **deterministic canonical form** of a
:class:`ConstitutionPackage` (Sprints 49/51): the same package content always
serializes to exactly the same bytes. It is the stable substrate that future package
digest, manifest, signing, and verification modules will consume - the RFC-0008 start of
the same integrity chain Phase 1 established for evaluation records
(object -> canonical serialization -> digest -> manifest -> signature -> verification).

It is **only** that substrate. Canonicalization is **not** proof and **not** validation:
it does not digest, sign, attest, or verify anything; it does not evaluate the package,
evaluate or load a CRL rule set, resolve any reference (issuer / authority / attestation
/ trust-policy / signature / ``crl_rule_set_reference``), validate authority, evaluate
trust, validate an attestation, evaluate boundaries or constraints, or make a decision.
It adds nothing to the package - no digest, signature, manifest, verifier result,
decision, aggregate verdict, or allow/deny/authorize field. It is a pure, faithful
re-encoding of what the package already holds, and it mutates nothing.

Canonical form. The output is **UTF-8 bytes of canonical JSON** built from the package's
own ``to_dict`` - the exact Phase 1 canonical-JSON policy (see
:class:`EvaluationRecordCanonicalizer`, ``intentics-canonical-json/1``):

* **object keys are sorted** (recursively), so key insertion order never affects the
  bytes - making mapping/object key ordering and metadata key ordering deterministic;
* **stable, compact separators** (``","`` / ``":"``) with no whitespace;
* **UTF-8** output (``ensure_ascii=False``), a faithful text encoding;
* **no NaN/Infinity** (``allow_nan=False``);
* **array order is preserved** - the package's declared collection order
  (``boundaries``, ``constraints``, ``authority_references``,
  ``attestation_references``, ``trust_policy_references``, ``signature_references``) is
  meaningful and already
  deterministic, so it is kept as-is; only *object key* order is normalized. Nothing is
  silently reordered.

Optional/missing fields follow the Phase 1 policy: the package's ``to_dict`` emits every
field, with **explicit ``null``** for an absent optional (``declared_jurisdiction``,
``crl_rule_set``, ``crl_rule_set_reference``); empty collections serialize as ``[]`` and
empty metadata as ``{}``. When both CRL material sources are present, **both** are
serialized verbatim (the embedded ``crl_rule_set`` through its own ``to_dict``, the
``crl_rule_set_reference`` as an opaque string); when only one is present the other is
an explicit ``null``. References are serialized as the opaque locator material already
on the package - never resolved - and signature references stay detached (no
cryptographic signature is embedded or verified).

Because every value a package serializes to is a string, ``null``, a bool, or a nested
object/array of those, there are no number-formatting ambiguities. The package's own
structural validation (Sprints 49/51) guarantees serializable content; the
unserializable path here is a defensive backstop that fails clearly rather than raising
a raw
``TypeError``.

This is a private module. Consumers must import the canonicalizer through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

import json
from collections.abc import Mapping

from intentics.runtime._internal.constitution_package import ConstitutionPackage
from intentics.runtime._internal.result import RuntimeErrorDetail

# The canonical-JSON policy this module implements matches Phase 1's
# ``intentics-canonical-json/1`` (sorted keys, compact separators, UTF-8, no
# NaN/Infinity, preserved array order). If that policy ever changes, this identifier
# MUST change so that digests/signatures over old and new canonical forms differ.
_CANONICALIZATION_ID = "intentics-canonical-json/1"

# Error codes carried on a ConstitutionPackageCanonicalizationError.detail.
_CODE_INVALID_PACKAGE = "invalid_package"
_CODE_UNSERIALIZABLE = "unserializable_package"


class ConstitutionPackageCanonicalizationError(Exception):
    """A structured error raised when a package cannot be canonicalized.

    This covers an input that is not a :class:`ConstitutionPackage`, or a package whose
    content is not canonically serializable (an unserializable metadata value or
    unsupported nested value). The ``detail`` is a :class:`RuntimeErrorDetail`.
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


class ConstitutionPackageCanonicalizer:
    """Produces the deterministic canonical form of a constitution package.

    See the module docstring for the canonical-JSON policy. The canonicalizer holds no
    state; it is a pure function object that mutates nothing, reads no clock, resolves
    no reference, and consults no registry, network, or filesystem.
    """

    def canonicalize(self, package: ConstitutionPackage) -> bytes:
        """Return the canonical UTF-8 JSON bytes of ``package``.

        The same package content always yields identical bytes. The package and
        everything it embeds are left unmodified.

        Raises:
            ConstitutionPackageCanonicalizationError: if ``package`` is not a
                :class:`ConstitutionPackage`, or its content is not canonically
                serializable.
        """
        if not isinstance(package, ConstitutionPackage):
            raise ConstitutionPackageCanonicalizationError(
                _CODE_INVALID_PACKAGE,
                "package must be a ConstitutionPackage, "
                f"got {type(package).__name__}",
            )
        data = package.to_dict()
        try:
            text = json.dumps(
                data,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            )
        except (TypeError, ValueError) as exc:
            raise ConstitutionPackageCanonicalizationError(
                _CODE_UNSERIALIZABLE,
                f"package is not canonically serializable: {exc}",
            ) from None
        return text.encode("utf-8")
