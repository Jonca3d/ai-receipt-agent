"""Цветной вывод и лоадер для CLI debug-режима."""

from __future__ import annotations

import os
import sys
import threading
import time
from contextlib import contextmanager
from typing import Iterator

from colorama import Fore, Style, init as colorama_init

from receiptflow.config import settings

_INITIALIZED = False

# Стили (colorama + ANSI)
WHITE = Style.BRIGHT + Fore.WHITE
CYAN = Fore.CYAN
BLUE = Fore.BLUE
GREEN = Fore.GREEN
YELLOW = Fore.YELLOW
RESET = Style.RESET_ALL


def init_terminal() -> None:
    """Инициализация colorama (один раз при старте CLI с --debug)."""
    global _INITIALIZED
    if not _INITIALIZED:
        colorama_init(autoreset=False)
        _INITIALIZED = True


def supports_color() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    return sys.stdout.isatty()


def _styled(text: str, style: str) -> str:
    if not supports_color():
        return text
    return f"{style}{text}{RESET}"


def print_block(title: str, body: str, *, title_style: str, body_style: str) -> None:
    if not settings.cli_debug:
        return
    print(_styled(title, title_style))
    if body:
        print(_styled(body, body_style))
    print()


def print_node_header(name: str) -> None:
    if not settings.cli_debug:
        return
    line = "=" * 60
    print()
    print(_styled(line, WHITE))
    print(_styled(name, WHITE))
    print(_styled(line, WHITE))


def print_state(label: str, payload: str) -> None:
    print_block(label, payload, title_style=CYAN, body_style=CYAN)


def print_llm_in(content: str) -> None:
    print_block("LLM IN", content, title_style=BLUE, body_style=BLUE)


def print_llm_out(content: str) -> None:
    print_block("LLM OUT", content, title_style=GREEN, body_style=GREEN)


class DotsLoader:
    """Анимация «Модель думает . / .. / ...» в отдельном потоке."""

    def __init__(self, message: str = "Модель думает", interval: float = 0.4) -> None:
        self.message = message
        self.interval = interval
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._active = False

    def _should_run(self) -> bool:
        return settings.cli_debug and supports_color()

    def _spin(self) -> None:
        frames = [".", "..", "..."]
        idx = 0
        while not self._stop.wait(self.interval):
            frame = frames[idx % len(frames)]
            idx += 1
            line = f"{self.message}{frame}"
            print(_styled(f"\r{line}", YELLOW), end="", flush=True)

    def __enter__(self) -> DotsLoader:
        if not self._should_run():
            return self
        self._active = True
        self._stop.clear()
        self._thread = threading.Thread(target=self._spin, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *args: object) -> None:
        if not self._active:
            return
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)
        # Очистить строку лоадера
        clear = " " * (len(self.message) + 3)
        print(f"\r{clear}\r", end="", flush=True)
        self._active = False


@contextmanager
def llm_wait(message: str = "Модель думает") -> Iterator[None]:
    """Context manager-обёртка над DotsLoader."""
    loader = DotsLoader(message)
    with loader:
        yield
