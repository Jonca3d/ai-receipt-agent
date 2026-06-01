from pathlib import Path

import yaml

from receiptflow.config import settings
from receiptflow.llm.model_registry import ModelRegistry, reset_model_registry


def test_openrouter_models_from_yaml(tmp_path, monkeypatch):
    config = {
        "openrouter": {
            "default_model": "google/gemma-2-9b-it:free",
            "tasks": {
                "classify_receipt": {"model": "google/gemma-2-9b-it:free"},
                "extract_items": {"model": "qwen/qwen-2.5-7b-instruct"},
            },
        }
    }
    config_path = tmp_path / "models.yaml"
    config_path.write_text(yaml.dump(config), encoding="utf-8")

    monkeypatch.setattr(settings, "llm_provider", "openrouter")
    reset_model_registry()

    registry = ModelRegistry(config_path=Path(config_path))
    assert registry.get_model_for_task("extract_items") == "qwen/qwen-2.5-7b-instruct"
    assert "google/gemma-2-9b-it:free" in registry.list_available_models()


def test_ollama_flat_format_backward_compatible(tmp_path, monkeypatch):
    config = {
        "default_model": "gemma4:e4b",
        "tasks": {"classify_receipt": {"model": "gemma4:e4b"}},
    }
    config_path = tmp_path / "models.yaml"
    config_path.write_text(yaml.dump(config), encoding="utf-8")

    monkeypatch.setattr(settings, "llm_provider", "ollama")
    reset_model_registry()

    registry = ModelRegistry(config_path=Path(config_path))
    assert registry.get_requested_model_for_task("classify_receipt") == "gemma4:e4b"
