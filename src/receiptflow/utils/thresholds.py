from pathlib import Path
from typing import Any

import yaml

_CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "thresholds.yaml"


def load_thresholds() -> dict[str, Any]:
    if not _CONFIG_PATH.exists():
        return {}
    with open(_CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def get_threshold(*keys: str, default: Any = None) -> Any:
    data = load_thresholds()
    for key in keys:
        if not isinstance(data, dict):
            return default
        data = data.get(key, default)
    return data
