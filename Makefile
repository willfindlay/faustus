.PHONY: help install install-dev test test-cov lint format type-check check run debug deploy clean

help: ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install production dependencies
	uv sync --no-dev

install-dev: ## Install all dependencies including dev tools
	uv sync

test: ## Run test suite
	uv run pytest

test-cov: ## Run tests with coverage
	uv run pytest --cov=src --cov-report=term-missing

lint: ## Run linter
	uv run ruff check src/ tests/

format: ## Format code
	uv run ruff format src/ tests/
	uv run ruff check --fix src/ tests/

type-check: ## Run type checker
	uv run mypy src/

check: lint type-check test ## Run all quality checks

run: ## Run the daemon
	uv run faustus

debug: ## Run with debug logging
	LOG_LEVEL=DEBUG uv run faustus

deploy: ## Deploy to Windows for runtime use
	./deploy-windows.sh

clean: ## Clean caches and build artifacts
	rm -rf __pycache__ .pytest_cache .mypy_cache .ruff_cache dist build *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
