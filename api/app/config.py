from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or config.yaml."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database configuration
    database_url: str = Field(
        default="sqlite+aiosqlite:////data/db/finanzas.db",
        description="Database connection URL",
    )
    database_pragmas: str = Field(
        default="journal_mode=WAL;synchronous=NORMAL;cache_size=-65536;mmap_size=268435456;temp_store=MEMORY;foreign_keys=ON;busy_timeout=5000",
        description="SQLite pragmas for performance tuning",
    )

    # ChromaDB configuration
    chroma_host: str = Field(
        default="localhost",
        description="ChromaDB server host",
    )
    chroma_port: int = Field(
        default=8001,
        description="ChromaDB server port",
    )
    chroma_collection: str = Field(
        default="transacciones",
        description="ChromaDB collection name",
    )

    # Ollama configuration
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        description="Ollama server base URL",
    )
    ollama_embed_model: str = Field(
        default="nomic-embed-text",
        description="Ollama embedding model name",
    )
    ollama_llm_model: str = Field(
        default="qwen2.5:7b-instruct",
        description="Ollama LLM model name",
    )

    # Redis configuration
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL",
    )

    # Application configuration
    env: str = Field(
        default="development",
        description="Environment: development, test, production",
    )
    log_level: str = Field(
        default="info",
        description="Log level: debug, info, warning, error, critical",
    )

    def __init__(self, **kwargs):
        """Initialize settings with config.yaml overrides."""
        super().__init__(**kwargs)
        self._load_from_config()

    def _load_from_config(self) -> None:
        """Load configuration from config.yaml if available."""
        config_path = self._find_config_path()
        if config_path is None:
            return

        try:
            import yaml

            with open(config_path, "r") as f:
                config = yaml.safe_load(f) or {}

            # Override defaults with config.yaml values
            db_url = config.get("database", {}).get("url")
            if db_url and self._is_default("database_url"):
                self.database_url = db_url

            db_pragmas = config.get("database", {}).get("pragmas")
            if db_pragmas and self._is_default("database_pragmas"):
                self.database_pragmas = db_pragmas

            chroma = config.get("vector", {}).get("chromadb", {})
            if chroma.get("host") and self._is_default("chroma_host"):
                self.chroma_host = chroma["host"]
            if chroma.get("port") and self._is_default("chroma_port"):
                self.chroma_port = chroma["port"]
            if chroma.get("collection_name") and self._is_default("chroma_collection"):
                self.chroma_collection = chroma["collection_name"]

            ollama = config.get("ai", {}).get("ollama", {})
            if ollama.get("base_url") and self._is_default("ollama_base_url"):
                self.ollama_base_url = ollama["base_url"]

            models = config.get("ai", {}).get("models", {})
            embed = models.get("embedding", {})
            if embed.get("name") and self._is_default("ollama_embed_model"):
                self.ollama_embed_model = embed["name"]
            llm = models.get("llm", {})
            if llm.get("name") and self._is_default("ollama_llm_model"):
                self.ollama_llm_model = llm["name"]

            redis = config.get("cache", {}).get("redis", {})
            if redis.get("url") and self._is_default("redis_url"):
                self.redis_url = redis["url"]

            app = config.get("app", {})
            if app.get("env") and self._is_default("env"):
                self.env = app["env"]
            if app.get("log_level") and self._is_default("log_level"):
                self.log_level = app["log_level"]

        except Exception:
            pass  # Silently skip if config.yaml can't be loaded

    def _find_config_path(self) -> Optional[Path]:
        """Find config.yaml in standard locations."""
        search_paths = [
            Path.cwd() / "config.yaml",
            Path.cwd() / "api" / "config.yaml",
            Path(__file__).parent.parent / "config.yaml",
            Path(__file__).parent.parent.parent / "config.yaml",
        ]

        for path in search_paths:
            if path.exists():
                return path
        return None

    def _is_default(self, field_name: str) -> bool:
        """Check if field value is the default."""
        field = self.model_fields.get(field_name)
        if field is None:
            return True
        return getattr(self, field_name) == field.default


settings = Settings()
