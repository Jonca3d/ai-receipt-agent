"""Embeddings через Ollama API."""

from pathlib import Path
from typing import Any

import httpx
import yaml

from receiptflow.config import settings

_MODELS_PATH = Path(__file__).resolve().parents[3] / "config" / "models.yaml"


def get_embedding_model() -> str:
    if _MODELS_PATH.exists():
        with open(_MODELS_PATH, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        embeddings = data.get("embeddings") or {}
        if embeddings.get("model"):
            return str(embeddings["model"])
    return settings.embedding_model


def embed_text(text: str) -> list[float]:
    model = get_embedding_model()
    url = f"{settings.ollama_base_url.rstrip('/')}/api/embeddings"
    payload: dict[str, Any] = {"model": model, "prompt": text}
    response = httpx.post(url, json=payload, timeout=60.0)
    response.raise_for_status()
    data = response.json()
    embedding = data.get("embedding")
    if not embedding:
        raise ValueError(f"Ollama не вернула embedding для модели {model}")
    return embedding
