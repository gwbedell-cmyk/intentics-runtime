"""Intentics Runtime — the reference implementation of Constitutional Computation.

The Runtime's public API is exposed from :mod:`intentics.runtime`; this top-level
package carries only the version. See the project README and ``docs/status.md`` for
the implemented layers and the design philosophy.
"""

from __future__ import annotations

# Single source of truth for the package version. The build backend
# (Hatchling) reads this value at build time; see pyproject.toml.
__version__ = "2.0.0"

__all__ = ["__version__"]
