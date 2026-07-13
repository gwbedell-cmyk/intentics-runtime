"""Private RFC 8785 (JSON Canonicalization Scheme) foundation.

This module is the **single, generic** implementation of true RFC 8785 (JCS)
canonical serialization for the core-evaluation artifact family (policy
``jcs-rfc8785/1``). It is the shared substrate consumed by the Constitution
canonicalizer (Sprint 66) and the NAct identity services (Sprint 68), so JCS is
implemented **once** and never duplicated or reimplemented.

It is **distinct** from the Runtime's ``intentics-canonical-json/1`` policy used by
the RFC-0008 ConstitutionPackage and the ConstitutionalEvaluationRecord integrity
chains; those chains are a different artifact family and are left unchanged. The two
policies differ in two respects that matter (RFC 8785 §3.2.2.3 and §3.2.3):

* **Object member ordering** is by **UTF-16 code unit**, not Unicode code point -
  the two agree for BMP text but diverge for astral (surrogate-pair) characters.
* **Numbers** are serialized per the ECMAScript ``Number::toString`` form: an
  integer-valued number drops its fraction (``1.0`` -> ``1``), and the
  decimal/exponential threshold follows ES6, not Python ``repr``.

It is only a re-encoding: it digests, addresses, signs, evaluates, and decides
nothing. This is a private module; import through the public Runtime API.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from decimal import Decimal

from intentics.runtime._internal.result import RuntimeErrorDetail

# The canonical-serialization policy identifier. If this policy ever changes, this
# identifier MUST change so that digests/addresses over old and new forms differ.
JCS_CANONICALIZATION_ID = "jcs-rfc8785/1"

# Error code carried on a JcsCanonicalizationError.detail.
_CODE_UNSERIALIZABLE = "unserializable"

# The RFC 4648 string-escape short forms JSON/JCS mandate. Every other control
# character in U+0000..U+001F is escaped as ``\u00xx`` (lowercase); all other
# characters (including non-ASCII) are emitted verbatim as UTF-8 (RFC 8785 §3.2.2.2).
_SHORT_ESCAPES = {
    "\b": "\\b",
    "\t": "\\t",
    "\n": "\\n",
    "\f": "\\f",
    "\r": "\\r",
    '"': '\\"',
    "\\": "\\\\",
}


class JcsCanonicalizationError(Exception):
    """A structured error raised when a value cannot be JCS-canonicalized.

    This covers a non-finite number, a non-string object key, or an unsupported
    nested value type. The ``detail`` is a :class:`RuntimeErrorDetail`.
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


def _escape_string(value: str) -> str:
    """Return ``value`` as an RFC 8785 JSON string token, including quotes."""
    out = ['"']
    for ch in value:
        short = _SHORT_ESCAPES.get(ch)
        if short is not None:
            out.append(short)
        elif ch < " ":
            out.append(f"\\u{ord(ch):04x}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _format_number(value: float) -> str:
    """Return ``value`` per the RFC 8785 §3.2.2.3 ES6 ``Number::toString`` form.

    ``value`` is a finite float. Integer-valued numbers drop the fraction (``1.0`` ->
    ``"1"``); the decimal-versus-exponential choice follows ECMAScript, not Python
    ``repr``. Non-finite values are rejected by the caller.
    """
    if value == 0:
        # Covers +0.0 and -0.0; ES6 renders both as "0".
        return "0"
    negative = value < 0
    # ``repr`` yields the shortest round-tripping decimal; Decimal gives its exact
    # digit tuple. We then place the decimal point per the ES6 rules. ``value`` is
    # finite (the caller rejects NaN/Infinity), so the exponent is an integer.
    _sign, digits, exponent_raw = Decimal(repr(abs(value))).as_tuple()
    exponent = int(exponent_raw)
    digit_list = list(digits)
    while len(digit_list) > 1 and digit_list[-1] == 0:
        digit_list.pop()
        exponent += 1
    significand = "".join(str(d) for d in digit_list)
    k = len(significand)
    # ``n`` is the ES6 point position: value == significand x 10**(n - k).
    n = k + exponent
    if k <= n <= 21:
        body = significand + "0" * (n - k)
    elif 0 < n <= 21:
        body = significand[:n] + "." + significand[n:]
    elif -6 < n <= 0:
        body = "0." + "0" * (-n) + significand
    else:
        point_exponent = n - 1
        mantissa = significand if k == 1 else significand[0] + "." + significand[1:]
        e_sign = "+" if point_exponent >= 0 else "-"
        body = f"{mantissa}e{e_sign}{abs(point_exponent)}"
    return "-" + body if negative else body


def _serialize(value: object) -> str:
    """Return the RFC 8785 canonical text of an arbitrary JSON value.

    Object members are ordered by the UTF-16 code-unit ordering of their keys
    (RFC 8785 §3.2.3); arrays keep their given order; there is no insignificant
    whitespace.
    """
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return _escape_string(value)
    if isinstance(value, bool):  # pragma: no cover - guarded above, kept for clarity
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise JcsCanonicalizationError(
                _CODE_UNSERIALIZABLE,
                f"non-finite number is not canonically serializable: {value!r}",
            )
        return _format_number(value)
    if isinstance(value, Mapping):
        members = []
        for key, member in value.items():
            if not isinstance(key, str):
                raise JcsCanonicalizationError(
                    _CODE_UNSERIALIZABLE,
                    f"object keys must be strings, got {type(key).__name__}",
                )
            members.append((key, member))
        # RFC 8785 §3.2.3: sort by UTF-16 code units. Comparing the big-endian
        # UTF-16 byte encoding of each key is exactly that ordering.
        members.sort(key=lambda item: item[0].encode("utf-16-be"))
        rendered = (
            _escape_string(key) + ":" + _serialize(member) for key, member in members
        )
        return "{" + ",".join(rendered) + "}"
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return "[" + ",".join(_serialize(item) for item in value) + "]"
    raise JcsCanonicalizationError(
        _CODE_UNSERIALIZABLE,
        f"value is not canonically serializable: {type(value).__name__}",
    )


def canonicalize_jcs(value: object) -> bytes:
    """Return the canonical UTF-8 RFC 8785 (JCS) bytes of ``value``.

    The same value content always yields identical bytes, independent of mapping
    insertion order. ``value`` must be a JSON data-model value (``None``, ``bool``,
    finite number, ``str``, sequence, or string-keyed mapping of those).

    Raises:
        JcsCanonicalizationError: if ``value`` contains a non-finite number, a
            non-string object key, or an unsupported value type.
    """
    return _serialize(value).encode("utf-8")
