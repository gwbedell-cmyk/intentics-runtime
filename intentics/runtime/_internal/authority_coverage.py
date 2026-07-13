"""Private definition of the RFC-0007 authority coverage matcher.

This module isolates RFC-0007 **coverage semantics** — wildcard purpose, wildcard
scope operations/resources, and global jurisdiction — into a single **pure
helper**, :class:`AuthorityCoverageMatcher`. Sprint 31's ``DirectAuthorityResolver``
deliberately used *literal* matching only; this sprint builds coverage matching as
a standalone unit **before** any resolver consumes it. It does not modify the
direct resolver.

Coverage vs. resolution. "Coverage" asks a narrow, declarative question — *does
this authority record's declared purpose/scope/jurisdiction span the demanded
one?* — using RFC-0007's wildcard rules. It is **not** authority resolution: it
does not resolve authority, combine or inspect :class:`AuthorityStatus`, select a
version, apply supersession, evaluate delegation chains, check revocation, compute
expiry, apply trust policy, or make any decision. Coverage is **not** trust and
**not** authorization.

RFC-0007 coverage rules implemented (declared coverage only):

* **Purpose** (§13). The record's ``purposes`` cover a required purpose iff the
  required purpose is literally listed, **or** the wildcard ``"*"`` is listed
  (``"*"`` means *any purpose*).
* **Scope** (§12). A record scope covers a required :class:`AuthorityScope` iff the
  ``domain`` matches exactly **and** the record scope's ``operations`` cover the
  required operations **and** its ``resources`` cover the required resources —
  where a token list covers a demand iff it contains ``"*"`` (all) or contains
  every demanded token. A record's scope collection covers the demand iff **any**
  member scope covers it. RFC-0007 defines the ``"*"`` wildcard for operations and
  resources; it defines **no** ``domain`` wildcard, so domains match literally.
* **Jurisdiction** (§15). A record's ``jurisdiction`` covers a required
  jurisdiction iff it matches exactly **or** it is the global token
  ``"jur:global"`` (which covers any jurisdiction).

Missing-value policy (never guessed):

* **Missing required scope / required jurisdiction** — there is *no demand* on that
  dimension, so it is **vacuously covered** (``True``). This mirrors the AND
  semantics a resolver applies ("must match *if present*").
* **Missing authority-side value** — an empty ``purposes`` list, an empty ``scopes``
  list, or a ``None`` ``jurisdiction`` **covers nothing** against a *present*
  demand (``False``). Absence on the authority side is never read as coverage.

Malformed inputs raise :class:`AuthorityCoverageError` (a structured code/message
error): a non-string or empty required purpose, a non-``AuthorityScope`` required
scope, a non-string/empty jurisdiction value, or authority-side collections that
are not sequences of the right element type. A well-formed but non-covering input
is **not** malformed — it simply returns ``False``.

Purity. The matcher mutates nothing, reads no clock, touches no registry, network,
or filesystem, and never inspects authority status. It imports the authority data
types only to type-check its inputs.

This is a private module. Consumers must import the matcher through the public
Runtime API (``intentics.runtime``), never from here directly.
"""

from __future__ import annotations

from collections.abc import Sequence

from intentics.runtime._internal.authority import AuthorityRecord, AuthorityScope

# RFC-0007 coverage tokens.
_PURPOSE_WILDCARD = "*"  # §13: a listed "*" purpose covers any required purpose.
_SCOPE_TOKEN_WILDCARD = "*"  # §12: a "*" operation/resource token covers all.
_GLOBAL_JURISDICTION = "jur:global"  # §15: covers any required jurisdiction.


class AuthorityCoverageError(Exception):
    """A structured error for malformed authority-coverage inputs.

    Carries a machine-readable ``code`` and a human-readable ``message``. It is
    raised only for *malformed* inputs (wrong type, empty required value); a
    well-formed input that simply does not cover the demand is not an error.
    """

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class AuthorityCoverageMatcher:
    """Pure RFC-0007 purpose/scope/jurisdiction coverage checks.

    Stateless; every method is a pure function of its explicit arguments. See the
    module docstring for the coverage rules, the missing-value policy, and the
    boundary of what coverage is *not* (it is not resolution, trust, or
    authorization, and it never inspects authority status).
    """

    def covers_purpose(
        self, authority_purposes: Sequence[str], required_purpose: object
    ) -> bool:
        """Return whether ``authority_purposes`` cover ``required_purpose`` (§13).

        Covered iff the required purpose is literally listed or the wildcard
        ``"*"`` is listed. An empty ``authority_purposes`` covers nothing.

        Raises:
            AuthorityCoverageError: if ``required_purpose`` is not a non-empty str,
                or ``authority_purposes`` is not a sequence of non-empty str.
        """
        required = self._require_demand_token(
            required_purpose, "required_purpose", "malformed_required_purpose"
        )
        purposes = self._require_token_sequence(
            authority_purposes, "authority_purposes", "malformed_authority_purposes"
        )
        return _PURPOSE_WILDCARD in purposes or required in purposes

    def covers_scope(
        self,
        authority_scopes: Sequence[AuthorityScope],
        required_scope: object | None,
    ) -> bool:
        """Return whether ``authority_scopes`` cover ``required_scope`` (§12).

        A missing (``None``) ``required_scope`` is vacuously covered. Otherwise the
        collection covers the demand iff any member scope covers it: same
        ``domain``, and operations/resources each covered (``"*"`` means all). An
        empty ``authority_scopes`` covers nothing.

        Raises:
            AuthorityCoverageError: if ``required_scope`` is present but not an
                AuthorityScope, or ``authority_scopes`` is not a sequence of
                AuthorityScope.
        """
        if required_scope is None:
            return True
        if not isinstance(required_scope, AuthorityScope):
            raise AuthorityCoverageError(
                "malformed_required_scope",
                "required_scope must be an AuthorityScope or None, "
                f"got {type(required_scope).__name__}",
            )
        scopes = self._require_scope_sequence(authority_scopes)
        return any(self._scope_covers(scope, required_scope) for scope in scopes)

    def covers_jurisdiction(
        self,
        authority_jurisdiction: object | None,
        required_jurisdiction: object | None,
    ) -> bool:
        """Return whether ``authority_jurisdiction`` covers the demand (§15).

        A missing (``None``) ``required_jurisdiction`` is vacuously covered.
        Otherwise covered iff the authority jurisdiction matches exactly or is the
        global token ``"jur:global"``. A missing (``None``) authority jurisdiction
        covers nothing against a present demand.

        Raises:
            AuthorityCoverageError: if either value is present but not a non-empty
                str.
        """
        if required_jurisdiction is None:
            return True
        required = self._require_demand_token(
            required_jurisdiction,
            "required_jurisdiction",
            "malformed_required_jurisdiction",
        )
        if authority_jurisdiction is None:
            return False
        authority = self._require_demand_token(
            authority_jurisdiction,
            "authority_jurisdiction",
            "malformed_authority_jurisdiction",
        )
        return authority in (_GLOBAL_JURISDICTION, required)

    def covers(
        self,
        authority_record: object,
        required_purpose: object,
        required_scope: object | None = None,
        required_jurisdiction: object | None = None,
    ) -> bool:
        """Return whether ``authority_record`` covers the demand across dimensions.

        AND semantics (RFC-0007): purpose must be covered; scope must be covered
        *if* ``required_scope`` is present; jurisdiction must be covered *if*
        ``required_jurisdiction`` is present. Reads only the record's declared
        ``purposes`` / ``scopes`` / ``jurisdiction`` — never its status.

        Raises:
            AuthorityCoverageError: if ``authority_record`` is not an
                AuthorityRecord, or any dimension is malformed.
        """
        if not isinstance(authority_record, AuthorityRecord):
            raise AuthorityCoverageError(
                "malformed_authority_record",
                "authority_record must be an AuthorityRecord, "
                f"got {type(authority_record).__name__}",
            )
        return (
            self.covers_purpose(authority_record.purposes, required_purpose)
            and self.covers_scope(authority_record.scopes, required_scope)
            and self.covers_jurisdiction(
                authority_record.jurisdiction, required_jurisdiction
            )
        )

    # -- internal helpers ---------------------------------------------------

    @staticmethod
    def _scope_covers(
        authority_scope: AuthorityScope, required_scope: AuthorityScope
    ) -> bool:
        return (
            authority_scope.domain == required_scope.domain
            and AuthorityCoverageMatcher._tokens_cover(
                authority_scope.operations, required_scope.operations
            )
            and AuthorityCoverageMatcher._tokens_cover(
                authority_scope.resources, required_scope.resources
            )
        )

    @staticmethod
    def _tokens_cover(
        authority_tokens: Sequence[str], required_tokens: Sequence[str]
    ) -> bool:
        if _SCOPE_TOKEN_WILDCARD in authority_tokens:
            return True
        return all(token in authority_tokens for token in required_tokens)

    @staticmethod
    def _require_demand_token(value: object, field_name: str, code: str) -> str:
        if not isinstance(value, str):
            raise AuthorityCoverageError(
                code, f"{field_name} must be a str, got {type(value).__name__}"
            )
        if not value:
            raise AuthorityCoverageError(code, f"{field_name} must be a non-empty str")
        return value

    @staticmethod
    def _require_token_sequence(
        value: object, field_name: str, code: str
    ) -> Sequence[str]:
        if isinstance(value, str) or not isinstance(value, Sequence):
            raise AuthorityCoverageError(
                code,
                f"{field_name} must be a sequence of str, "
                f"got {type(value).__name__}",
            )
        for item in value:
            if not isinstance(item, str) or not item:
                raise AuthorityCoverageError(
                    code, f"{field_name} must contain only non-empty str"
                )
        return value

    @staticmethod
    def _require_scope_sequence(value: object) -> Sequence[AuthorityScope]:
        if isinstance(value, str) or not isinstance(value, Sequence):
            raise AuthorityCoverageError(
                "malformed_authority_scopes",
                "authority_scopes must be a sequence of AuthorityScope, "
                f"got {type(value).__name__}",
            )
        for item in value:
            if not isinstance(item, AuthorityScope):
                raise AuthorityCoverageError(
                    "malformed_authority_scopes",
                    "authority_scopes must contain only AuthorityScope, "
                    f"got {type(item).__name__}",
                )
        return value
