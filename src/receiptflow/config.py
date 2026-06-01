from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_mode: Literal["minimal", "standard"] = "minimal"
    cli_debug: bool = False

    # DB settings
    database_url: str = "sqlite:///test.db"

    # LLM Settings
    ollama_base_url: str = "http://localhost:11434"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def is_minimal(self) -> bool:
        return self.app_mode == "minimal"

settings = Settings()
