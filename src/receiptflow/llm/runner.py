import os

from receiptflow.config import settings
from receiptflow.llm.base import LlmClient
from receiptflow.llm.model_registry import get_model_registry
from receiptflow.llm.ollama_client import OllamaClient
from receiptflow.llm.openrouter_client import OpenRouterClient

_client: LlmClient | None = None


def get_llm_client() -> LlmClient:
    global _client
    if _client is None:
        if settings.llm_provider == "openrouter":
            _client = OpenRouterClient()
        else:
            _client = OllamaClient()
    return _client


def reset_llm_client() -> None:
    global _client
    _client = None


def get_model_for_task(task: str) -> str:
    return get_model_registry().get_model_for_task(task)


def use_mock_llm() -> bool:
    return os.getenv("RECEIPTFLOW_MOCK_LLM", "").lower() in ("1", "true", "yes")
