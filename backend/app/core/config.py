"""Application configuration via environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_env: Literal["development", "production", "test"] = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_secret_key: str = "change-me-in-production"
    app_debug: bool = True
    log_level: str = "INFO"

    # Paths
    brain_vault_dir: str = "/vault"
    brain_data_dir: str = "/data"
    brain_models_dir: str = "/models"

    # Database
    database_url: str = "postgresql+asyncpg://brain:brain@postgres:5432/brain"

    # Redis / Queue
    redis_url: str = "redis://redis:6379/0"
    rabbitmq_url: str = "amqp://guest:guest@rabbitmq:5672/"

    # Qdrant
    qdrant_url: str = "http://qdrant:6333"
    qdrant_collection: str = "brain_chunks"

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "llama3.2:3b"
    embedding_model: str = "nomic-embed-text"
    ollama_timeout: int = 120

    # RAG
    chunk_size: int = 1000
    chunk_overlap: int = 150
    retrieval_top_k: int = 5
    max_context_tokens: int = 4000

    # Features
    enable_voice: bool = False
    enable_media_processing: bool = False
    enable_web_research: bool = False
    enable_note_writing: bool = True

    # Auth
    api_auth_token: str = "brain-local-dev-token-change-me"

    # Limits
    max_upload_size_mb: int = 50
    max_conversation_history: int = 100
    agent_max_iterations: int = 10
    agent_timeout_seconds: int = 300

    @field_validator("log_level")
    @classmethod
    def upper_log_level(cls, v: str) -> str:
        return v.upper()

    @property
    def is_dev(self) -> bool:
        return self.app_env == "development"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
