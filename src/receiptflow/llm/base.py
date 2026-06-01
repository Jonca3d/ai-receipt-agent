from typing import Any, Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LlmClient(Protocol):
    provider_name: str

    def render_prompt(self, template_name: str, **kwargs: Any) -> str: ...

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
    ) -> T: ...

    def is_available(self) -> bool: ...
