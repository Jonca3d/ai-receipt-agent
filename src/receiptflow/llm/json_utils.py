import json
import re
from typing import Any


def parse_json_response(text: str) -> Any:
    """Извлекает JSON из ответа LLM (в т.ч. из markdown-блока)."""
    text = text.strip()
    if not text:
        raise ValueError("Пустой ответ LLM")

    fence = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if fence:
        text = fence.group(1).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(text[start : end + 1])
        raise
