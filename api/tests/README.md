# Testing Infrastructure

This directory contains the complete testing infrastructure for IE-Agent-Local.

## Configuration

All test environment settings can be customized in `config.test.yaml`:

```yaml
# Example: Change models
ai:
  models:
    embedding:
      name: "mxbai-embed-large"  # Alternative embedding model
    llm:
      name: "llama3.2:1b"        # Alternative LLM model

# Example: Change ports
database:
  postgres:
    port: 5433                  # Custom PostgreSQL port

cache:
  redis:
    port: 6380                 # Custom Redis port
```

### Environment Variable Overrides

You can also override config values using environment variables:

```bash
export TEST_AI_MODELS_EMBEDDING_NAME=mxbai-embed-large
export TEST_AI_MODELS_LLM_NAME=llama3.2:1b
export TEST_DATABASE_POSTGRES_PORT=5433

python3 generate_test_config.py
```

Then regenerate the docker-compose:
```bash
make test-config-generate
```

## Services

The test environment includes:

| Service | Port | Description |
|---------|------|-------------|
| PostgreSQL | 5432 | Test database (`ie_agent_test` / `test:test`) |
| Redis | 6379 | Queue and caching for workers |
| ChromaDB | 8001 | Vector embeddings storage |
| Ollama | 11434 | Local LLM for embeddings and chat |

## Quick Start

### Using Docker Compose

```bash
# Start all test services
docker compose -f docker-compose.test.yaml up -d

# Run tests
make test-docker-run

# Stop and clean
make test-docker-down
```

### Using Make

```bash
# Start test environment
make test-docker-up

# Check services health
make test-docker-health

# Run tests
make test-docker-run

# Open shell in test container
make test-docker-shell

# Clean up
make test-docker-down
```

## Manual Setup

1. Start services:
   ```bash
   docker compose -f docker-compose.test.yaml up -d postgres redis chromadb ollama
   ```

2. Wait for services to be healthy:
   ```bash
   make test-docker-health
   ```

3. Pull Ollama models (first time only):
   ```bash
   docker compose -f docker-compose.test.yaml exec ollama ollama pull nomic-embed-text
   docker compose -f docker-compose.test.yaml exec ollama ollama pull qwen2.5:0.5b
   ```

4. Run tests:
   ```bash
   docker compose -f docker-compose.test.yaml run --rm api-test
   ```

## Running Specific Test Suites

### Unit Tests (SQLite in-memory)
```bash
pytest tests/unit/ -v
```

### Integration Tests (PostgreSQL + ChromaDB + Ollama)
```bash
pytest tests/integration/ -v -m integration
```

### End-to-End Tests
```bash
pytest tests/e2e/ -v -m e2e
```

### With Coverage
```bash
pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html:htmlcov
```

## Environment Variables

The test environment uses these variables (set in `docker-compose.test.yaml`):

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://test:test@postgres:5432/ie_agent_test` | PostgreSQL connection |
| `CHROMA_HOST` | `chromadb` | ChromaDB server |
| `CHROMA_PORT` | `8001` | ChromaDB port |
| `OLLAMA_BASE_URL` | `http://ollama:11434` | Ollama server |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Embedding model |
| `OLLAMA_LLM_MODEL` | `qwen2.5:0.5b` | Chat model |
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection |
| `ENV` | `test` | Environment mode |

## Fixtures

- `conftest.py` - Base fixtures (SQLite, mocks, sample data)
- `conftest_pg.py` - PostgreSQL fixtures for integration tests

## CI/CD

The GitHub Actions workflow (`.gitea/workflows/ci.yaml`) runs:
1. Unit tests with SQLite in-memory
2. Integration tests with PostgreSQL
3. Linting with ruff and mypy
4. Docker build verification

## Troubleshooting

### Ollama models not available
```bash
# Pull models manually
docker compose -f docker-compose.test.yaml exec ollama ollama pull nomic-embed-text
docker compose -f docker-compose.test.yaml exec ollama ollama pull qwen2.5:0.5b
```

### PostgreSQL connection issues
```bash
# Check PostgreSQL logs
docker compose -f docker-compose.test.yaml logs postgres

# Verify connection
docker compose -f docker-compose.test.yaml exec postgres pg_isready -U test -d ie_agent_test
```

### ChromaDB connection issues
```bash
# Check ChromaDB health
curl http://localhost:8001/api/v1/heartbeat
```