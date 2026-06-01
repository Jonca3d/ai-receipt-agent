from receiptflow.config import settings
from receiptflow.llm.ollama_client import OllamaClient
from receiptflow.llm.openrouter_client import OpenRouterClient
from receiptflow.llm.runner import get_llm_client, reset_llm_client


def test_get_llm_client_ollama(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "ollama")
    reset_llm_client()
    client = get_llm_client()
    assert isinstance(client, OllamaClient)
    assert client.provider_name == "ollama"


def test_get_llm_client_openrouter(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "openrouter")
    reset_llm_client()
    client = get_llm_client()
    assert isinstance(client, OpenRouterClient)
    assert client.provider_name == "openrouter"
