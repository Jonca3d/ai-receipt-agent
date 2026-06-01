import json
import logging
from pathlib import Path
from typing import Any, TypeVar

import httpx
from jinja2 import Environment, FileSystemLoader
from pydantic import BaseModel, ValidationError

from receiptflow.config import settings
from receiptflow.llm.json_utils import parse_json_response
from receiptflow.utils.terminal_ui import DotsLoader, print_llm_in, print_llm_out

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

_TEMPLATES_DIR = Path(__file__).resolve().parent / "prompt_templates"


class OpenRouterClient:
    provider_name = "openrouter"

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        templates_dir: Path | str | None = None,
        timeout: float = 120.0,
    ) -> None:
        self.base_url = (base_url or settings.openrouter_base_url).rstrip("/")
        self.api_key = api_key if api_key is not None else settings.openrouter_api_key
        self.timeout = timeout
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(templates_dir or _TEMPLATES_DIR)),
            autoescape=False,
        )

    def render_prompt(self, template_name: str, **kwargs: Any) -> str:
        template = self.jinja_env.get_template(template_name)
        return template.render(**kwargs)

    def _headers(self) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/receiptflow-ai",
            "X-Title": "ReceiptFlow AI",
        }
        return headers

    def generate_json_sync(
        self,
        model: str,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float = 0.0,
        think: bool | None = None,
    ) -> dict[str, Any]:
        del think  # OpenRouter не поддерживает Ollama-style think

        llm_in_text = f"MODEL: {model}\nSYSTEM:\n{system or '(нет)'}\n\nPROMPT:\n{prompt}"
        print_llm_in(llm_in_text)

        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }

        url = f"{self.base_url}/chat/completions"
        with DotsLoader():
            response = httpx.post(
                url,
                headers=self._headers(),
                json=payload,
                timeout=self.timeout,
            )
        response.raise_for_status()
        data = response.json()
        choices = data.get("choices") or []
        if not choices:
            raise ValueError(f"OpenRouter вернул пустой ответ для модели '{model}'")

        content = str((choices[0].get("message") or {}).get("content") or "")
        if not content.strip():
            raise ValueError(f"OpenRouter вернул пустой content для модели '{model}'")

        parsed = parse_json_response(content)
        print_llm_out(json.dumps(parsed, ensure_ascii=False, indent=2))
        return parsed

    def generate_structured_sync(
        self,
        model: str,
        prompt: str,
        schema_cls: type[T],
        *,
        system: str | None = None,
        temperature: float = 0.0,
        max_retries: int = 2,
        think: bool | None = None,
    ) -> T:
        schema_hint = json.dumps(schema_cls.model_json_schema(), ensure_ascii=False)
        full_system = (
            (f"{system}\n\n" if system else "")
            + "Ответь строго одним JSON-объектом без комментариев и markdown.\n"
            f"Схема ответа:\n{schema_hint}"
        )

        last_error: Exception | None = None
        current_prompt = prompt
        for attempt in range(max_retries):
            try:
                data = self.generate_json_sync(
                    model,
                    current_prompt,
                    system=full_system,
                    temperature=temperature,
                    think=think,
                )
                if not data:
                    raise ValueError("Пустой JSON-объект от модели")
                return schema_cls.model_validate(data)
            except (ValidationError, ValueError, httpx.HTTPError) as exc:
                last_error = exc
                logger.warning("Попытка %s/%s: %s", attempt + 1, max_retries, exc)
                current_prompt = (
                    f"{prompt}\n\n"
                    "Предыдущий ответ не прошёл проверку. "
                    f"Верни корректный JSON по схеме. Ошибка: {exc}"
                )

        raise ValueError(
            f"Не удалось получить валидный ответ от OpenRouter модели '{model}' "
            f"для {schema_cls.__name__}: {last_error}"
        ) from last_error

    def is_available(self) -> bool:
        if not self.api_key.strip():
            return False
        try:
            response = httpx.get(
                f"{self.base_url}/models",
                headers=self._headers(),
                timeout=5.0,
            )
            return response.status_code == 200
        except Exception:
            return False
