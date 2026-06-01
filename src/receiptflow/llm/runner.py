import os

from receiptflow.llm.model_registry import get_model_registry
from receiptflow.llm.ollama_client import OllamaClient

_client: OllamaClient | None = None


def get_llm_client() -> OllamaClient:
    global _client
    if _client is None:
        _client = OllamaClient()
    return _client


def get_model_for_task(task: str) -> str:
    return get_model_registry().get_model_for_task(task)


def use_mock_llm() -> bool:
    return os.getenv("RECEIPTFLOW_MOCK_LLM", "").lower() in ("1", "true", "yes")
