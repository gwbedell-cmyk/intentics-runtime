# Intentics Runtime — developer task runner.
#
# These targets are thin, discoverable wrappers around the underlying tools so
# that contributors (and CI) invoke them the same way. Every command works
# identically on a fresh checkout after `make install`.
#
# Note: on Windows, run these via a POSIX shell (Git Bash / WSL) or invoke the
# underlying commands shown in each recipe directly.

.DEFAULT_GOAL := help
.PHONY: help install lint format format-check typecheck test check clean

help: ## Show this help message.
	@echo "Intentics Runtime — available make targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

install: ## Install the package with development dependencies and pre-commit hooks.
	python -m pip install --upgrade pip
	python -m pip install -e ".[dev]"
	pre-commit install

lint: ## Run the Ruff linter.
	ruff check .

format: ## Format the code with Black and fix Ruff-fixable lint issues.
	ruff check --fix .
	black .

format-check: ## Verify formatting without modifying files (used in CI).
	black --check .

typecheck: ## Run mypy static type checking.
	mypy

test: ## Run the test suite with coverage.
	pytest --cov=intentics --cov-report=term-missing

check: lint format-check typecheck test ## Run every check exactly as CI does.

clean: ## Remove caches and build artifacts.
	rm -rf build dist *.egg-info
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage coverage.xml
	find . -type d -name __pycache__ -exec rm -rf {} +
