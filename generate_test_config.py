#!/usr/bin/env python3
"""
Test Infrastructure Generator

Generates docker-compose.test.yaml from config.yaml.
Allows easy customization of test environment without modifying docker-compose directly.

Usage:
    python generate_test_config.py          # Generate from config.yaml
    python generate_test_config.py --output custom-compose.yaml
    python generate_test_config.py --dry-run
"""

import argparse
import os
import sys
from pathlib import Path
from typing import Any

import yaml


DEFAULT_CONFIG_PATH = Path(__file__).parent / "config.yaml"
DEFAULT_OUTPUT_PATH = Path(__file__).parent / "docker-compose.test.yaml"


def load_config(config_path: Path) -> dict[str, Any]:
    """Load configuration from YAML file."""
    if not config_path.exists():
        print(f"Error: Config file not found: {config_path}")
        sys.exit(1)

    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def get_env_override(key: str, default: Any = None) -> Any:
    """Get value from environment variable with TEST_ prefix."""
    env_key = f"TEST_{key.upper().replace('.', '_')}"
    return os.environ.get(env_key, default)


def generate_docker_compose(config: dict[str, Any]) -> dict[str, Any]:
    """Generate docker-compose configuration from config dict."""

    # Fixed test environment values
    test_name = "ie-agent-test"
    test_env = "test"
    test_log_level = "debug"

    # Test database credentials - hardcoded for test environment
    pg_port = 5432
    pg_user = "test"
    pg_password = "test"
    pg_database = "ie_agent_test"

    # Redis config
    cache_config = config.get("cache", {})
    redis_config = cache_config.get("redis", {})
    redis_url = get_env_override(
        "cache.redis.url", redis_config.get("url", "redis://localhost:6379/0")
    )
    redis_port = 6379
    if "://" in redis_url:
        try:
            redis_port = int(redis_url.split(":")[-1].split("/")[0])
        except (ValueError, IndexError):
            pass

    # ChromaDB config
    vector_config = config.get("vector", {})
    chroma_config = vector_config.get("chromadb", {})
    chroma_host = get_env_override(
        "vector.chromadb.host", chroma_config.get("host", "localhost")
    )
    chroma_port = int(
        get_env_override("vector.chromadb.port", chroma_config.get("port", 8001))
    )
    chroma_collection = get_env_override(
        "vector.chromadb.collection_name",
        chroma_config.get("collection_name", "transacciones_test"),
    )

    # Ollama config
    ai_config = config.get("ai", {})
    ollama_config = ai_config.get("ollama", {})
    ollama_base_url = get_env_override(
        "ai.ollama.base_url", ollama_config.get("base_url", "http://localhost:11434")
    )
    ollama_port = 11434
    if "://" in ollama_base_url:
        try:
            ollama_port = int(ollama_base_url.split(":")[-1])
        except (ValueError, IndexError):
            pass

    models = ai_config.get("models", {})
    embed_model = get_env_override(
        "ai.models.embedding.name",
        models.get("embedding", {}).get("name", "nomic-embed-text"),
    )
    llm_model = get_env_override(
        "ai.models.llm.name", models.get("llm", {}).get("name", "qwen2.5:0.5b")
    )

    # Network config
    network_name = "test-net"
    network_driver = "bridge"

    # Build docker-compose structure
    compose = {
        "version": "3.8",
        "services": {
            "postgres": {
                "image": "postgres:16-alpine",
                "container_name": f"{test_name}-postgres",
                "restart": "unless-stopped",
                "environment": {
                    "POSTGRES_DB": pg_database,
                    "POSTGRES_USER": pg_user,
                    "POSTGRES_PASSWORD": pg_password,
                },
                "ports": [f"{pg_port}:5432"],
                "volumes": ["postgres_test_data:/var/lib/postgresql/data"],
                "networks": [network_name],
                "healthcheck": {
                    "test": ["CMD-SHELL", f"pg_isready -U {pg_user} -d {pg_database}"],
                    "interval": "5s",
                    "timeout": "5s",
                    "retries": 5,
                },
            },
            "redis": {
                "image": "redis:7-alpine",
                "container_name": f"{test_name}-redis",
                "restart": "unless-stopped",
                "ports": [f"{redis_port}:6379"],
                "command": [
                    "redis-server",
                    "--maxmemory 256mb",
                    "--maxmemory-policy allkeys-lru",
                    "--save",
                    '""',
                    "--appendonly no",
                ],
                "networks": [network_name],
                "healthcheck": {
                    "test": ["CMD", "redis-cli", "ping"],
                    "interval": "5s",
                    "timeout": "3s",
                    "retries": 3,
                },
            },
            "chromadb": {
                "image": "chromadb/chroma:latest",
                "container_name": f"{test_name}-chroma",
                "restart": "unless-stopped",
                "ports": [f"{chroma_port}:8001"],
                "environment": {
                    "CHROMA_SERVER_HTTP_PORT": str(chroma_port),
                    "IS_PERSISTENT": "TRUE",
                    "ANONYMIZED_TELEMETRY": "FALSE",
                },
                "networks": [network_name],
                "healthcheck": {
                    "test": [
                        "CMD",
                        "curl",
                        "-f",
                        f"http://localhost:{chroma_port}/api/v1/heartbeat",
                    ],
                    "interval": "10s",
                    "timeout": "5s",
                    "retries": 5,
                },
            },
            "ollama": {
                "image": "ollama/ollama:latest",
                "container_name": f"{test_name}-ollama",
                "restart": "unless-stopped",
                "ports": [f"{ollama_port}:11434"],
                "volumes": ["ollama_data:/root/.ollama"],
                "environment": {
                    "OLLAMA_HOST": "0.0.0.0",
                },
                "networks": [network_name],
                "healthcheck": {
                    "test": [
                        "CMD-SHELL",
                        "curl -f http://localhost:11434/api/tags || exit 1",
                    ],
                    "interval": "15s",
                    "timeout": "10s",
                    "retries": 10,
                    "start_period": "30s",
                },
            },
            "ollama-init": {
                "image": "curlimages/curl:latest",
                "container_name": f"{test_name}-ollama-init",
                "restart": "no",
                "depends_on": {
                    "ollama": {"condition": "service_healthy"},
                },
                "entrypoint": ["/bin/sh", "-c"],
                "command": [
                    f"echo 'Pulling Ollama models...' && for i in {{1..30}}; do if curl -sf http://ollama:11434/api/tags > /dev/null 2>&1; then docker exec {test_name}-ollama ollama pull {embed_model} || true; docker exec {test_name}-ollama ollama pull {llm_model} || true; echo 'Ollama models ready' && exit 0; fi; echo 'Waiting for Ollama... ($i/30)' && sleep 5; done && echo 'Timeout waiting for Ollama' && exit 1",
                ],
                "networks": [network_name],
            },
            "api-test": {
                "build": {
                    "context": "./api",
                    "dockerfile": "Dockerfile.test",
                },
                "container_name": f"{test_name}-api",
                "restart": "unless-stopped",
                "environment": {
                    "DATABASE_URL": f"postgresql+asyncpg://{pg_user}:{pg_password}@postgres:5432/{pg_database}",
                    "DATABASE_PRAGMAS": "",
                    "CHROMA_HOST": chroma_host,
                    "CHROMA_PORT": str(chroma_port),
                    "CHROMA_COLLECTION": chroma_collection,
                    "OLLAMA_BASE_URL": f"http://ollama:{ollama_port}",
                    "OLLAMA_EMBED_MODEL": embed_model,
                    "OLLAMA_LLM_MODEL": llm_model,
                    "REDIS_URL": f"redis://redis:{redis_port}/0",
                    "ENV": test_env,
                    "LOG_LEVEL": test_log_level,
                },
                "depends_on": {
                    "postgres": {"condition": "service_healthy"},
                    "redis": {"condition": "service_healthy"},
                    "chromadb": {"condition": "service_healthy"},
                    "ollama": {"condition": "service_healthy"},
                    "ollama-init": {"condition": "service_started"},
                },
                "volumes": ["./api:/app"],
                "networks": [network_name],
                "command": f"sh -c 'echo Running tests... && pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html:htmlcov'",
            },
        },
        "volumes": {
            "postgres_test_data": {"driver": "local"},
            "ollama_data": {"driver": "local"},
        },
        "networks": {
            network_name: {"driver": network_driver},
        },
    }

    return compose


def main():
    parser = argparse.ArgumentParser(
        description="Generate docker-compose.test.yaml from config.yaml"
    )
    parser.add_argument(
        "-c",
        "--config",
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help="Path to config file (default: config.yaml)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Path to output docker-compose file (default: docker-compose.test.yaml)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print to stdout instead of writing to file",
    )

    args = parser.parse_args()

    config = load_config(args.config)
    compose = generate_docker_compose(config)

    if args.dry_run:
        print(yaml.dump(compose, default_flow_style=False, sort_keys=False))
    else:
        with open(args.output, "w") as f:
            yaml.dump(compose, f, default_flow_style=False, sort_keys=False)
        print(f"Generated: {args.output}")


if __name__ == "__main__":
    main()
