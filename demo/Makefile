# ecom-chatbot — developer task runner.
# Uses `python -m ...` everywhere so it works inside a venv without console
# scripts on PATH. Override the interpreter with `make PY=python3.11 ...`.

PY ?= python
PIP ?= $(PY) -m pip

.PHONY: install run chat smoke eval test lint fmt clean help

help:
	@echo "Targets:"
	@echo "  install  Install the package + dev tools (editable)"
	@echo "  chat     Start the interactive CLI chatbot (needs AWS creds)"
	@echo "  run      Alias for chat"
	@echo "  smoke    One real Bedrock completion to verify access (needs AWS creds)"
	@echo "  eval     Run the golden eval suite (needs AWS creds)"
	@echo "  test     Run offline unit tests (no AWS needed)"
	@echo "  lint     Lint with ruff"
	@echo "  fmt      Auto-format + autofix with ruff"
	@echo "  clean    Remove build/cache artifacts"

install:
	$(PIP) install -e ".[dev]"

run: chat

chat:
	$(PY) -m demo.cli

smoke:
	$(PY) -m demo.smoke

# evals/ is a top-level package (sibling of src/), so the module path is
# `evals.runner`. Run from the project root.
eval:
	$(PY) -m evals.runner

test:
	$(PY) -m pytest

lint:
	$(PY) -m ruff check src tests evals

fmt:
	$(PY) -m ruff format src tests evals
	$(PY) -m ruff check --fix src tests evals

clean:
	rm -rf build dist *.egg-info .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
