"""Minimal example of consuming the Intentics Runtime.

This example illustrates the *consumer* relationship that all applications have
with the Runtime:

* It depends on the Runtime **only** through the public API
  (``intentics.runtime``); it never reaches into private Runtime modules.
* It contains **no constitutional logic** of its own. All constitutional
  computation lives in the Runtime — never in a consumer.

Sprint 2 note
-------------
The Runtime does not yet implement constitutional computation, so this example
does nothing beyond demonstrating the import contract: it reads the Runtime's
version through the public API and prints it.
"""

from __future__ import annotations

from intentics.runtime import __version__


def main() -> None:
    """Report the Runtime version. Illustrative only; contains no logic."""
    print(f"Intentics Runtime {__version__}")


if __name__ == "__main__":
    main()
