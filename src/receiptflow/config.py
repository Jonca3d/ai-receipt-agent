from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_mode: Literal["minimal", "standard"] = "minimal"
    cli_debug: bool = False

    # DB settings
    database_url: str = "sqlite:///test.db"

    # LLM Settings
    llm_provider: Literal["ollama", "openrouter"] = "openrouter"
    ollama_base_url: str = "http://localhost:11434"
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    embedding_model: str = "nomic-embed-text"

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def is_minimal(self) -> bool:
        return self.app_mode == "minimal"

    @property
    def uses_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")

    @property
    def uses_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def uses_qdrant(self) -> bool:
        return bool(self.qdrant_url.strip())

    @property
    def uses_openrouter(self) -> bool:
        return self.llm_provider == "openrouter"


settings = Settings()
