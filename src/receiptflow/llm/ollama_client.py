import json
import logging
from pathlib import Path
from typing import Any, TypeVar

from jinja2 import Environment, FileSystemLoader
from ollama import Client
from pydantic import BaseModel, ValidationError

from receiptflow.config import settings
from receiptflow.llm.json_utils import parse_json_response
from receiptflow.utils.terminal_ui import DotsLoader, print_llm_in, print_llm_out

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

_TEMPLATES_DIR = Path(__file__).resolve().parent / "prompt_templates"


class OllamaClient:
    provider_name = "ollama"

    def __init__(
        self,
        base_url: str | None = None,
        templates_dir: Path | str | None = None,
        timeout: float = 120.0,
    ) -> None:
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.timeout = timeout
        self._client = Client(host=self.base_url, timeout=timeout)
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(templates_dir or _TEMPLATES_DIR)),
            autoescape=False,
        )

    def render_prompt(self, template_name: str, **kwargs: Any) -> str:
        template = self.jinja_env.get_template(template_name)
        return template.render(**kwargs)

    def _extract_content(self, response: dict[str, Any], *, from_chat: bool) -> str:
        if from_chat:
            message = response.get("message") or {}
            return str(message.get("content", "") or "")
        return str(response.get("response", "") or "")

    @staticmethod
    def _apply_think(kwargs: dict[str, Any], think: bool | None) -> dict[str, Any]:
        """think передаётся top-level в Ollama API, не в options."""
        if think is not None:
            kwargs["think"] = think
        return kwargs

    def generate_json_sync(
        self,
        model: str,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float = 0.0,
        think: bool | None = None,
    ) -> dict[str, Any]:
        options = {"temperature": temperature}
        last_raw = ""

        think_line = f"\nTHINK: {think}" if think is not None else ""
        llm_in_text = (
            f"MODEL: {model}{think_line}\nSYSTEM:\n{system or '(нет)'}\n\nPROMPT:\n{prompt}"
        )
        print_llm_in(llm_in_text)

        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        # 1) chat с format=json
        try:
            chat_kwargs = self._apply_think(
                {
                    "model": model,
                    "messages": messages,
                    "format": "json",
                    "options": options,
                },
                think,
            )
            with DotsLoader():
                chat_response = self._client.chat(**chat_kwargs)
            last_raw = self._extract_content(chat_response, from_chat=True)
            if last_raw.strip():
                parsed = parse_json_response(last_raw)
                print_llm_out(json.dumps(parsed, ensure_ascii=False, indent=2))
                return parsed
        except Exception as exc:
            logger.warning("chat format=json не удался: %s", exc)

        # 2) generate с format=json
        try:
            gen_kwargs: dict[str, Any] = self._apply_think(
                {
                    "model": model,
                    "prompt": prompt,
                    "format": "json",
                    "options": options,
                },
                think,
            )
            if system:
                gen_kwargs["system"] = system
            with DotsLoader():
                gen_response = self._client.generate(**gen_kwargs)
            last_raw = self._extract_content(gen_response, from_chat=False)
            if last_raw.strip():
                parsed = parse_json_response(last_raw)
                print_llm_out(json.dumps(parsed, ensure_ascii=False, indent=2))
                return parsed
        except Exception as exc:
            logger.warning("generate format=json не удался: %s", exc)

        # 3) generate без format
        try:
            gen_kwargs = self._apply_think(
                {"model": model, "prompt": prompt, "options": options},
                think,
            )
            if system:
                gen_kwargs["system"] = system
            with DotsLoader():
                gen_response = self._client.generate(**gen_kwargs)
            last_raw = self._extract_content(gen_response, from_chat=False)
            if last_raw.strip():
                parsed = parse_json_response(last_raw)
                print_llm_out(json.dumps(parsed, ensure_ascii=False, indent=2))
                return parsed
        except Exception as exc:
            logger.warning("generate без format не удался: %s", exc)

        raise ValueError(
            f"Модель '{model}' вернула пустой или невалидный JSON. "
            f"Проверьте `ollama list` и config/models.yaml. "
            f"Последний ответ: {last_raw[:500]!r}"
        )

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
            except (ValidationError, ValueError) as exc:
                last_error = exc
                logger.warning("Попытка %s/%s: %s", attempt + 1, max_retries, exc)
                current_prompt = (
                    f"{prompt}\n\n"
                    "Предыдущий ответ не прошёл проверку. "
                    f"Верни корректный JSON по схеме. Ошибка: {exc}"
                )

        raise ValueError(
            f"Не удалось получить валидный ответ от модели '{model}' "
            f"для {schema_cls.__name__}: {last_error}"
        ) from last_error

    def is_available(self) -> bool:
        try:
            self._client.list()
            return True
        except Exception:
            return False

    def list_model_names(self) -> set[str]:
        try:
            response = self._client.list()
            models = response.get("models", [])
            return {m.get("model", m.get("name", "")) for m in models if m}
        except Exception:
            return set()
