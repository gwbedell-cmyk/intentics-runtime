# Contributing to the Intentics Runtime

Thank you for your interest in contributing. This project aims to be a
long-lived, reference-quality implementation of Constitutional Computation, and
that goal shapes how we work: we prefer a small amount of well-understood,
well-tested code over a large amount of speculative code.

Please also read our [Code of Conduct](CODE_OF_CONDUCT.md).

## Project status

The repository is currently in its **foundation** phase and contains no Runtime
functionality. If you are proposing new behaviour, please **open an issue to
discuss it first** — the architecture is being built deliberately, one reviewed
sprint at a time, and unsolicited feature PRs are unlikely to be merged until
the relevant foundations exist.

## Development setup

Requires **Python 3.10 or newer**.

```bash
git clone https://github.com/gwbedell-cmyk/intentics-runtime.git
cd intentics-runtime

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install the package with all development tooling and Git hooks.
make install                     # or: pip install -e ".[dev]" && pre-commit install
```

## Development workflow

1. **Create a branch** off `main` for your change.
2. **Make your change**, keeping commits focused and logically scoped.
3. **Add or update tests.** New behaviour requires tests. Bug fixes should come
   with a regression test.
4. **Run the full check suite locally** before pushing:

   ```bash
   make check
   ```

5. **Open a pull request** against `main` with a clear description of *what*
   changed and *why*.

Pre-commit hooks run the linters and type checker automatically on each commit.
Continuous Integration runs the same checks across supported Python versions
and operating systems; a PR must be green before it can be merged.

## Quality bar

All contributions must:

- **Pass linting** — `ruff check .`
- **Be formatted** — `black .` (checked with `black --check .`)
- **Type-check cleanly** — `mypy` runs in `strict` mode; all public code is
  fully typed.
- **Pass the tests** — `pytest`.
- **Import cleanly** — no side effects at import time.

We also value:

- **Clear naming and comments** that explain intent, not mechanics.
- **Documentation that matches reality** — do not document APIs that do not
  exist, and update the docs when behaviour changes.
- **Small, reviewable pull requests.** If a change is large, discuss splitting
  it up.

## Commit messages

Write clear, imperative commit subjects (e.g. "Add version parsing helper").
Explain the reasoning in the body when it is not obvious from the diff.

## Changelog

User-facing changes should be recorded under the `[Unreleased]` section of
[CHANGELOG.md](CHANGELOG.md), following the
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format.

## Reporting bugs and proposing changes

Please use the issue tracker. For bugs, include the Python version, operating
system, and a minimal reproduction. For proposals, describe the problem you are
trying to solve before the solution.

## License of contributions

By contributing, you agree that your contributions will be licensed under the
[Apache License, Version 2.0](LICENSE), consistent with the rest of the project.
