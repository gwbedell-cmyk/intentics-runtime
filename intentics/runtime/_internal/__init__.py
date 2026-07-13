"""Private implementation namespace for the Intentics Runtime.

This package marks the boundary **inside which** future constitutional
computation will be implemented. It is private twice over:

* by convention — the leading underscore in ``_internal`` signals a private
  module; and
* by contract — nothing defined here is part of the Runtime's public API, and
  consumers of the Runtime must never import from it (see
  ``intentics.runtime`` and ``docs/architecture.md``).

Status (Sprint 2)
-----------------
This package is a reserved boundary only. It intentionally contains no logic —
no testimony, evidence, compiler, verifier, or execution behaviour. Those
capabilities will be designed and added in later, individually reviewed
sprints. Keeping this namespace empty of behaviour today is deliberate: Sprint
2 defines *where* constitutional logic will live, not *what* it does.
"""
