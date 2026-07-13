"""Foundation tests for the ``intentics`` package.

These tests deliberately assert only on properties of the packaging skeleton:
that the package imports cleanly and exposes a well-formed version string.
They exist to prove the repository is healthy and to give CI something real to
run. Tests for Runtime behaviour will be added alongside that behaviour.
"""

from __future__ import annotations

import re

import intentics


def test_package_imports() -> None:
    """The package can be imported without side effects or errors."""
    assert intentics is not None


def test_version_is_exposed() -> None:
    """``intentics.__version__`` exists and is a non-empty string."""
    assert isinstance(intentics.__version__, str)
    assert intentics.__version__


def test_version_is_pep440_like() -> None:
    """The version follows a simple, PEP 440-compatible numeric scheme."""
    assert re.fullmatch(r"\d+\.\d+\.\d+", intentics.__version__)
