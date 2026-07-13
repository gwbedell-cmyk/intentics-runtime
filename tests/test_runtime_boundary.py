"""Architectural boundary tests enforcing the Runtime import contract.

These tests treat the import contract as something that can *fail CI*, not
merely a convention stated in prose:

* Consumers (the ``examples/`` directory, and any future application code) must
  import the Runtime only through its public API. They must never import a
  private Runtime module.
* The private Runtime namespace really exists (so the boundary is concrete) and
  is clearly marked private, yet is excluded from the public API.
"""

from __future__ import annotations

import ast
import importlib
from pathlib import Path

import intentics.runtime

REPO_ROOT = Path(__file__).resolve().parent.parent

# Any module path beginning with this prefix is a *private* Runtime module.
PRIVATE_MODULE_PREFIX = "intentics.runtime._"

# Directories whose Python files are consumers of the Runtime.
CONSUMER_DIRS = ("examples",)


def _consumer_files() -> list[Path]:
    """Return every Python file that acts as a Runtime consumer."""
    files: list[Path] = []
    for name in CONSUMER_DIRS:
        directory = REPO_ROOT / name
        if directory.exists():
            files.extend(sorted(directory.rglob("*.py")))
    return files


def _absolute_imports(tree: ast.AST) -> set[str]:
    """Collect the dotted names of all absolute imports in a parsed module."""
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        # For ``from x import ...``, level == 0 means an absolute import;
        # relative imports cannot reach the Runtime from a consumer directory.
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            modules.add(node.module)
    return modules


def test_consumer_examples_exist() -> None:
    """Guard: the boundary test must have real consumer files to inspect."""
    assert _consumer_files(), "Expected at least one consumer example to check."


def test_consumers_do_not_import_private_runtime_modules() -> None:
    """No consumer imports a private (underscore-prefixed) Runtime module."""
    offenders: list[tuple[str, str]] = []
    for path in _consumer_files():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for module in _absolute_imports(tree):
            if module.startswith(PRIVATE_MODULE_PREFIX):
                offenders.append((path.name, module))
    assert not offenders, (
        "Consumers must import the Runtime only through its public API; "
        f"found imports of private Runtime modules: {offenders}"
    )


def test_private_runtime_namespace_is_not_in_public_api() -> None:
    """The private namespace is never exposed through the public API."""
    assert "_internal" not in intentics.runtime.__all__


def test_private_runtime_namespace_exists_and_is_marked_private() -> None:
    """The private boundary is concrete and named as private by convention."""
    module = importlib.import_module("intentics.runtime._internal")
    leaf_name = module.__name__.rsplit(".", 1)[-1]
    assert leaf_name.startswith("_")
