.PHONY: test test-unit test-integration test-e2e test-all test-coverage lint format clean docker-test docker-build docker-up docker-down

PYTHON=python3
PYTEST=pytest
COVERAGE=coverage

test: test-unit

test-unit:
	@echo "Running unit tests..."
	$(PYTEST) tests/unit/ -v -m unit

test-integration:
	@echo "Running integration tests..."
	$(PYTEST) tests/integration/ -v -m integration

test-e2e:
	@echo "Running e2e tests..."
	$(PYTEST) tests/e2e/ -v -m e2e

test-all: lint test-unit test-integration test-e2e

test-coverage:
	@echo "Running tests with coverage..."
	$(PYTEST) tests/ -v --cov=app --cov-report=term-missing --cov-report=html

lint:
	@echo "Running linters..."
	ruff check app/ tests/
	mypy app/ --ignore-missing-imports --no-error-summary

format:
	@echo "Formatting code..."
	ruff check --fix app/ tests/

clean:
	@echo "Cleaning up..."
	rm -rf .pytest_cache
	rm -rf .coverage
	rm -rf htmlcov
	rm -rf **/__pycache__
	rm -rf **/*.pyc

docker-test:
	@echo "Running tests in Docker..."
	docker compose -f compose.yaml run --rm api pytest tests/ -v

docker-build:
	@echo "Building Docker images..."
	docker compose build

docker-up:
	@echo "Starting services..."
	docker compose up -d

docker-down:
	@echo "Stopping services..."
	docker compose down

docker-logs:
	@echo "Showing logs..."
	docker compose logs -f

# Test environment with Docker
test-config-generate:
	@echo "Generating docker-compose.test.yaml from config.test.yaml..."
	python3 generate_test_config.py

test-docker-up: test-config-generate
	@echo "Starting test environment services..."
	docker compose -f docker-compose.test.yaml up -d

test-docker-down:
	@echo "Stopping test environment..."
	docker compose -f docker-compose.test.yaml down -v

test-docker-logs:
	docker compose -f docker-compose.test.yaml logs -f

test-docker-run:
	@echo "Running tests in test environment..."
	docker compose -f docker-compose.test.yaml run --rm api-test

test-docker-shell:
	docker compose -f docker-compose.test.yaml exec api-test sh

test-docker-health:
	@echo "Checking services..."
	@echo "Postgres: $$(docker compose -f docker-compose.test.yaml exec -T postgres pg_isready -U test -d ie_agent_test 2>/dev/null && echo 'OK' || echo 'NOT READY')"
	@echo "Redis: $$(docker compose -f docker-compose.test.yaml exec -T redis redis-cli ping 2>/dev/null | grep -q PONG && echo 'OK' || echo 'NOT READY')"
	@echo "Chroma: $$(curl -sf http://localhost:8001/api/v1/heartbeat > /dev/null 2>/dev/null && echo 'OK' || echo 'NOT READY')"
	@echo "Ollama: $$(curl -sf http://localhost:11434/api/tags > /dev/null 2>/dev/null && echo 'OK' || echo 'NOT READY')"

help:
	@echo "Available targets:"
	@echo "  test           - Run unit tests"
	@echo "  test-unit      - Run unit tests only"
	@echo "  test-integration - Run integration tests only"
	@echo "  test-e2e       - Run e2e tests only"
	@echo "  test-all       - Run all tests with linting"
	@echo "  test-coverage  - Run tests with coverage report"
	@echo "  test-config-generate - Generate docker-compose.test.yaml from config.test.yaml"
	@echo "  test-docker-up - Start test services (postgres, redis, chroma, ollama)"
	@echo "  test-docker-down - Stop and clean test environment"
	@echo "  test-docker-run - Run tests in Docker environment"
	@echo "  test-docker-shell - Open shell in test container"
	@echo "  test-docker-health - Check if test services are ready"
	@echo "  lint           - Run linters (ruff, mypy)"
	@echo "  format         - Auto-format code"
	@echo "  clean          - Clean up cache and coverage files"
	@echo "  docker-test    - Run tests in Docker"
	@echo "  docker-build   - Build Docker images"
	@echo "  docker-up      - Start services"
	@echo "  docker-down    - Stop services"