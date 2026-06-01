from pathlib import Path
from typing import Any

import yaml
from ollama import Client

from receiptflow.config import settings

_CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "models.yaml"


class ModelRegistry:
    def __init__(self, config_path: Path | None = None) -> None:
        self._config_path = config_path or _CONFIG_PATH
        self._raw_config = self._load_raw()
        self._provider_config = self._provider_section()
        self._available: set[str] | None = None
        self._resolve_cache: dict[str, str] = {}

    def _load_raw(self) -> dict[str, Any]:
        if not self._config_path.exists():
            return {}
        with open(self._config_path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        if "models" in data:
            return self._from_tz_format(data)
        return data

    def _provider_section(self) -> dict[str, Any]:
        provider = settings.llm_provider
        if provider in self._raw_config and isinstance(self._raw_config[provider], dict):
            return self._raw_config[provider]

        # Обратная совместимость: flat-формат трактуем как ollama
        if "tasks" in self._raw_config or "default_model" in self._raw_config:
            return {
                "default_model": self._raw_config.get("default_model", "llama3.2:3b"),
                "tasks": self._raw_config.get("tasks", {}),
            }
        return {"default_model": "llama3.2:3b", "tasks": {}}

    @staticmethod
    def _from_tz_format(data: dict[str, Any]) -> dict[str, Any]:
        models = data.get("models", {})
        tasks = {}
        mapping = {
            "weak_classifier": "classify_receipt",
            "extractor": "extract_items",
            "categorizer": "assign_categories",
        }
        for key, task in mapping.items():
            if key in models:
                tasks[task] = {"model": models[key].get("name", "llama3.2:3b")}
        default = models.get("fallback", {}).get("name") or "llama3.2:3b"
        return {"ollama": {"default_model": default, "tasks": tasks}}

    def _fetch_available_models(self) -> set[str]:
        if settings.uses_openrouter:
            return set()

        if self._available is not None:
            return self._available
        try:
            client = Client(host=settings.ollama_base_url.rstrip("/"), timeout=5.0)
            response = client.list()
            names = {m.get("model", m.get("name", "")) for m in response.get("models", [])}
            names.discard("")
        except Exception:
            names = set()
        self._available = names
        return names

    def list_available_models(self) -> list[str]:
        if settings.uses_openrouter:
            tasks = self._provider_config.get("tasks", {})
            models = {
                str(cfg.get("model"))
                for cfg in tasks.values()
                if isinstance(cfg, dict) and cfg.get("model")
            }
            default = self._provider_config.get("default_model")
            if default:
                models.add(str(default))
            return sorted(models)
        return sorted(self._fetch_available_models())

    def resolve_model(self, requested: str) -> str:
        if settings.uses_openrouter:
            return requested

        if requested in self._resolve_cache:
            return self._resolve_cache[requested]

        available = self._fetch_available_models()
        if not available:
            return requested

        if requested in available:
            self._resolve_cache[requested] = requested
            return requested

        base = requested.split(":")[0]
        for name in available:
            if name == base or name.split(":")[0] == base:
                self._resolve_cache[requested] = name
                return name

        default = str(self._provider_config.get("default_model", ""))
        if default and default in available:
            self._resolve_cache[requested] = default
            return default

        if default:
            base_default = default.split(":")[0]
            for name in available:
                if name.split(":")[0] == base_default:
                    self._resolve_cache[requested] = name
                    return name

        fallback = sorted(available)[0]
        self._resolve_cache[requested] = fallback
        return fallback

    def get_requested_model_for_task(self, task_name: str) -> str:
        tasks = self._provider_config.get("tasks", {})
        task_cfg = tasks.get(task_name)
        if isinstance(task_cfg, dict) and task_cfg.get("model"):
            return str(task_cfg["model"])
        if isinstance(task_cfg, str):
            return task_cfg
        return str(self._provider_config.get("default_model", "llama3.2:3b"))

    def get_model_for_task(self, task_name: str) -> str:
        return self.resolve_model(self.get_requested_model_for_task(task_name))


_registry: ModelRegistry | None = None


def get_model_registry() -> ModelRegistry:
    global _registry
    if _registry is None:
        _registry = ModelRegistry()
    return _registry


def reset_model_registry() -> None:
    global _registry
    _registry = None
