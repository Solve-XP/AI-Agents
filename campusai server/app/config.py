"""
Centralized application configuration.

All configuration is loaded from environment variables (via .env) using
pydantic-settings. Every other module in the application should import
`settings` from here rather than reading os.environ directly.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Application
    app_name: str = "CampusAI"
    app_env: str = "development"
    app_debug: bool = True
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # PostgreSQL
    postgres_user: str = "campusai"
    postgres_password: str = "campusai_password"
    postgres_db: str = "campusai"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    database_url: str = (
        "postgresql+psycopg2://campusai:campusai_password@localhost:5432/campusai"
    )

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "llama3.1"
    ollama_embed_model: str = "nomic-embed-text"

    # Vector store
    vector_dimension: int = 768
    vector_table: str = "document_embeddings"

    # Ingestion
    data_root: str = "./data"
    chunk_size: int = 800
    chunk_overlap: int = 120

    # Logging
    log_level: str = "INFO"
    log_file: str = "./logs/campusai.log"


@lru_cache
def get_settings() -> Settings:
    """Return a cached singleton Settings instance."""
    return Settings()


settings = get_settings()
